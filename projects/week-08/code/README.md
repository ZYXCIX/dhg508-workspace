# Code

Week 8「孔子适周问礼」3D 自主 Agent 历史模拟的全部源码脚本：

| 脚本 | 作用 |
|---|---|
| `fetch_sources.py` | 从维基文库抓取 16 篇传世原文（《史记》2、《礼记》2、《孔子家语》《荀子》《庄子》、《论语》8、《道德经》）与 Wikimedia Commons 3 张参考图，写入 `sources/raw/manifest.json`（含 SHA-256 与许可，`action=raw` 抓取并支持重定向与 429 重试） |
| `build_db.py` | 由 `sources/processed/ask_rites_data.json` 与 `manifest.json` 构建并校验 SQLite 数据库 `web/ask_rites.db`（sources / passages / elements / v_elements_full） |
| `world.py` | 世界模拟状态机：5 节点空间图、邻接可达裁决、局部视听感知裁剪、宥坐欹器三态物理（虚欹 +26° / 中正 0° / 满覆）、前518年防时代错置词拦截、自主沉默权与事件流 |
| `agents.py` | 加载 `skills/*/SKILL.md`、SQLite 时代安全记忆检索、DeepSeek Chat Completions 调用（仅保留 DeepSeek）、JSON 动作解析与 `artifacts/logs/api_calls.jsonl` 成本留痕 |
| `server.py` | Python 标准库 `ThreadingHTTPServer` Web 服务（默认 `127.0.0.1:8008`），托管 `web/index.html`、vendored Three.js、GLB 与 `/api/*` 路由 |
| `build_blockbench.py` | 像素贴图生成器（含交领右衽胸襟、下摆缘边与织纹领缘）、9 个 Blockbench 原生 `.bbmodel` 模型生成（含层级关节与 `ritual_bow`/`walk_cycle` 动画）、直接导出关节层级 `research/outputs/3d/luoyi_scene.glb`（37 节点） |
| `blender_scene.py` | 桌面 Blender 5.4 无头脚本：导入 GLB、隐藏第一人称玩家模型 `char_nangong`、设置 `Closest` 像素纹理与东周秋阳灯光、Cycles 渲染 4 张图并保存 `.blend` |
| `verify_sim.py` | 端到端自动验证：数据库三态完整性、世界裁判边界、欹器物理、越界拦截、RAG 屏蔽后世层累、Blockbench/GLB/Blender 产物检查 |

## 常用命令（在 `projects/week-08` 目录下）

```powershell
python -X utf8 code/fetch_sources.py
python -X utf8 code/build_db.py
python -X utf8 code/build_blockbench.py
python -X utf8 code/verify_sim.py
python -X utf8 code/server.py
```
