# Workflows 目录说明

本仓库默认**不包含**第三方私有工作流 JSON 或受限/敏感 LoRA 引用。

## 合规口径

- 已参考公开 MiniMax H3 Reference-to-Video 工作流架构（`MiniMaxH3ReferenceToVideo` + `SelfLiftH3Sampler` + `BlockSparseAttention`）整理依赖清单与脚本。
- **已剔除** `MysticXXX` 等可能触发版权或内容合规风险的第三方 LoRA，也未收录无明确公开源码仓库的节点引用（例如部分闭源/仅网盘分发的中文辅助节点）。
- 本仓库不包含任何 `.safetensors` 权重、参考素材（图片/视频/音频）或生成输出文件。

## 添加你自己的工作流

1. 在 ComfyUI 中测试并确认工作流无 API Key、无个人路径、无敏感 LoRA 依赖。
2. 导出干净的 Workflow JSON 放入本目录（不要提交 `input/` 或 `output/` 中的素材）。
3. 核对工作流里加载的文件名与 `config/models.json` 中的 `local_path` 一致。
4. 若想在无 `忽略多组孤海` / `TFL Text` 节点的环境运行，请将对应节点替换为 ComfyUI 原生节点或 `ComfyUI-KJNodes` 节点。
