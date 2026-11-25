# Week 9 · 孔子见老子

本周工作：为「孔子与老子对话」的模拟建立史料基础。

## 目前成果

- **五场对话动画（v2）**：`code/journey.html`，320×180 逻辑坐标、960×540 3× 栅格；第一人称「我」（南宫敬叔）视角，画面里不出现我；同行的「竖子」为可见方块随从；人物为 Minecraft 式方块小人，背景仍为绢本设色；室内外五场（鲁城门→宋郑之野→守藏室→庭院弈棋→洛邑河边），庭院改为孔老对弈、我在一旁观战（明标拟构）；`?detail=0` 可关背景细节层，`?px=0|2|3` 调像素化。
- **视觉架构图**：`docs/architecture-explainer.html`，单文件设计文档；含系统架构、五场状态流程、守藏室／庭院平面图、渲染管线与史料边界。**不放进应用入口**，只作为文档保留。
- **Blockbench 源模型**：`code/blockbench/`，`cast.bbmodel` + `kongzi/laozi/shu` 单体 + 坐姿变体 + 64×64 图集；五场布景各一个原生模型（`gate / road / archive / court / river`）；`viewer.html` 三人预览，`scene.html` 守藏室旧版，`journey3d.html` 五场第一人称 3D：带入场页，人物会走动，发言时有表情与手势。
- **Vitest 测试**：`tests/journey.test.js` + `tests/blockbench.test.js`，52 项；检查五场、74 句、第一人称、孔老对弈标注拟构、17 路棋局、12 个 Blockbench 模型与文档链接。
- **史料数据库**：10 种文献、16 条文本、5 条系年异说、2 件碑刻／图像、10 项研究文献。
- **自由对话**：本地即兴池（离线可用）＋可选的 DeepSeek 代理（`code/chat_server.py`）；AI 生成的内容标为「AI 即兴」，不是史料。
- 资料来源：`sources/processed/passages.json`
- 建库与查询：`code/build_db.py`、`code/validate.py`、`code/query.py`
- 技能：`skill/SKILL.md`（索引；检索、维护、原则分在三个文件）
- 生成物：`artifacts/confucius_laozi.db`（不入 git，可重建）
- 说明：`research/notes/source_database.md`、`research/notes/scene_design.md`（v2 五场结构）、`research/notes/go_scene.md`（围棋场景的史料边界）
- 文献检索记录：`research/references/bibliography.md`（OpenAlex 查询、候选书目、阅读顺序）
- 展示大纲：`research/outputs/slides.md`（Reslides markdown，10 分钟，含讲者备注与计时）

```bash
python code/validate.py
python code/build_db.py
python code/query.py stats
python code/query.py list --topic 问礼
python code/query.py show P04

# 打开动画（直接双击也可以）
python -m http.server 8000
# 项目入口（预览 + 链接）：http://localhost:8000/
# 五场版：http://localhost:8000/code/journey.html
# 五场 3D：http://localhost:8000/code/blockbench/journey3d.html
# 守藏室 3D（旧版）：http://localhost:8000/code/blockbench/scene.html
```

3D 页面要读 `.bbmodel`，**不能双击打开**（浏览器会拦截模块与文件读取）。直接运行项目根目录的：

```bat
serve-3d.cmd
```

或手动 `python -m http.server 8000`，再访问上面的 3D 地址。

### 自由对话（可选 AI）

不用 AI 也能用：点「自由对话」，会从本地即兴池里抽一段新的对话，输入「礼」「仁」「道」「水」「龙」等词可以换题。

要用 AI 生成，不在 HTML 里写 key，而是走本地代理：

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
python code/chat_server.py
# 打开 http://127.0.0.1:8000/code/journey.html
```

没有 key 时，`/api/health` 返回 `{"ok": false}`，页面直接回退到本地即兴池；`/api/chat` 也会返回 503。固定剧本永远不依赖 API。

动画预览参数：

```text
?skip=1                 跳过开场，直接进入对话
?skip=1&still=1&line=9  静态定格在第 9 句（不播放打字机、不做镜头移动）
?detail=0               关闭背景细节层（A/B 对比用）
?voxel=0                回退旧平滑人物（对比用）
?px=0                   关闭像素化（默认 3×）
?px=2                   较弱像素化
?px=3                   默认 3× 像素化
?scene=court            跳到「庭院弈棋」第一句
?end=1                  直接显示结尾字幕
?free=1                 直接进入自由对话（守藏室）
```

## 放进 Reslides

Reslides 仓库的 `package.json` 已把 `dev` 指向：

```text
C:/Users/37391/Desktop/课程/dhg508-workspace/projects/week-09/research/outputs/slides.md
```

在 Reslides 仓库运行：

```powershell
npm.cmd run dev
```

- 正常放映：`http://localhost:3031/`
- 讲者模式与计时：`http://localhost:3031/#/presenter/`
- 总览：`http://localhost:3031/#/overview/`
- 第 3 页的 iframe 使用 `research/outputs/public/journey.html`（v2 五场版）。改了动画后，复制一次：

```powershell
Copy-Item projects\week-09\code\journey.html projects\week-09\research\outputs\public\journey.html -Force
```

## 测试（Vitest）

```bash
npm install
npm test
```

`tests/journey.test.js` 用 jsdom 加载 `code/journey.html` 的脚本，stub Canvas 2D；`tests/blockbench.test.js` 检查 `.bbmodel` 与图集。检查：

- 五场与 74 句的分布（gate 5 / road 6 / archive 45 / court 10 / river 8）；
- 第一人称「我」＝南宫敬叔，画面不出现玩家身体；
- `cast` 只有孔子、老子、竖子，没有南宫敬叔；
- 围棋 17 路、20 手拟构开局、四隅 4-4、黑白各 10 手；
- 每句有 scene / shot / src / A–D 证据等级；
- Blockbench：7 个人物 `.bbmodel` + 5 个场景 `.bbmodel`、五场布景、17 路棋盘与 20 手棋、64×64 内嵌图集、六个面 UV、第一人称场景与 `journey3d.html` 换场；
- `index.html`、`chat_server.py` 的关键链接/字段；架构图作为 `docs/` 单独文档，不进入应用入口。

测试依赖只用于开发，不影响影片离线运行。

> PowerShell 可能拦截 `npm.ps1`；用 `npm.cmd run dev` 或 `cmd /c npm run dev`。

## 下一步

1. 核对纸本原文与《老子铭》拓片。
2. 补读 Graham、Galambos、巫雪如三项核心研究，并跟进 `research/references/bibliography.md` 里的 K07–K10，记录页码与论点。
3. 五场结构已落地（`code/journey.html`）；第四场已按作者要求改为孔老对弈、我旁观，台词用《论语·阳货》《论语·八佾》《老子》28／45／77 与《左传·襄公二十五年》，整场标「拟构」；下一步核定十七路棋盘的考古依据。
4. 给 v2 加音频（雨、火、落子、车轮）、玩家落子与 2–3 个选择；把「庭院弈棋」的截图或第二个 iframe 加进 `slides.md`。
5. Blockbench + Three.js 已把五场全部三维化（`code/blockbench/journey3d.html`：城门／雨路／守藏室／庭院／河边）；下一步给 3D 版补动作与对话状态机，再决定是否替换 2D 影片。

## 项目结构

```text
week-09/
├── index.html                 # 项目入口：预览 + 链接
├── serve-3d.cmd               # 启动本地服务器并打开五场 3D
├── docs/
│   └── architecture-explainer.html   # 单文件视觉架构图
├── tests/
│   ├── journey.test.js               # Vitest + jsdom
│   └── blockbench.test.js            # .bbmodel / 图集检查
├── package.json
├── vitest.config.js
├── research/
│   ├── design/design-document.md
│   ├── journal/research-journal.md
│   ├── notes/
│   │   ├── source_database.md
│   │   ├── scene_design.md
│   │   └── go_scene.md
│   ├── references/bibliography.md
│   └── outputs/
│       ├── slides.md
│       └── public/
│           └── journey.html
├── sources/
│   ├── raw/
│   └── processed/passages.json
├── artifacts/
│   └── confucius_laozi.db
├── code/
│   ├── build_db.py
│   ├── query.py
│   ├── validate.py
│   ├── journey.html          # v2：五场、绢本风、围棋
│   ├── index.html            # /code/ 入口，跳到 journey.html
│   ├── blockbench/
│   │   ├── cast.bbmodel
│   │   ├── kongzi.bbmodel
│   │   ├── laozi.bbmodel
│   │   ├── shu.bbmodel
│   │   ├── kongzi_seated.bbmodel
│   │   ├── laozi_seated.bbmodel
│   │   ├── shu_seated.bbmodel
│   │   ├── gate.bbmodel
│   │   ├── road.bbmodel
│   │   ├── archive.bbmodel
│   │   ├── court.bbmodel
│   │   ├── river.bbmodel
│   │   ├── cast_texture.png
│   │   ├── viewer.html
│   │   ├── scene.html
│   │   ├── journey3d.html
│   │   └── build_models.py
│   └── chat_server.py
└── skill/
    ├── SKILL.md
    ├── what-it-does.md
    ├── how-to-maintain.md
    └── principles.md
```
