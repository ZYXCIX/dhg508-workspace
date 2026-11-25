# Code

Project-specific scripts, notebooks, apps, and reusable code go here when the
project needs them.

- `journey.html` — v2 五场动画：鲁城门／宋郑之野／守藏室／庭院弈棋／洛邑河边。第一人称「我」（南宫敬叔），Minecraft 式方块人物，单文件、离线可用；`?voxel=0` 回退旧平滑人物，`?px=0|2|3` 调像素化。
- `index.html` — `/code/` 的入口，保留查询参数并跳到 `journey.html`。
- `blockbench/` — Blockbench 源模型：`cast.bbmodel`、三位单体、坐姿变体、64×64 图集、五场布景（`gate/road/archive/court/river`）、`viewer.html`、`scene.html`、`journey3d.html`（五场第一人称 3D）；可导出 GLB/Java Entity。
- `chat_server.py` — 可选的 DeepSeek 代理，给「自由对话」用；没有 key 时自动回退本地即兴池。
- `build_db.py` / `validate.py` / `query.py` — 史料库的建库、校验、查询。

Keep this directory minimal until there is real code to organize.
