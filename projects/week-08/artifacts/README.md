# Artifacts

本目录存放可重新生成的中间产物与运行期日志，默认被 `.gitignore` 忽略（仅保留本 README）。

## 目录内容与重建方式

| 路径 | 说明 | 重建方式 |
|---|---|---|
| `3d/luoyi_pixel_atlas.png` | 256×256 像素贴图图集（16×16 网格，固定种子 518；已内嵌进 `.bbmodel` 与 `.glb`） | `python -X utf8 code/build_blockbench.py` |
| `logs/api_calls.jsonl` | **每次真实 DeepSeek API 调用的完整 prompt、局部感知输入、原始输出、tokens 与美元成本日志**（运行期自动追加，约 3+ MB，不入 Git） | 由 `code/agents.py` 每次调用后自动写入 |

## 说明
- Blender 工程 `.blend` 与 4 张 Cycles 渲染图、12 张网页实测截图、9 个 Blockbench `.bbmodel`、GLB 与 SQLite 数据库等最终交付物均直接保存在受版本管理的 `research/outputs/` 与 `web/` 中，不在本目录重复保留副本。
- 所有 API Key 仅从本地 `.env`（已忽略）或环境变量读取，绝不写入本目录或 Git 历史。
