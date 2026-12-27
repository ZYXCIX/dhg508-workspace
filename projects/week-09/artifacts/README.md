# Artifacts

Large generated outputs and local rebuild products go here. This directory is ignored by git except for this README.

Week 9 的可重建产物与位置：

- `slides/dist/`（已由 `slides/.gitignore` 忽略）：`npm run build` 生成的静态站点，可用 `npm run preview` 本地预览；演示时也可直接使用。
- `research/outputs/slides/slide-01.png … slide-15.png`：`npm run shots` 生成的逐页校验截图（1920×1080），用于确认排版、中文渲染与无溢出。
- `research/outputs/screenshots/demo-01-gate.png … demo-05-river.png`：`node code/capture_demo.mjs` 生成的五幕原型截图，同时复制到 `slides/public/images/` 供投影片使用。
- 未入库的本地检查：`slides/.shots/`（如将来启用）、Playwright 临时文件。

> 本项目未在 `artifacts/` 放置大型数据；所有必要数据以小型文本/JSON 形式保存在 `sources/processed/` 与 `research/` 中。
