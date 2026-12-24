# Workflows 目录说明

本仓库默认**不包含**第三方私有工作流 JSON 或受限/敏感 LoRA 引用。

## 合规口径

- 已参考公开 MiniMax H3 Reference-to-Video 工作流架构（`MiniMaxH3ReferenceToVideo` + `SelfLiftH3Sampler` + `BlockSparseAttention`）整理依赖清单与脚本。
- **已剔除** `MysticXXX` 等可能触发版权或内容合规风险的第三方 LoRA，也未收录无明确公开源码仓库的节点引用（例如部分闭源/仅网盘分发的中文辅助节点）。
- 本仓库不包含任何 `.safetensors` 权重、参考素材（图片/视频/音频）或生成输出文件。

## 已收录的脱敏合规工作流

- `minimax_h3_ref2va_clean.json`（UI 工作流，96 节点 / 75 连线）：前端导入 ComfyUI 使用。
- `minimax_h3_ref2va_clean_api.json`（API 工作流，33 个有效节点）：供后端 `/prompt` 调用。

### 已完成的脱敏与合规处理

- 已移除 RunningHub 云端对象存储预览字段（`#364 VHS_VideoCombine` 的 `videopreview`，含 `cos_url`、`bucket`、`objectKey` 等），重置工作流 UUID，输出前缀改为 `MiniMax_H3_`。
- 已移除 `#400`（`MysticXXX_MMH3-V1.safetensors`）和 `#345`（`H3_Fight_Flow_V1.safetensors`），并无损重连模型链（UI `#53 -> #342`、`#344 -> #343`；API `#53 -> #331`）。
- 已移除无连线的 `忽略多组孤海` 组开关节点（`#307/#308/#309/#363`），并将 `#263` 从第三方 `Text` 替换为 ComfyUI 原生 `PrimitiveStringMultiline`（`comfy-core`）。
- 已将模型引用对齐至 `config/models.json`：`taeh3_full.safetensors` → `taeh3.safetensors`、`Motion_Repair_V2.safetensors` → `Motion_Repair.safetensors`、`H3 速度滑块.safetensors` → `H3_SPEED_slider.safetensors`。
- 已修正 UI 节点 `#36`、`#38`、`#192` 的 `properties.models` 元数据 URL，使其与实际加载文件一致。

### 导入后注意事项

- **提示词输入（`#263`）**：已改为 `comfy-core` 原生 `PrimitiveStringMultiline`（`-> SetNode("提示词") -> #265.prompt`），无需额外安装 `TFL Text`。
- **输入素材槽位**：`LoadImage`、`LoadAudio`、`VHS_LoadVideo` 默认均为 `'None'` 或 `''`，运行前请填入素材或手动 Bypass 未用分组。
- **显存调优**：`#401 MiniMaxChunkFeedForward` 默认已设为 `chunks=4`（无画质损失；24GB 显存跑高分辨率可按需调至 `6`）。
- **文本编码器选择**：`#38 CLIPLoader` 默认引用 `qwen3vl_32b_minimax_h3_int8_convrot.safetensors`（`te-int8`）；若下载的是 `te-nvfp4`，请切换为 `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`。

## 添加你自己的工作流

1. 在 ComfyUI 中测试并确认工作流无 API Key、无个人路径、无敏感 LoRA 依赖。
2. 导出干净的 Workflow JSON 放入本目录（不要提交 `input/` 或 `output/` 中的素材）。
3. 核对工作流里加载的文件名与 `config/models.json` 中的 `local_path` 一致。
4. 若想在无 `忽略多组孤海` / `TFL Text` 节点的环境运行，请将对应节点替换为 ComfyUI 原生节点或 `ComfyUI-KJNodes` 节点。
