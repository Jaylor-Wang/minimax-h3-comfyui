# MiniMax H3 ComfyUI — 跨平台部署与镜像发布脚手架

用于在 **AutoDL**、优云智算、仙宫云、RunPod 或本地 Linux 上部署 **MiniMax H3** ComfyUI 环境，并附带符合 [AutoDL.art 社区镜像发布规范](https://docs.autodl.art/author/image) 的开机钩子与发布前脱敏脚本。

> **合规与原创声明**
>
> - 本仓库仅提供部署脚本、配置清单与文档（MIT License），**不包含也不分发任何模型权重**，也不声称 MiniMax H3 模型或相关算法论文为本项目原创。
> - 模型权重与第三方自定义节点各自遵循其上游许可证：MiniMax H3 衍生权重受 **MiniMax H3 Community License Agreement** 约束（注意地区与分发条款）；`ComfyUI-KJNodes`、`ComfyUI-VideoHelperSuite`、`comfyui-SelfLift`、`Goohaitools-comfyui`（GPL-3.0）等节点由脚本按需从官方仓库克隆安装。
> - 为满足公开镜像审核合规要求，本仓库**已剔除** `MysticXXX` 等敏感或来源不明的第三方 LoRA，以及未核实公开仓库链接的文件（例如 `taeh3_full.safetensors`）。

## 目录结构

```text
.
├── config/models.json          # 已验证模型清单（仓库路径、精确大小与 SHA-256）
├── scripts/
│   ├── autodl_start.sh         # AutoDL 官方开机钩子模板（安装至 /etc/autodl.sh）
│   ├── compshare_start.sh      # 优云智算开机自启模板（安装至 /start.d/）
│   ├── start.sh                # 幂等启动 ComfyUI，支持外置模型目录自动软链接
│   ├── install_nodes.sh        # 安装已验证的开源自定义节点与依赖
│   ├── download_models.py      # 纯标准库按需下载器（断点续传 + SHA-256 校验 + HF_ENDPOINT）
│   ├── check_env.py            # Python/PyTorch/CUDA/磁盘/钩子/节点/模型自检
│   └── prepublish.sh           # 发布公开镜像前脱敏脚本（默认 --dry-run）
├── workflows/README.md         # 工作流合规与导出说明
├── LICENSE                     # MIT License
└── README.md
```

## 依赖的开源项目与模型

### 开源节点（`scripts/install_nodes.sh`）

- [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI)（`BlockSparseAttention` 为核心内置节点）
- [kijai/ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes)
- [Kosinkadink/ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite)
- [facok/comfyui-SelfLift](https://github.com/facok/comfyui-SelfLift)
- [goohai/Goohaitools-comfyui](https://github.com/goohai/Goohaitools-comfyui)（GPL-3.0，可选滑块节点）

> `忽略多组孤海`、`TFL Text` 等未确认公开 GitHub 仓库的可选辅助节点不会自动安装。

### 模型清单（`config/models.json`）

所有路径、字节大小与 SHA-256 均已通过 Hugging Face API 核验：

| 分组 | 文件（相对于 `models/`） | 大小 | 上游仓库 |
| --- | --- | --- | --- |
| `core` | `diffusion_models/minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors` | 19.53 GiB | `smhfacct/Minimax-H3-fl2va-ref2va-hybrid-models` |
| `core` | `vae/minimax_h3_video_vae_int8_convrot.safetensors` | 2.62 GiB | `Comfy-Org/MiniMax-H3` |
| `core` | `vae/minimax_h3_audio_vae_fp32.safetensors` | 0.56 GiB | `Comfy-Org/MiniMax-H3` |
| `te-int8` | `text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | 25.28 GiB | `Comfy-Org/MiniMax-H3` |
| `te-nvfp4` | `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | 14.61 GiB | `Comfy-Org/MiniMax-H3` |
| `upscaler` | `latent_upscale_models/h3_upscaler_lms_v0.1.safetensors` | 0.64 GiB | `Alissonerdx/Minimax-H3-ComfyUI` |
| `preview` | `vae_approx/taeh3.safetensors` | 0.02 GiB | `Alissonerdx/Minimax-H3-ComfyUI`（MIT） |
| `lora`（可选） | `loras/minimax_h3_dmad_full_dareties_v4_step600_comfy_fro.safetensors` | 0.89 GiB | `dseditor/minimax-h3-studio-assets` |
| `lora`（可选） | `loras/H3_Combat_V2.safetensors` | 0.14 GiB | `dseditor/minimax-h3-studio-assets` |
| `lora`（可选） | `loras/Motion_Repair.safetensors` | 0.14 GiB | `dseditor/minimax-h3-studio-assets` |
| `lora`（可选） | `loras/H3_SPEED_slider.safetensors` | 0.14 GiB | `dseditor/minimax-h3-studio-assets` |

> 据 `Comfy-Org/MiniMax-H3` README 说明，`qwen3vl_32b_minimax_h3_nvfp4_awq` **不要求 Blackwell GPU** 也可使用；扩散模型在 PyTorch + CUDA 13.0 环境下优先推荐 `int8_convrot`。

## 推荐资源与端口

- **基础镜像**：AutoDL 官方 PyTorch（建议 CUDA 13.0+、Python 3.12）
- **显存建议**：
  - 24GB（如 RTX 4090 / 4090D）：建议选用 `te-nvfp4` 文本编码器（工作流 `#401 MiniMaxChunkFeedForward` 已默认 `chunks=4`，高分辨率可按需调至 `6` 以降低 OOM 风险）。
  - 32GB+（如 RTX 5090 / 48G / 96G）：可选 `te-int8` 或 `te-nvfp4`，高动态场景可用 `simple` 14 步或 `beta` 12 步。
- **磁盘建议**：**系统盘只保留代码、依赖与本仓库（控制在 30GB 内）**；大体积模型请挂载 AutoDL 公共模型库，或下载到数据盘 `/root/autodl-tmp/models`。
- **服务端口**：AutoDL 常用 `6006`，优云智算默认示例常用 `8188`（均可通过环境变量 `COMFY_HOST`、`COMFY_PORT`、`COMFY_EXTRA_ARGS` 覆盖）。

## 快速开始（AutoDL 实例内）

### 1. 克隆仓库、快速安装 ComfyUI 依赖与节点

> **提速避坑**：AutoDL 默认的阿里云 PyPI 源在高峰期可能限速至几十 KB/s，且 ComfyUI `0.50+` 默认依赖的 `comfyui-workflow-templates` 会附带约 `1 GB` 示例缩略图包。推荐先装 `uv` 并切换清华源、保留基础镜像的 CUDA 13.0 PyTorch、仅装精简模板核心包（总耗时约 1–2 分钟）：

```bash
cd /root
git clone https://github.com/Jaylor-Wang/minimax-h3-comfyui.git
chmod +x /root/minimax-h3-comfyui/scripts/*.sh

# 如尚未安装 ComfyUI，用 uv + 清华源并发安装（保留基础镜像 CUDA 13.0 PyTorch，跳过 ~1GB 示例缩略图）
PYPI_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"
python3 -m pip install --no-cache-dir -i "${PYPI_INDEX}" uv
git clone --depth 1 https://github.com/Comfy-Org/ComfyUI.git /root/ComfyUI
grep -Ev '^(torch|torchvision|torchaudio|comfyui-workflow-templates)([<>=!~ ]|$)' /root/ComfyUI/requirements.txt > /tmp/comfy_reqs.txt
uv pip install --system --no-cache --default-index "${PYPI_INDEX}" -r /tmp/comfy_reqs.txt
rm -f /tmp/comfy_reqs.txt
WT_SPEC="$(grep -E '^comfyui-workflow-templates([<>=!~ ]|$)' /root/ComfyUI/requirements.txt | head -n1 || echo 'comfyui-workflow-templates')"
uv pip install --system --no-cache --default-index "${PYPI_INDEX}" comfyui-workflow-templates-core comfyui-workflow-templates-json
uv pip install --system --no-cache --default-index "${PYPI_INDEX}" --no-deps "${WT_SPEC}"

# 安装核心自定义节点（默认清华源，已装 uv 自动并发；可选环境变量：PIP_INDEX_URL / GIT_MIRROR_PREFIX / INSTALL_OPTIONAL_NODES=1）
COMFYUI_DIR=/root/ComfyUI bash /root/minimax-h3-comfyui/scripts/install_nodes.sh
```

### 2. 按需下载模型（不占用系统盘）

优先使用 AutoDL 公共模型库挂载；如目标机房无对应模型，再用脚本下载到 `/root/autodl-tmp/models`（国内建议设 `HF_ENDPOINT=https://hf-mirror.com`）：

```bash
# 先预览下载清单与总大小
python3 /root/minimax-h3-comfyui/scripts/download_models.py --list-groups
python3 /root/minimax-h3-comfyui/scripts/download_models.py \
  --group core --group te-nvfp4 --group upscaler --group preview --dry-run

# 执行下载（可按需加 --group lora，或将 te-nvfp4 换为 te-int8）
HF_ENDPOINT=https://hf-mirror.com \
  python3 /root/minimax-h3-comfyui/scripts/download_models.py \
  --models-dir /root/autodl-tmp/models \
  --group core --group te-nvfp4 --group upscaler --group preview
```

### 3. 配置 AutoDL 官方开机自启钩子

AutoDL 容器开机钩子为 `/etc/autodl.sh`（而非 `/etc/rc.local`）：

```bash
cp /root/minimax-h3-comfyui/scripts/autodl_start.sh /etc/autodl.sh
chmod +x /etc/autodl.sh
```

手动测试启动与日志：

```bash
bash /root/minimax-h3-comfyui/scripts/start.sh
tail -n 30 /root/comfyui.log
```

### 4. 环境自检

```bash
python3 /root/minimax-h3-comfyui/scripts/check_env.py \
  --comfyui-dir /root/ComfyUI \
  --models-dir /root/autodl-tmp/models
```

## 保存并提交 AutoDL.art 审核前检查清单

1. **先做脱敏（默认预览，确认后加 `--apply`）**：
   ```bash
   bash /root/minimax-h3-comfyui/scripts/prepublish.sh
   bash /root/minimax-h3-comfyui/scripts/prepublish.sh --apply
   ```
2. 人工确认无 API Key、SSH 私钥、`.env`、个人素材及未授权/敏感 LoRA。
3. 保留 `/root/minimax-h3-comfyui` 目录在系统盘中，便于审核人员核对仓库内容与启动方式。
4. 关机后在 AutoDL 控制台 **更多操作 → 保存镜像**（只保存系统盘，不含 `/root/autodl-tmp`）。
5. 前往 AutoDL.art **发布镜像**，填写本仓库地址、运行环境、资源要求、端口 `6006` 及模型获取方式后提交审核。
6. 若仅个人复用，无需提交公开审核，直接使用保存的私有镜像即可（30GB 内免费，超出部分按 AutoDL 官方计费标准结算）。

## 优云智算（CompShare）部署与发布说明

优云智算与 AutoDL 的主要差异如下（依据 [优云智算官方文档](https://www.compshare.cn/docs/operation/gpu/usepublicmodel)）：

### 1. 公共模型库与模型目录

- 容器实例在所有可用区均可直接读取公共模型库 `/models`（文档示例亦见 `/model/HuggingFace/...`）；若模型未收录，可按上面方式用 `scripts/download_models.py` 下载到云硬盘或 `/root/models`。
- ComfyUI 不能直接读取公共模型库目录，需创建软链接（可使用官方 [sl.sh](https://compshare.cn-bj.ufileos.com/sl.sh) 交互脚本，或在启动时设置 `MODELS_DIR` 由 `scripts/start.sh` 自动软链接）。

### 2. 开机自启动（`/start.d/`）

优云智算自启动脚本需放在 `/start.d/` 并赋予执行权限（而非 `/etc/autodl.sh`）：

```bash
mkdir -p /start.d
cp /root/minimax-h3-comfyui/scripts/compshare_start.sh /start.d/compshare_start.sh
chmod +x /start.d/compshare_start.sh
```

如需指定 Conda 环境，可在环境变量中设置 `CONDA_ENV=<环境名>`；脚本默认监听 `8188` 端口，日志写入 `/tmp/compshare_start.log` 与 `/root/comfyui.log`。

### 3. 端口与网络访问

- **华北二A / 上海二B**：支持独立公网 IP 与外网防火墙规则，可在「配置防火墙」中放行所需端口，且支持云硬盘数据盘挂载。
- **其他可用区**：无独立公网 IP，仅支持 HTTP/TCP（不支持 UDP），默认开放 HTTP `8888` 与 TCP `23`；需在「配置开放端口」中添加容器内 ComfyUI 端口（如 `8188`），注意每次保存为**全量替换**。

### 4. 制作私有镜像与发布社区镜像（关键差异）

1. 先执行脱敏脚本并人工核查敏感文件：
   ```bash
   bash /root/minimax-h3-comfyui/scripts/prepublish.sh --apply
   ```
2. **保持实例开机状态制作镜像**（与 AutoDL 关机保存相反！参考 [制作私有镜像](https://www.compshare.cn/docs/operation/gpu/releasecommunity)）。100GB 镜像大约需要 15 分钟。
3. 优云智算镜像采用**分层存储**：删除旧镜像层里的文件不会缩小新镜像体积，若需瘦身必须从干净的小基础镜像重新构建；创建实例时镜像只读层不扣减已购买的系统盘容量。
4. 发布到社区时点击控制台顶部「发布社区镜像」，填写说明、推荐配置、端口与模型获取方式（最小加价单位 `¥0.01/时`；收费版本可在高级设置开启「仅应用访问」防复制）。官方预计 **3 个工作日** 完成审核（[发布社区镜像](https://www.compshare.cn/docs/operation/image/imagecommunity)）。

> 提示：数据盘仅华北二A / 上海二B 支持；若实例已删除但未解绑/删除独立数据盘或云存储，仍可能继续计费或按期回收（见 [回收规则](https://www.compshare.cn/docs/operation/charge/recycle)）。

## License

本仓库原创脚本与文档采用 [MIT License](LICENSE)。所有第三方代码仓库与模型权重归其各自权利人所有，使用及再分发前请自行核对相应许可证。
