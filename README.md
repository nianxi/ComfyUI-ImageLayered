# ComfyUI-ImageLayered

面向 **图片分层（Image Layer Decomposition）** 的 ComfyUI 插件与对比示例包。

一张平面图，拆成多层可编辑的 RGBA 图层——这就是「图片分层」。不同开源方案在速度、层数、语义切分、边缘质量和可用性上差距很大。本仓库提供：

1. **Ming Layer 辅助节点**（分辨率对齐、框选区域裁切/贴回、bbox 提示词）
2. **多套可直接对比的示例工作流**（Ming / See-through / AlphaAnything）

用同一张图跑多条链路，再对比层数、耗时与缺陷，能更快判断哪条路线适合你的业务。

---

## 目录

- [快速开始](#快速开始)
- [示例工作流一览](#示例工作流一览)
- [怎么用](#怎么用)
- [官方模型下载（Hugging Face / 魔搭）](#官方模型下载hugging-face--魔搭)
- [模型放置路径](#模型放置路径)
- [依赖的自定义节点](#依赖的自定义节点)
- [本插件自带节点](#本插件自带节点)
- [推荐对比方式](#推荐对比方式)

---

## 快速开始

1. 把本仓库放到 `ComfyUI/custom_nodes/ComfyUI-ImageLayered`
2. 安装下方「依赖的自定义节点」
3. 按你要跑的工作流下载对应官方模型
4. 重启 ComfyUI
5. 打开 `example_workflows/` 里的 JSON，或拖进画布

---

## 示例工作流一览

路径：`example_workflows/`

| 文件 | 方案 | 适合做什么 | 典型层数 |
|---|---|---|---|
| `Ming图片分层-通用.json` | ming-image-layer | 海报 / 商品 / 通用主体+背景拆层 | 2–6 层（可改） |
| `Ming图片分层-角色.json` | ming-image-layer | 角色语义拆分（前后发、五官、服装、肢体等） | 约 11 层 |
| `Ming图片分层-选区.json` | ming-image-layer | 先画框，再按框拆前景层 + 背景 | 框数 + 1 |
| `see-through角色分层.json` | see-through | 二次元角色精细身体部件分层，可导出 PSD | 约 20–24 层 |
| `AlphaAnything-qwen.json` | alphaAnything-qwen | 基于 Qwen-Image-Edit 的 RGBA 分层 | 约 5–11 层 |
| `AlphaAnything-klein.json` | alphaAnything-flux（Flux.2 Klein） | 基于 Flux.2 Klein 的 RGBA 分层 | 约 5–11 层 |

> 这几套工作流是为了对照「开源图片分层方案差距」准备的，不是单一模型的官方模板。同一张原图分别跑 Ming / See-through / AlphaAnything，最容易看出差异。

---

## 怎么用

### 通用建议

1. 先固定一张测试图（角色图、海报图、商品图各一张最好）
2. 打开对应工作流，确认 LoadImage / 模型文件名能选到本地权重
3. 跑通后记录：**耗时、层数、明显缺陷**
4. 需要时把结果存成 PSD / PNG 层，或用你们的 3D 爆炸预览页查看

### 各工作流用法

#### Ming 通用
- 改层数整数（工作流里默认约 5 层）
- Prompt 会按层数从预设模板里取对应文案
- 输出 RGBA 图层序列

#### Ming 角色
- 使用角色语义拆层提示词（前后发、眼睛、眉毛、嘴、头、衣服、手脚、腿鞋、背景等）
- 适合角色后续局部重绘 / 绑定

#### Ming 选区
1. 在 `Create Bounding Boxes` 上框出要拆的前景
2. 第一个框 = 最前景层
3. 框描述会写进 `target:`
4. `Ming Layer BBox Region` 裁区域进模型，`Ming Layer BBox Place` 再贴回全图

#### See-through 角色
1. 加载 LayerDiff + Depth 模型
2. 生成深度 → 生成图层 → 后处理
3. 可用 `SeeThrough_SavePSD` 导出 PSD

#### AlphaAnything（Qwen / Klein）
1. 加载对应 UNET / CLIP / VAE（Klein 另需 Flux2 VAE）
2. 用 AlphaAnything 节点做图到 RGBA 分层
3. Qwen 版通常会挂 Lightning LoRA 加速

---

## 官方模型下载（Hugging Face / 魔搭）

### 1) Ming-Image Design-Layer（推荐 0.2）

ComfyUI 直接可用的重打包（优先下这个）：

| 源 | 地址 |
|---|---|
| Hugging Face（Comfy-Org） | https://huggingface.co/Comfy-Org/Ming-Image |
| 官方原始权重 HF | https://huggingface.co/inclusionAI/Ming-Image-0.2-Design-Layer |
| 官方原始权重 魔搭 | https://www.modelscope.cn/models/inclusionAI/Ming-Image-0.2-Design-Layer |
| 0.1 原始权重 HF | https://huggingface.co/inclusionAI/Ming-Image-0.1-Design-Layer |
| 0.1 原始权重 魔搭 | https://www.modelscope.cn/models/inclusionAI/Ming-Image-0.1-Design-Layer |

示例工作流当前使用（Comfy-Org 命名）：

- `diffusion_models/ming_image_0.2_design_layer_int8_convrot.safetensors`
- `text_encoders/ming_image_0.2_ling_mini_2.0_layer_w4a8.safetensors`（或同系列 layer TE）
- `vae/ming_image_vae_bf16.safetensors`

官方项目：https://github.com/inclusionAI/Ming-Image

---

### 2) See-through

| 模型 | Hugging Face | 魔搭 |
|---|---|---|
| LayerDiff 3D | https://huggingface.co/layerdifforg/seethroughv0.0.2_layerdiff3d | https://www.modelscope.cn/models/ljsabc/seethroughv0.0.2_layerdiff3d |
| LayerDiff 3D NF4（低显存） | https://huggingface.co/24yearsold/seethroughv0.0.2_layerdiff3d_nf4 | https://www.modelscope.cn/models/ljsabc/seethroughv0.0.2_layerdiff3d_nf4 |
| Marigold Depth | https://huggingface.co/layerdifforg/seethroughv0.0.1_marigold | 可按 HF 同名仓库 / 插件自动下载 |

官方项目：https://github.com/shitagaki-lab/see-through

ComfyUI 插件默认也可填 HF repo id，首次运行自动下载到本地缓存 / `models/SeeThrough/`。

---

### 3) AlphaAnything

AlphaAnything 适配器：

| 源 | 地址 |
|---|---|
| Hugging Face | https://huggingface.co/WLuLi/AlphaAnything |
| 官方代码 | https://github.com/WLuLi/AlphaAnything |
| 在线效果参考 | https://wluli.github.io/AlphaAnything/ |

底模（ComfyUI 重打包）：

| 方案 | Hugging Face |
|---|---|
| Qwen-Image-Edit 2511 | https://huggingface.co/Comfy-Org/Qwen-Image-Edit |
| Flux.2 Klein 9B | https://huggingface.co/Comfy-Org/Flux-2-Klein-9B |

示例工作流里常见文件：

**Qwen 版**
- `qwen/qwen_image_edit_2511_fp8mixed.safetensors`
- `qwen/Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors`（LoRA）
- `qwen_2.5_vl_7b_fp8_scaled.safetensors`
- `qwen/qwen_image_vae.safetensors`
- 以及 AlphaAnything / RMBG 节点所需的 Qwen3.8 TE（如 `qwen3.8_27b_w4a8.safetensors`）

**Klein 版**
- `flux/flux-2-klein-base-9b-fp8.safetensors`
- `flux2_klein/qwen_3_8b_fp8mixed.safetensors`
- `flux2-vae.safetensors`
- 以及对应 AlphaAnything 适配权重 / TE

> AlphaAnything 在 ComfyUI 中通常通过 `ComfyUI-RMBG` 的 `AILab_AlphaAnything` 节点接入；请以该插件 README 的最新文件名为准。

---

## 模型放置路径

```text
ComfyUI/
├── models/
│   ├── diffusion_models/          # Ming DiT / Qwen Edit / Flux2 Klein
│   ├── text_encoders/             # Ming TE / Qwen VL / Qwen3
│   ├── vae/                       # ming_image_vae / qwen_image_vae / flux2-vae
│   ├── loras/                     # Qwen Lightning 等
│   └── SeeThrough/                # See-through 本地下载目录（可选）
└── custom_nodes/
    └── ComfyUI-ImageLayered/
```

---

## 依赖的自定义节点

按工作流安装，不必全装。

| 工作流 | 必需自定义节点 |
|---|---|
| Ming 通用 / 角色 / 选区 | **本插件 `ComfyUI-ImageLayered`** |
| Ming 通用（当前 JSON） | 另外：`ComfyUI_LayerStyle`、`ComfyUI-Apt_Preset`（仅辅助 TextBox / 整数 / 文本拆分，可后续替换为系统节点） |
| See-through | `ComfyUI-See-through` |
| AlphaAnything-qwen / klein | `ComfyUI-RMBG`、`ComfyUI_Alpha_Anything`；示例里还用到 `rgthree-comfy` |

### ComfyUI 系统自带（无需额外插件）

Ming 主链路会用到：

- `TextEncodeMingImageEdit`
- `EmptyQwenImageLayeredLatentImage`
- `LatentCut` / `LatentCutToBatch`
- `Create Bounding Boxes`（选区）
- `GetImageSize` / `PreviewAny` 等

请使用较新的 ComfyUI（需已内置 Ming Image 相关节点）。

### 建议安装命令（示意）

把下列仓库克隆到 `ComfyUI/custom_nodes/`：

```bash
# 本插件
# ComfyUI-ImageLayered  （当前目录）

# See-through
git clone https://github.com/shitagaki-lab/ComfyUI-See-through

# AlphaAnything 相关（以你本机实际仓库名为准）
# ComfyUI-RMBG
# ComfyUI_Alpha_Anything
# rgthree-comfy
```

---

## 本插件自带节点

分类：`ImageLayered`

| 节点 | 作用 |
|---|---|
| `Ming Layer Resolution` | 把宽高收到 Ming 的 512 / 1024 工作桶 |
| `Ming Layer BBox Prompt` | 把「创建边界框」转成 Ming 官方 bbox 提示词 |
| `Ming Layer BBox Region` | 按框裁联合区域，并重映射 0–999 坐标 |
| `Ming Layer BBox Place` | 把区域生成图层贴回原图画布 |
| `Ming Layer BBox Cutout` | 不跑模型的硬裁切对照 |

> Ming / See-through / AlphaAnything 的**模型推理本体不在本插件内**。本插件主要提供 Ming 框选辅助节点，以及多方案对比示例工作流。

---

## 推荐对比方式

1. 同一张原图分别跑：
   - `ming-image-layer`
   - `see-through`
   - `alphaAnything-qwen` 或 `alphaAnything-flux`
2. 记录：
   - 耗时
   - 层数
   - 语义是否正确（头发/五官/衣服/背景）
   - 边缘与镂空问题
   - 是否适合导出 PSD / 二次编辑
3. 角色图更适合看 See-through vs Ming 角色模板；海报/商品图更适合看 Ming 通用 vs AlphaAnything。

---

## 许可说明

- 本插件代码按仓库许可使用
- 各模型权重遵循其官方许可（Ming 多为 MIT；See-through / SDXL 衍生有 OpenRAIL 限制；Flux 系可能有非商用条款）。商用前请自行核对上游 LICENSE

---

## 反馈

如果某个示例工作流缺模型文件名、节点改名或路径变化，优先对照：

1. 对应自定义节点 README
2. Comfy-Org / inclusionAI / layerdifforg / WLuLi 官方模型页
3. 本仓库 `example_workflows/` 最新 JSON
