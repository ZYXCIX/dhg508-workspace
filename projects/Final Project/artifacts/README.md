# artifacts/

本目录存放本地运行/验证产生的大文件、日志与临时脚本，**默认被 `.gitignore` 忽略**（仅本说明文件入库）。内容可删除或按下文重建，不属于论文与交付物的必需文件。

## 当前内容

| 路径 | 说明 | 重建方式 |
|---|---|---|
| `logs/api_calls.jsonl` | 真实 DeepSeek 对话调用记录（提示词、局部感知、输出、tokens、成本）；含玩家自带 Key 发起的调用，不含 Key 本身 | 运行 `python -X utf8 code/server.py` 并在页面输入玩家自己的 Key 后对话 |
| `server.log` | 本地服务器运行日志 | 启动 `code/server.py` 时重定向输出 |
| `3d/` | 中间或试生成的 3D 资产（GLB、节点映射等） | `python -X utf8 code/build_five_scenes.py` |
| `blender/` | Blender 渲染的中间产物 | `code/blender_five_scenes.py` |
| `bench_go.log`、`clearance_result.json`、`static_result.json` | 对弈自动走查与间隙校验的临时输出 | `code/capture_journey.mjs`、`code/verify_sim.py` 或目录内临时脚本 |
| `*.mjs`（`capture_replay_real.mjs`、`check_go_clearance.mjs` 等） | 对弈走查/间隙校验的临时脚本 | 一次性调试脚本，未纳入正式代码 |

## 注意

- 永远不要在本目录保存 API Key；本地 `.env` 已删除（`.gitignore` 仍会忽略未来新建的 `.env`，它只用于可选的 `DEEPSEEK_MODEL` / `DEEPSEEK_BASE_URL` 非密钥配置，不含 Key）。
- 需要提交的最终产物（渲染图、`.blend`、GLB、数据库等）在 `research/outputs/` 与 `web/`，不在本目录。
