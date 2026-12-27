# Code

Week 9 只需要一个脚本：对离线五幕原型做自动走查并截图。其余“代码”就是原型本身（单文件 HTML/CSS/JS）与投影片脚本：

- [`../slides/public/demo/five-scenes.html`](../slides/public/demo/five-scenes.html)：五幕互动原型（状态机、SVG 场景、Go 简化规则、行旅账本）。
- [`../slides/scripts/reslides.mjs`](../slides/scripts/reslides.mjs)：调用本地 `reslides-main` 的跨平台包装。
- [`../slides/scripts/shoot.mjs`](../slides/scripts/shoot.mjs)：逐页截图 + 溢出/控制台检查（读 `dist/`）。
- `capture_demo.mjs`（本目录）：用 Playwright（msedge）走通五幕 → 验证账本 15 条、0 报错 → 截图输出到 `../slides/public/images/` 与 `../research/outputs/screenshots/`。

## 运行

在 `projects/week-09` 目录下：

```powershell
node code/capture_demo.mjs
```

依赖：本地 `reslides-main` 中的 `playwright-core`（只读复用，可用环境变量 `RESLIDES_DIR` 指向别处）与系统已安装的 Microsoft Edge（脚本用 `channel: 'msedge'`，无需另外下载浏览器）。

## 原理提示

- 五幕共享一个 `ledger` 数组，每条含 `{id, tier, label, source}`；账本底部按 `据/推/设` 实时计数。
- Go 规则：`goGroup` 用 BFS 数气；`goTry` 处理落子、提子、禁自杀与简单劫；老聃（白）的评分函数偏好气多、提子少、接触少，对应“不争”的棋风推论（非史料）。
- 所有史料引文与等级出处见 `../sources/processed/five_scenes_data.json` 与 `../research/references/references.md`。
