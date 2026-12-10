# ComfyUI-ImageLayered

提供图片分层的辅助节点和示例工作流。

<p align="center">
  <img src="assets/cover.png" alt="ComfyUI-ImageLayered" height="400" />
</p>

## 要求

- **ComfyUI >= 0.46.0**（示例工作流依赖内置 `TextGenerateV2`；Ming 相关节点需核心已支持 Ming Image）

## 节点

| 节点 | 作用 |
| --- | --- |
| `ImageLayered Resolution` | 把宽高收到 Ming 的 512 / 1024 工作桶 |
| `ImageLayered BBox Prompt` | 把「创建边界框」转成 Ming 官方 bbox 提示词 |
| `ImageLayered BBox Region` | 按框裁联合区域，并重映射 0–999 坐标 |
| `ImageLayered BBox Place` | 把区域生成图层贴回原图画布 |
| `ImageLayered BBox Cutout` | 不跑模型的硬裁切对照 |
| `ImageLayered Element Prompts` | 把 VLM 的 `<ELEMENTS>` / `<BACKGROUND>` 拆成逐元素提示词列表 |

## 安装

把本仓库放到 ComfyUI 的 `custom_nodes` 目录后重启即可，无需额外 Python 依赖。

```
ComfyUI/custom_nodes/ComfyUI-ImageLayered
```


### 示例工作流

参考 `example_workflows/`。

#### 通用

| 工作流 | 说明 |
| --- | --- |
| `Ming图片分层-通用.json` | Ming Image Layer 0.2 通用分层 |
| `AlphaAnything-klein.json` | AlphaAnything + FLUX.2 Klein 4 步蒸馏 |
| `AlphaAnything-qwen.json` | AlphaAnything + Qwen-Image-Edit Lightning 8 步 |

#### 角色

| 工作流 | 说明 |
| --- | --- |
| `Ming图片分层-角色.json` | Ming Image Layer 角色分层 |
| `see-through角色分层.json` | See-through 角色分层（需自行安装 [ComfyUI-See-through](https://github.com/jtydhr88/ComfyUI-See-through)） |

#### 选区

| 工作流 | 说明 |
| --- | --- |
| `Ming图片分层-选区.json` | Ming Image Layer 选区分层（用到 ImageLayered BBox Region / Place） |

## 模型下载

### Ming Image Layer 0.2

| 文件 | 目录 | Hugging Face | 魔搭 |
| --- | --- | --- | --- |
| `ming_image_0.2_design_layer_int8_convrot.safetensors` | `models/diffusion_models` | [下载](https://huggingface.co/Comfy-Org/Ming-Image/resolve/main/diffusion_models/ming_image_0.2_design_layer_int8_convrot.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Ming-Image/resolve/master/diffusion_models/ming_image_0.2_design_layer_int8_convrot.safetensors) |
| `ming_image_0.2_ling_mini_2.0_layer_w4a8.safetensors` | `models/text_encoders` | [下载](https://huggingface.co/Comfy-Org/Ming-Image/resolve/main/text_encoders/ming_image_0.2_ling_mini_2.0_layer_w4a8.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Ming-Image/resolve/master/text_encoders/ming_image_0.2_ling_mini_2.0_layer_w4a8.safetensors) |
| `ming_image_vae_bf16.safetensors` | `models/vae` | [下载](https://huggingface.co/Comfy-Org/Ming-Image/resolve/main/vae/ming_image_vae_bf16.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Ming-Image/resolve/master/vae/ming_image_vae_bf16.safetensors) |

### AlphaAnything — FLUX.2 Klein（4 步蒸馏）

| 文件 | 目录 | Hugging Face | 魔搭 |
| --- | --- | --- | --- |
| `flux-2-klein-9b-fp8.safetensors` | `models/diffusion_models` | [下载](https://huggingface.co/black-forest-labs/FLUX.2-klein-9b-fp8/resolve/main/flux-2-klein-9b-fp8.safetensors) | [下载](https://www.modelscope.cn/models/black-forest-labs/FLUX.2-klein-9b-fp8/resolve/master/flux-2-klein-9b-fp8.safetensors) |
| `qwen_3_8b_fp8mixed.safetensors` | `models/text_encoders` | [下载](https://huggingface.co/Comfy-Org/Flux-2-Klein-9B/resolve/main/split_files/text_encoders/qwen_3_8b_fp8mixed.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Flux-2-Klein-9B/resolve/master/split_files/text_encoders/qwen_3_8b_fp8mixed.safetensors) |
| `flux2-vae.safetensors` | `models/vae` | [下载](https://huggingface.co/Comfy-Org/Flux-2-Klein-9B/resolve/main/split_files/vae/flux2-vae.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Flux-2-Klein-9B/resolve/master/split_files/vae/flux2-vae.safetensors) |

### AlphaAnything — Qwen-Image-Edit（Lightning 8 步）

| 文件 | 目录 | Hugging Face  | 魔搭 |
| --- | --- | --- | --- |
| `qwen_image_edit_2511_fp8mixed.safetensors` | `models/diffusion_models` | [下载](https://huggingface.co/Comfy-Org/Qwen-Image-Edit/resolve/main/split_files/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Qwen-Image-Edit/resolve/master/split_files/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors) |
| `Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors` | `models/loras` | [下载](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning/resolve/main/Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors) | [下载](https://www.modelscope.cn/models/lightx2v/Qwen-Image-Edit-2511-Lightning/resolve/master/Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors) |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `models/text_encoders` | [下载](https://huggingface.co/Comfy-Org/Qwen-Image/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Qwen-Image/resolve/master/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors) |
| `qwen_image_vae.safetensors` | `models/vae` | [下载](https://huggingface.co/Comfy-Org/Qwen-Image/resolve/main/split_files/vae/qwen_image_vae.safetensors) | [下载](https://www.modelscope.cn/models/Comfy-Org/Qwen-Image/resolve/master/split_files/vae/qwen_image_vae.safetensors) |

## License

本仓库代码采用 [MIT](LICENSE) 协议。所用模型请遵循各自仓库的许可协议。
