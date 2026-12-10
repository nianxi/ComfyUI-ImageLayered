from __future__ import annotations

import re

import numpy as np
import torch


def _xyxy_0_999(element_bbox) -> list[int]:
    """Create Bounding Boxes uses Ideogram [ymin, xmin, ymax, xmax] on 0–1000.
    Ming Layer prompts want [x1, y1, x2, y2] on 0–999.
    """
    ymin, xmin, ymax, xmax = (int(v) for v in element_bbox)
    x1, y1, x2, y2 = xmin, ymin, xmax, ymax
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1
    return [max(0, min(999, v)) for v in (x1, y1, x2, y2)]


def _target_label(element: dict, index: int) -> str:
    """Use the box description as-is; fall back to text content or a generic label."""
    desc = (element.get("desc") or "").strip()
    if desc:
        return desc
    if element.get("type") == "text":
        text = (element.get("text") or "").strip()
        if text:
            return f'Text reading "{text}"'
    return f"the complete subject in region {index}"


def _boxes(elements) -> list[dict]:
    return [
        el
        for el in (elements if isinstance(elements, list) else [])
        if isinstance(el, dict) and el.get("bbox")
    ]


def build_ming_bbox_prompt(elements, local_boxes: list[list[int]] | None = None) -> tuple[str, int]:
    """Official Ming bbox template; targets come from each box's desc (any image)."""
    boxes = _boxes(elements)
    n = len(boxes)
    total = n + 1
    lines = [
        f"Decompose this image into {total} layers with the following specifications:",
        "",
        f"Number of layers: {total}",
    ]
    for i, el in enumerate(boxes, start=1):
        xyxy = local_boxes[i - 1] if local_boxes is not None else _xyxy_0_999(el["bbox"])
        target = _target_label(el, i)
        lines.append(
            f"Layer {i}: The foreground element at bbox [{xyxy[0]}, {xyxy[1]}, {xyxy[2]}, {xyxy[3]}] "
            f"(normalized 0-999 coordinates on a 1000x1000 scale, xyxy); target: {target}. "
            f"Extract the entire subject inside this bbox as one complete RGBA layer (full object, not a partial crop)."
        )
    lines.append(
        f"Layer {total}: The remaining background after removing the foreground layers above."
    )
    return "\n".join(lines), total


def snap_layer_resolution(width: int, height: int, bucket: int = 1024) -> tuple[int, int]:
    width = max(16, int(width))
    height = max(16, int(height))
    bucket = 512 if int(bucket) <= 768 else 1024
    scale = bucket / max(width, height)
    w = max(16, int(round(width * scale / 16.0) * 16))
    h = max(16, int(round(height * scale / 16.0) * 16))
    return w, h


def _tensor_rgb(image: torch.Tensor) -> torch.Tensor:
    frame = image[0] if image.ndim == 4 else image
    return frame[..., :3].detach().float().clamp(0, 1)


def _bbox_pixels(element_bbox, width: int, height: int) -> tuple[int, int, int, int]:
    ymin, xmin, ymax, xmax = (float(v) for v in element_bbox)
    x1 = int(round(xmin / 1000.0 * width))
    y1 = int(round(ymin / 1000.0 * height))
    x2 = int(round(xmax / 1000.0 * width))
    y2 = int(round(ymax / 1000.0 * height))
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1
    x1 = max(0, min(width - 1, x1))
    x2 = max(x1 + 1, min(width, x2))
    y1 = max(0, min(height - 1, y1))
    y2 = max(y1 + 1, min(height, y2))
    return x1, y1, x2, y2


def _union_region(boxes: list[dict], width: int, height: int, padding: int) -> tuple[int, int, int, int]:
    xs1, ys1, xs2, ys2 = [], [], [], []
    pad = max(0, int(padding))
    for el in boxes:
        x1, y1, x2, y2 = _bbox_pixels(el["bbox"], width, height)
        xs1.append(max(0, x1 - pad))
        ys1.append(max(0, y1 - pad))
        xs2.append(min(width, x2 + pad))
        ys2.append(min(height, y2 + pad))
    return min(xs1), min(ys1), max(xs2), max(ys2)


def _local_xyxy(full_bbox, ox: int, oy: int, rw: int, rh: int, full_w: int, full_h: int) -> list[int]:
    x1, y1, x2, y2 = _bbox_pixels(full_bbox, full_w, full_h)
    lx1 = int(round((x1 - ox) / rw * 999))
    ly1 = int(round((y1 - oy) / rh * 999))
    lx2 = int(round((x2 - ox) / rw * 999))
    ly2 = int(round((y2 - oy) / rh * 999))
    lx1, lx2 = sorted((max(0, min(999, lx1)), max(0, min(999, lx2))))
    ly1, ly2 = sorted((max(0, min(999, ly1)), max(0, min(999, ly2))))
    if lx2 <= lx1:
        lx2 = min(999, lx1 + 1)
    if ly2 <= ly1:
        ly2 = min(999, ly1 + 1)
    return [lx1, ly1, lx2, ly2]


def prepare_bbox_region(image: torch.Tensor, elements, padding: int = 64):
    rgb = _tensor_rgb(image)
    full_h, full_w = int(rgb.shape[0]), int(rgb.shape[1])
    boxes = _boxes(elements)
    if not boxes:
        region = rgb.unsqueeze(0)
        prompt, layers = build_ming_bbox_prompt([])
        return region, prompt, layers, 0, 0, full_w, full_h

    ox, oy, x2, y2 = _union_region(boxes, full_w, full_h, padding)
    rw, rh = max(1, x2 - ox), max(1, y2 - oy)
    region = rgb[oy:oy + rh, ox:ox + rw, :].unsqueeze(0).contiguous()
    local = [_local_xyxy(el["bbox"], ox, oy, rw, rh, full_w, full_h) for el in boxes]
    prompt, layers = build_ming_bbox_prompt(boxes, local_boxes=local)
    return region, prompt, layers, ox, oy, rw, rh


def _resize_rgba(layer: torch.Tensor, rh: int, rw: int) -> torch.Tensor:
    if layer.shape[-1] == 3:
        alpha = torch.ones(layer.shape[0], layer.shape[1], 1, dtype=layer.dtype, device=layer.device)
        layer = torch.cat([layer, alpha], dim=-1)
    elif layer.shape[-1] != 4:
        raise ValueError(f"layer must have 3 or 4 channels, got {layer.shape[-1]}")
    chw = layer.movedim(-1, 0).unsqueeze(0).float()
    resized = torch.nn.functional.interpolate(chw, size=(rh, rw), mode="bilinear", align_corners=False)
    return resized[0].movedim(0, -1).clamp(0, 1).cpu()


def place_layers_on_canvas(
    layers: torch.Tensor,
    source_image: torch.Tensor,
    offset_x: int,
    offset_y: int,
    region_width: int,
    region_height: int,
):
    """Paste Ming region layers back onto the full canvas.

    Foreground layers stay on a transparent full-size canvas.
    The last layer (remaining background) keeps the original image outside the
    sampled region, and writes Ming's background into that region — otherwise
    the poster title / non-cropped area would be missing.
    """
    src = _tensor_rgb(source_image).cpu()
    full_h, full_w = int(src.shape[0]), int(src.shape[1])
    ox = max(0, min(full_w - 1, int(offset_x)))
    oy = max(0, min(full_h - 1, int(offset_y)))
    rw = max(1, min(full_w - ox, int(region_width)))
    rh = max(1, min(full_h - oy, int(region_height)))

    if layers.ndim != 4:
        raise ValueError("layers must be IMAGE batch [B,H,W,C]")

    n = int(layers.shape[0])
    out = []
    for i in range(n):
        rgba = _resize_rgba(layers[i], rh, rw)
        is_background = i == n - 1
        if is_background:
            canvas = torch.zeros(full_h, full_w, 4, dtype=torch.float32)
            canvas[..., :3] = src
            canvas[..., 3] = 1.0
            a = rgba[..., 3:4]
            patch = canvas[oy:oy + rh, ox:ox + rw, :3]
            canvas[oy:oy + rh, ox:ox + rw, :3] = rgba[..., :3] * a + patch * (1.0 - a)
            canvas[oy:oy + rh, ox:ox + rw, 3] = 1.0
        else:
            canvas = torch.zeros(full_h, full_w, 4, dtype=torch.float32)
            canvas[oy:oy + rh, ox:ox + rw, :] = rgba
        out.append(canvas)

    if not out:
        canvas = torch.zeros(full_h, full_w, 4, dtype=torch.float32)
        canvas[..., :3] = src
        canvas[..., 3] = 1.0
        out = [canvas]
    return torch.stack(out, dim=0)


class ImageLayeredBBoxPrompt:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "elements": ("ARRAY", {"tooltip": "接「创建边界框」的 elements。第一个框 = 最前景层。"}),
            },
        }

    RETURN_TYPES = ("STRING", "INT")
    RETURN_NAMES = ("prompt", "layers")
    FUNCTION = "build"
    CATEGORY = "ImageLayered"
    DESCRIPTION = "把框选转成 Ming 官方 bbox 提示词（全图坐标）。"

    def build(self, elements):
        return build_ming_bbox_prompt(elements)


class ImageLayeredResolution:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "width": ("INT", {"default": 1024, "min": 16, "max": 16384, "step": 1}),
                "height": ("INT", {"default": 1024, "min": 16, "max": 16384, "step": 1}),
                "bucket": (["1024", "512"],),
            },
        }

    RETURN_TYPES = ("INT", "INT")
    RETURN_NAMES = ("width", "height")
    FUNCTION = "snap"
    CATEGORY = "ImageLayered"
    DESCRIPTION = "把尺寸收到 Ming Layer 工作分辨率桶（512/1024）。"

    def snap(self, width, height, bucket):
        return snap_layer_resolution(width, height, int(bucket))


class ImageLayeredBBoxRegion:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "elements": ("ARRAY", {"tooltip": "接「创建边界框」的 elements。"}),
                "padding": ("INT", {
                    "default": 64,
                    "min": 0,
                    "max": 512,
                    "step": 1,
                    "tooltip": "框外扩边；只把含框区域送进 Ming，避开海报大标题干扰。",
                }),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "INT", "INT", "INT", "INT", "INT")
    RETURN_NAMES = ("region_image", "prompt", "layers", "offset_x", "offset_y", "region_width", "region_height")
    FUNCTION = "prepare"
    CATEGORY = "ImageLayered"
    DESCRIPTION = (
        "按框取联合区域裁进 Ming：重映射 bbox 到裁切图 0–999，生成官方格式提示词。"
        "解码后用 ImageLayered BBox Place 贴回全图。"
    )

    def prepare(self, image, elements, padding=64):
        region, prompt, layers, ox, oy, rw, rh = prepare_bbox_region(image, elements, padding=padding)
        return (region, prompt, layers, ox, oy, rw, rh)


class ImageLayeredBBoxPlace:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "layers": ("IMAGE", {"tooltip": "Ming 解码后的图层 batch。"}),
                "source_image": ("IMAGE", {"tooltip": "原图，用于全图画布尺寸。"}),
                "offset_x": ("INT", {"default": 0, "min": 0, "max": 16384, "step": 1}),
                "offset_y": ("INT", {"default": 0, "min": 0, "max": 16384, "step": 1}),
                "region_width": ("INT", {"default": 1024, "min": 1, "max": 16384, "step": 1}),
                "region_height": ("INT", {"default": 1024, "min": 1, "max": 16384, "step": 1}),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("layers",)
    FUNCTION = "place"
    CATEGORY = "ImageLayered"
    DESCRIPTION = "把 Ming 在裁切区域上生成的图层缩放并贴回原图尺寸的透明画布。"

    def place(self, layers, source_image, offset_x, offset_y, region_width, region_height):
        return (place_layers_on_canvas(layers, source_image, offset_x, offset_y, region_width, region_height),)


class ImageLayeredBBoxCutout:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "elements": ("ARRAY",),
                "padding": ("INT", {"default": 0, "min": 0, "max": 256, "step": 1}),
                "include_background": ("BOOLEAN", {"default": True}),
            },
        }

    RETURN_TYPES = ("IMAGE", "INT")
    RETURN_NAMES = ("layers", "layer_count")
    FUNCTION = "cut"
    CATEGORY = "ImageLayered"
    DESCRIPTION = "按框硬裁切（不跑模型）。仅作对照；选区工作流请用 BBox Region → Place。"

    def cut(self, image, elements, padding=0, include_background=True):
        rgb = _tensor_rgb(image)
        h, w = int(rgb.shape[0]), int(rgb.shape[1])
        boxes = _boxes(elements)
        layers = []
        covered = np.zeros((h, w), dtype=bool)
        rgba_np = (rgb.cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)
        alpha = np.full((h, w, 1), 255, dtype=np.uint8)
        rgba_np = np.concatenate([rgba_np, alpha], axis=-1)
        pad = max(0, int(padding))
        for el in boxes:
            x1, y1, x2, y2 = _bbox_pixels(el["bbox"], w, h)
            x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
            x2, y2 = min(w, x2 + pad), min(h, y2 + pad)
            layer = np.zeros_like(rgba_np)
            layer[y1:y2, x1:x2] = rgba_np[y1:y2, x1:x2]
            layers.append(torch.from_numpy(layer.astype(np.float32) / 255.0))
            covered[y1:y2, x1:x2] = True
        if include_background:
            bg = rgba_np.copy()
            bg[covered, 3] = 0
            layers.append(torch.from_numpy(bg.astype(np.float32) / 255.0))
        if not layers:
            layers = [torch.from_numpy(rgba_np.astype(np.float32) / 255.0)]
        return (torch.stack(layers, dim=0), len(layers))


_ELEMENT_TEMPLATE = (
    "Extract only {element}. Preserve true natural partial transparency. "
    "Everything outside the requested element must be transparent. "
    "Do not recenter, resize, crop, restyle or add objects."
)

_BACKGROUND_PREFIX = (
    "Extract the complete photographic BACKGROUND on the original full canvas. "
    "Remove every foreground person and object. Fill those regions only with the scene that was hidden behind them. "
    "Do not redraw any removed person or object. Keep the original camera, framing, lighting and blur. "
    "The result is fully opaque."
)

_ELEMENTS_SECTION = re.compile(r"<ELEMENTS>(.*?)(?:</ELEMENTS>|<BACKGROUND>|$)", re.DOTALL | re.IGNORECASE)
_BACKGROUND_SECTION = re.compile(r"<BACKGROUND>(.*?)(?:</BACKGROUND>|<ELEMENTS>|$)", re.DOTALL | re.IGNORECASE)


def _split_vlm_plan(text: str) -> tuple[str, str]:
    elements = _ELEMENTS_SECTION.search(text)
    background = _BACKGROUND_SECTION.search(text)
    if elements is None and background is None:
        return text, ""
    return (elements.group(1) if elements else ""), (background.group(1) if background else "")


class ImageLayeredElementPrompts:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "use_vlm": ("BOOLEAN", {
                    "default": True,
                    "label_on": "VLM input",
                    "label_off": "Manual",
                    "tooltip": "Read the VLM input and split it by tags; off uses the fields below and ignores the input.",
                }),
                "elements": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Element descriptions, one per line; used when the VLM input is off, empty or unconnected.",
                }),
                "template": ("STRING", {
                    "multiline": True,
                    "default": _ELEMENT_TEMPLATE,
                    "tooltip": "Use {element} as the placeholder; without it the element text is appended.",
                }),
                "background": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "Full background-layer instruction, used verbatim and placed first. Leave empty to skip.",
                }),
            },
            "optional": {
                "vlm": ("STRING", {
                    "forceInput": True,
                    "tooltip": "VLM output with <ELEMENTS> / <BACKGROUND> sections.",
                }),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompts",)
    OUTPUT_IS_LIST = (True,)
    FUNCTION = "build"
    CATEGORY = "ImageLayered"
    DESCRIPTION = "把 VLM 的 <ELEMENTS> / <BACKGROUND> 拆成逐元素提示词列表。"

    def build(self, use_vlm, elements, template, background, vlm=None):
        if use_vlm and vlm:
            elements, background = _split_vlm_plan(vlm)
        prompts = []
        background = background.strip()
        if background:
            prompts.append(f"{_BACKGROUND_PREFIX} {background}")
        for line in elements.splitlines():
            element = line.strip()
            if not element:
                continue
            if "{element}" in template:
                prompts.append(template.replace("{element}", element))
            else:
                prompts.append(f"{template.strip()} {element}".strip())
        if not prompts:
            raise ValueError("ImageLayered Element Prompts received neither elements nor a background instruction.")
        return (prompts,)


NODE_CLASS_MAPPINGS = {
    "ImageLayeredBBoxPrompt": ImageLayeredBBoxPrompt,
    "ImageLayeredResolution": ImageLayeredResolution,
    "ImageLayeredBBoxRegion": ImageLayeredBBoxRegion,
    "ImageLayeredBBoxPlace": ImageLayeredBBoxPlace,
    "ImageLayeredBBoxCutout": ImageLayeredBBoxCutout,
    "ImageLayeredElementPrompts": ImageLayeredElementPrompts,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageLayeredBBoxPrompt": "ImageLayered BBox Prompt",
    "ImageLayeredResolution": "ImageLayered Resolution",
    "ImageLayeredBBoxRegion": "ImageLayered BBox Region",
    "ImageLayeredBBoxPlace": "ImageLayered BBox Place",
    "ImageLayeredBBoxCutout": "ImageLayered BBox Cutout",
    "ImageLayeredElementPrompts": "ImageLayered Element Prompts",
}
