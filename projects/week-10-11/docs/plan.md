# Week 10–11 实施计划：云原公开部署、BYOK 与验证闭环

> 项目：孔子适周问礼 · 五幕行旅（3D 历史模拟）  
> 源项目：`projects/Final Project/`（只读参照，不修改）  
> 工作目录：`projects/week-10-11/`  
> 最近同步：2026-12-28（同步最新 Final Project：玩家自带 Key、三栏精简、死路由/冗余清理）  
> 公开网址：**https://five-scenes-journey.pages.dev/**（Cloudflare Pages 实际项目名 `dhg508`）  
> **范围冻结（Scope Frozen · 2026-12-28，Week 11 封版）**：不再新增幕次、玩法或模块；后续只做封版清理、bug 修复、论文/证据文档、测试与部署维护。冻结范围为下方“必须保留”的既有能力。  
> **最终目录整理（2026-12-29）**：顶层只保留 `README.md`、`docs/`、`data/`、`src/`、`tests/`、`paper/`。原 `web/`、`functions/`、`scripts/` 与 `package.json`/配置移入 `src/`；`code/`、`sources/`、`skills/`、`research/`、`questions.md`、`要求*.txt`、`AGENTS.md`、`opencode.json`、`docs/architecture-explainer.html` 已删除；研究笔记/日志保留在 `data/notes/`，截图输出改为 `tests/.output/screenshots/week10/`。下文历史记录中的旧路径反映整理前状态；当前运行与测试命令见 `README.md`（`cd src` 后运行 `npm`）。

## 1. 范围（Scope）

必须保留：
- 五幕：鲁城门装车 → 宋郑之野观风 → 周守藏室问礼 → 庭院孔老弈棋 → 洛邑河边赠言。
- Three.js 3D 场景、第一人称行走、点击器物/牌匾查证、舞台动作与程序化落子/提子。
- 行旅账本与「据 / 推 / 设」三态统计：最少 15 条（5/6/4），四则礼案全问 18 条（8/6/4）。
- 19 路对弈：四枚座子、白先、43 手，第 36 手黑提一子；终局黑 23、白 23、共 46 子（黑提白 1）。
- 史料库（25 来源 / 36 段史料 / 39 项要素）、证据卡及完整出处。
- 三栏界面：**这一幕 / 自由对话 / 行旅账本**（按最新 Final Project 删除“礼院纪事”栏目及其前端入口）。
- **BYOK 自由/自动对话**：玩家在“自由对话”页输入自己的 DeepSeek API Key 后开启真实对话；Key 仅存本标签页 `sessionStorage`，随请求头 `X-DeepSeek-Key` 发往同源 Function。未输入 Key 时五幕、3D、对弈、账本照常可玩，不发起对话请求、不伪造回答；公开站不保存维护者 API Key。

不在本次范围（Non-goals）：
- 不改写既有历史结论、证据等级、幕次或对局着法；不新增史料。
- 不把模型生成内容当作历史证据，不以后世文本替代前 518 年可及史料。
- 不恢复“礼院纪事”前端或 `/api/agent_step`、`/week08` 死路由。
- 不实现多用户共享/持久化服务器；每位访客独立会话，刷新重置。
- 不保存维护者 Key、不把任何真实 Key 写入前端/仓库/日志；不租用 VPS。
- 不伪造用户测试反馈；未获得真实反馈前不把第 4 项标记为完成。

## 2. 历史边界与红线

1. **三态标记**：`evidenced 据` 只表示有传世文本出处，不等于同时代实录或考古实证；`inferred 推` 是合理推论；`invented 设` 是交互/可玩性设计。每条账本条目必须有有效三态标记、名称与来源说明。
2. **年代边界**：角色只处于约公元前 518 年。`PAS-11`（《庄子·天运》）、`PAS-35`（《汉书·艺文志》“礼失而求诸野”）、`PAS-36`（《论语·子罕》“逝者如斯”）的 `era_accessible_to_agents=0`，不得进入任何检索或 prompt。
3. **对弈边界**：史料只证“弈”存在；19 路盘制、棋风为推；这局 43 手及落子/提子交互为设。不得声称史料记载了这盘棋。
4. **答话边界**：模型输出若含后世书名、朝代名、后世棋经/“围棋”等禁用词，整条 422 拒收，不写回对话。
5. **BYOK 密钥边界**：玩家 Key 只存浏览器本标签页 `sessionStorage`；只通过 `X-DeepSeek-Key` 发给同源 `/api/dialogue/say|auto`；Worker 仅在单次请求内存中使用并转发 DeepSeek，不写日志/数据库/文件、不回显；**不得**读取或回退 `env.DEEPSEEK_API_KEY`；Cloudflare Pages 不配置维护者 Key。
6. **诚实边界**：无玩家 Key 时前端预检提示并停止（不请求）；服务端缺请求头返回 401 `missing_player_api_key`，不伪造答话。

## 2.1 `/goal` 绑定模板

```text
/goal 在 projects/week-10-11 维护并验证「孔子适周问礼 · 五幕行旅」Cloudflare Pages 公开版（BYOK）：
先读 docs/plan.md 的范围/红线/Non-goals 与 docs/user-feedback.md，不得改写历史证据边界；
规则在 src/core/*.js，史料/证据唯一数据源为 data/evidence.json（据/推/设）与 data/passages.json（PAS-11/35/36 永远屏蔽）；
前端保持 web/app.js 的 /api/* 契约与三栏 UI，玩家 Key 仅由页面 sessionStorage 经 X-DeepSeek-Key 传给同源 functions/ Worker，
Worker 不得读取 env.DEEPSEEK_API_KEY；每轮改动后必跑 npm run check:static && npm test && npm run build；
涉及界面/流程再跑 npm run test:e2e，部署后跑 PROD_URL=https://five-scenes-journey.pages.dev npm run test:e2e:prod；
不得伪造用户反馈、部署结果或测试通过；完成后更新 docs/plan.md 执行记录与 docs/user-feedback.md。
```

## 3. 技术方案（BYOK）

```text
浏览器（Cloudflare Pages 静态资源，每访客独立会话）
  ├─ web/app.js（三栏 UI：这一幕 / 自由对话 / 行旅账本）
  │    └─ 玩家 Key：input[type=password] → sessionStorage（关闭标签页清除）
  ├─ web/static-api.js（拦截 /api/*；规则本地运行）
  │    ├─ src/core/journey.js + go.js + world.js + data/*.json
  │    └─ 仅 /api/dialogue/say|auto：附带 X-DeepSeek-Key → 同源 Function
  └─ Cloudflare Pages Function（functions/api/dialogue/{say,auto,status}.js）
       └─ src/core/worker.js + prompts.js
            ├─ 前 518 年时代安全检索、prompt 构造、越界词过滤
            ├─ 单次请求内存使用 X-DeepSeek-Key → api.deepseek.com
            └─ 不读 env.DEEPSEEK_API_KEY、不写日志、不回显 Key
```

- **静态规则**：`code/journey.py` 的确定性五幕规则、`go_engine.py` 棋规与 `world.py` 裁判逻辑以 ES Module 移植到 `src/core/`，与渲染解耦。
- **状态模型**：每位访客的 `Journey` 实例只在浏览器内存；刷新即重置；无共享状态、无持久 DB。
- **数据**：`scripts/export_static_data.py` 从只读 SQLite/技能文件导出 `data/*.json`；浏览器与 Worker 打包引用。
- **构建/部署**：`scripts/build.mjs` 组装 `dist/`（仅 4 个运行时 GLB，不含未引用节点 JSON）；`wrangler pages deploy dist --project-name=dhg508`。Cloudflare 项目实际名为 `dhg508`，生产域名为 `five-scenes-journey.pages.dev`。

## 4. 分步执行与状态

### 阶段 0：计划、边界与示意图
- [x] Plan 模式复述范围/历史边界并确认关键问题。
- [x] `docs/plan.md`、`docs/architecture-explainer.html`、`AGENTS.md`（BYOK 版）。
- [x] `opencode.json` 配置 `@playwright/mcp@latest`。

### 阶段 1：静态移植、BYOK 同步与清理
- [x] 从最新 Final Project 同步 `web/app.js`、`styles.css`、`index.html`、`code/*.py`、`capture_journey.mjs`、`code/README.md`、`questions.md`、`research/design/design_doc.md`。
- [x] 保留 Cloudflare 静态适配与移动端 CSS；文案改为同源 Function / 玩家自付费用。
- [x] 导出 `data/*.json`（25 来源 / 36 史料 / 39 要素）。
- [x] 移植 `src/core/{go,world,prompts,journey}.js`。
- [x] 改造 `src/core/worker.js`、`functions/api/dialogue/*`、`web/static-api.js` 为 BYOK。
- [x] 删除冗余：`code/code/`、`code/__pycache__/`、`docs/source_project_readme.md`、`web/luoyi_scene.glb`、`web/scene_nodes.json`、`web/*_nodes.json`、`functions/api/agent_step.js`、旧 `.wrangler`/`test-results`/临时日志/旧截图。
- [x] 调整 `scripts/build.mjs` 只打包 4 个运行时 GLB；`scripts/check-static.mjs` 增加 BYOK/旧栏目/死路由/冗余检查。

### 阶段 2：LLM Function 与安全（BYOK）
- [x] `/api/dialogue/say|auto` 从 `X-DeepSeek-Key` 读取玩家 Key；缺失返回 401 `missing_player_api_key`；无效 Key 映射 401 `invalid_player_api_key`。
- [x] `/api/dialogue/status` 返回 `mode: "byok"`、`configured: false`；不泄露任何 Key。
- [x] `wrangler pages functions build` 打包通过（不调用真实 API）。
- [x] 单元 mock 覆盖：无 Key 401、格式错误 401、200 正常、Key 仅用请求头不用 env、上游 401/500 映射、不泄露 Key/上游正文、422 时代越界、自动行动白名单。

### 阶段 3：三层验证
1. **静态门槛（<1s）**：`npm run check:static` — JSON/证据三态/年代屏蔽/BYOK 边缘/旧栏目清理/语法/密钥扫描。
2. **单元与集成**：`npm test` — 围棋 43 手/提子、五幕 15 与 18 账本、证据边界、检索隔离、答话越界、Worker BYOK mock、静态适配层。
3. **浏览器 E2E**：
   - [x] 本地：`npm run test:e2e`（静态预览自动启动）：五幕全流程、账本 18、对弈终局 46 子、三栏无“礼院纪事”、无 Key 提示不请求不伪造、保存 Key 只在 sessionStorage 且界面脱敏、清除恢复、移动视口；0 console/page error、0 4xx/5xx。
   - [x] 线上：`PROD_URL=https://five-scenes-journey.pages.dev npm run test:e2e:prod`（冒烟 + 移动视口）通过。

### 阶段 4：Cloudflare 部署与密钥清理
- [x] `wrangler whoami` 确认 OAuth 登录（email zyxz0130@gmail.com）。
- [x] 识别实际 Pages 项目为 `dhg508`（生产域名 `five-scenes-journey.pages.dev`）；修正 `package.json`、`wrangler.toml`、README/AGENTS/文档中的项目名命令。
- [x] 删除维护者加密变量：`npx wrangler pages secret delete DEEPSEEK_API_KEY --project-name=dhg508` → Success。
- [x] 部署 BYOK 版本：`npx wrangler pages deploy dist --project-name=dhg508 --branch=main --commit-dirty=true` → 成功。
- [x] 线上 `GET /api/dialogue/status` → `configured:false, mode:"byok", player_key_required:true`。
- [x] 线上用源项目 Key **仅在页面输入**完成一次真实 BYOK 对话；页面仅显示 `sk-••••91dd`；页面 HTML 不含完整 Key；点击清除后 `sessionStorage=null`，未写入云端任何 secret。
- [ ] 在**另一台物理设备/手机**上由用户人工打开确认（Pixel 7 自动化视口已通过，不算物理设备实测）。

### 阶段 5：两位组外朋友实测与防回归
- [x] 用户确认两条反馈分别来自**两位组外朋友**（A / B）；测试者姓名、设备、浏览器、详细操作步骤与截图未提供（如实标注，不编造）。
- [x] 在 `docs/user-feedback.md` 如实记录反馈原话（用户转述）、缺口与证据口径备注。
- [x] 两处反馈 → 实质修复 → 永久回归测试：① 删除“礼院纪事”重复模块（三栏精简）；② 自由对弈改为固定 43 手棋局逐手回放并修正落子/提子/回退重摆。两项对应修复均已由最新 Final Project 同步进本地，回归测试通过。
- [x] 反馈记录已写明“历史棋局”无来源元数据，项目仍按「设（设计/模拟对局）」呈现，不升级为「据」。

## 5. 完成判据（Definition of Done）

- [x] `npm run check:static` PASS。
- [x] `npm test` 全部 PASS（48 用例）。
- [x] `npm run build` 成功，`dist/` 含前端、4 个 GLB、数据与 docs。
- [x] 本地 E2E 全流程 PASS；截图存 `research/outputs/screenshots/week10/`。
- [x] 公开 URL 可访问；`PROD_URL` 冒烟 + 移动视口 PASS；BYOK 真实调用验证通过。
- [x] `docs/plan.md`、`docs/architecture-explainer.html`、`AGENTS.md`、`docs/user-feedback.md` 与实现一致；无维护者 Key、无 `.env`/`.dev.vars`。
- [x] 两位组外朋友反馈已按用户转述记录（A：栏目重复；B：对局水平/落子 bug），两处修复均有永久回归测试并回归通过；测试者细节未提供处如实标注。
- [ ] 另一台物理手机/电脑人工确认（待用户完成）。

## 6. 执行记录

### 2026-12-28 BYOK 同步与清理记录

| 检查 | 命令 | 结果 |
|---|---|---|
| 源项目比对 | 只读比对 `Final Project` 与 `week-10-11` | 发现 14 个变更文件 + BYOK/三栏精简/死路由清理；已同步 |
| 静态门槛 | `npm run check:static` | PASS · 25 来源 / 36 史料 / 39 要素 / 账本 8+6+4 / 13 个 JS 文件；BYOK 与旧栏目检查通过 |
| 单元/集成 | `npm test` | PASS · 6 文件 48 用例（go 6、journey 11、evidence 7、prompts 7、static-api 5、worker 12） |
| 构建 | `npm run build` | PASS · `dist/` 仅含 4 个运行时 GLB（gate/wilds/luoyi_five_scenes/river），无未引用节点 JSON |
| Functions 打包 | `npx wrangler pages functions build --outfile=artifacts/functions-build/worker.js` | PASS · Compiled Worker successfully |
| 本地 E2E | `npm run test:e2e` | PASS · 2 tests / 3.3 min（五幕 BYOK 闭环 + 移动视口）· 账本 18 条（8/6/4）· 对弈终局 46 子 · 0 console/page error · 0 4xx/5xx |
| 线上冒烟 | `PROD_URL=https://five-scenes-journey.pages.dev npm run test:e2e:prod` | PASS · 2 tests / 16.4 s（BYOK 冒烟 + 移动视口）· 0 非预期错误 |
| 线上真实 BYOK | 线上页面输入源项目测试 Key → 提问 → 清除 | HTTP 200 · deepseek-flash · 1906 ms · 2617 tokens · $0.000148 · 页面仅显示 `sk-••••91dd` · 清除后 `sessionStorage=null` · 0 页面错误 |

### 已清理的冗余/错误文件

- `code/code/`（嵌套重复的旧代码副本）、`code/__pycache__/`、`.wrangler/`、`test-results/`、`artifacts/functions-build/`、临时日志；
- `web/luoyi_scene.glb`、`web/scene_nodes.json`、`web/*_nodes.json`（页面未引用；构建不再复制）；
- `docs/source_project_readme.md`（过期副本）；
- `functions/api/agent_step.js`（前端入口已移除的未用 Function）；
- 旧版 BYOK 前截图（重新生成 BYOK 截图）；
- 修正：`web/app.js` 中“本机服务器/artifacts/logs…”文案改为 Cloudflare Function / 浏览器会话；`web/index.html` 欢迎页由“Key 不进入前端”更正为“玩家 Key 仅存本标签页”；Cloudflare 项目名从文档旧写法 `five-scenes-journey` 更正为实际 `dhg508`。

### 2026-12-28 两位组外朋友反馈记录（用户转述）

用户确认以下两条反馈分别来自两位组外朋友（A / B），未提供测试者姓名、设备/浏览器、详细操作步骤、截图及聊天原文；已如实记入 `docs/user-feedback.md`，不编造细节。

| # | 反馈原话（用户转述） | 修复 | 永久回归测试 | 状态 |
|---|---|---|---|---|
| 1 | “礼院纪事”和“自由对话”两个模块有重复（已修复） | 删除“礼院纪事”栏目及 `renderWorldTab/runWorldStep/worldAuto`、`tab-world`、相关样式与 `/api/agent_step` 适配；只保留三栏 | `scripts/check-static.mjs`（旧 token/旧文件清理断言）；`tests/e2e/journey.spec.mjs`（tab 数为 3、无“礼院纪事”）；`tests/e2e/prod.smoke.spec.mjs` | 已修复，回归通过 |
| 2 | 模拟的对局水平低，人物落子有 bug（已修复 bug，并导入了一盘历史棋局） | 第四幕改为固定 19 路 43 手棋局逐手回放（不再使用自由对弈 AI/自由选点）；修正 19 路边界提子，第 36 手黑提第 7 手白一子；3D 落子/提子/回退重摆按固定记录驱动 | `tests/unit/go.spec.js`（43 手合法、capture `[78]`、黑 23/白 23/46 子）；`tests/unit/journey.spec.js`（`go_move` 拒绝、回退/重开、落子手势 2.55 s）；`tests/e2e/journey.spec.mjs`（自动走完 43 手、3D 46 子、提子堆 1） | 已修复，回归通过；棋局证据等级仍为「设」 |

- 关于“历史棋局”：`sources/processed/imported_game.json` 仍不含对局来源/年代/对局者等元数据，项目不将其升级为「据」；已在反馈记录注明，如后续提供可核验棋谱出处再修订证据口径。
- 本轮文档更新后重新运行：`npm run check:static`、`npm test`、`npm run build`、`npm run test:e2e:prod`，并重新部署 `docs/` 到线上。

### 2026-12-28 Week 11 封版、页脚说明与论文材料（要求2.txt 执行记录）

- **封版**：顶部已写入“范围冻结（Scope Frozen · 2026-12-28）”；不自新增幕次/模块。
- **清理审计**：`npm run check:static` 新增检查：页脚 `#page-about` 存在并包含历史背景/据·推断·设/AI 工具；所有 UI `data-action` 在 `src/core/journey.js` 有处理器；运行时代码无 `TODO/FIXME`；页面无 `<pre>`/裸状态 JSON；`.gitignore` 覆盖 `.env`、`.env.*`、`.dev.vars`、`*.key`、`artifacts/**`、`node_modules/`、`dist/`。
- **页脚**：`web/index.html` 增加 `#page-about`（3 句）：约前 518 年孔子适周问礼背景与南宫敬叔视角；“据（传世文献出处）/推断（合理推论）/设（可玩性设计）”区分；AI 工具（OpenCode 中 DeepSeek 模型 + 玩家自带 Key 的 DeepSeek Chat Completions）。`web/styles.css` 增加桌面与移动端样式。
- **测试**：`npm run check:static` PASS；`npm test` 48/48 PASS；`npm run test:e2e` 2/2 PASS（2.9 min，五幕 BYOK 闭环 + Pixel 7 移动视口，包含页脚/无裸 JSON/无 TODO 断言）。
- **部署**：`npx wrangler pages deploy dist --project-name=dhg508 --branch=main --commit-dirty=true` → 成功；`PROD_URL=https://five-scenes-journey.pages.dev npm run test:e2e:prod` → 2/2 PASS（线上冒烟含页脚/三栏/无 TODO 断言 + 移动视口，15.9 s）。
- **论文材料**（英文，署名 Zhang Yang）：
  - `paper/` 从模板复制；`paper/evidence.csv` 为 10 条五栏证据（5 据 + 2 推断 + 3 设，上一版）；
  - `python paper/make_evidence_table.py` 生成 `paper/evidence-table.tex`（10 行，自动生成，不手敲，上一版）；
  - `docs/schematic.png`（架构面板 2× 截图）保存并复制到 `paper/schematic.png`；
  - `paper/main.tex`：六节英文正文，约 1,840 英文词（上一版，1.5 倍行距、图宽 0.92\textwidth、表格 10 行）；摘要/正文/表格/图/参考文献均按 biblatex-chicago 配置；引用 3 项学术文献（时尚 2025；Chapman 2016；Bogost 2007）+ Rollinger 2018 书评 + 一手史料（史记、礼记、论语、左传、汉书）；bogost2007/chapman2016 未写未核对页码，shishang2025 用已核对 pp. 198–201，rollinger2018 用 pp. 174–176；
  - `paper/references.bib` 写好 Chicago 条目；
  - `paper/` 最终保留：`evidence.csv`、`make_evidence_table.py`、`evidence-table.tex`、`references.bib`、`main.tex`、`schematic.png`、`design-paper.pdf`；重复的 `dhg508-paper.zip` 已在最终清理中删除（上传 Overleaf 直接用 `paper/` 内文件）。
- **PDF 状态**：用户已用 Overleaf（XeLaTeX）编译上一版 PDF（8 页、523,519 字节）；用户确认不做压缩，已恢复到上一版 paper：旧 PDF 保存为 `paper/design-paper.pdf`，压缩尝试（1,703 词/8 行表/new layout）已撤回。

### 2026-12-29 最终目录结构整理（完成）

- 顶层现在仅保留：`README.md`、`data/`、`docs/`、`src/`、`tests/`、`paper/`（`npm run check:static` 强制校验）。
- `web/`、`functions/`、`scripts/` 与 `package.json`、`package-lock.json`、`playwright.config.js`、`vitest.config.js`、`wrangler.toml`、`.gitignore`、`.env.example` 移入 `src/`；所有 npm 命令在 `src/` 目录执行。
- 删除：`code/`、`sources/`、`skills/`、`research/`、`questions.md`、`要求.txt`、`要求2.txt`、`AGENTS.md`、`opencode.json`、`docs/architecture-explainer.html`、旧 `dist/` 等临时物；研究笔记/日志保存到 `data/notes/`，`data/evidence.csv` 留存；测试截图改输出到 `tests/.output/screenshots/week10/`（gitignored）。
- `src/web/static-api.js` 改为 `../core/journey.js`；构建把 core 输出到 `dist/core/`；`src/functions/api/dialogue/*` 改为 `../../../core/worker.js` 并通过 `wrangler pages functions build`。
- 单元测试取消对 `vitest` 裸导入（`globals: true`），E2E 使用 `src/node_modules/@playwright/test`，`tests/unit/helpers.js` 以文件位置定位项目根；删除已不存在的 Python `code/go_engine.py` 断言，改为检查 JS `src/core/go.js`。
- 复验：`npm run check:static` PASS（top-level 6 entries）；`npm test` 48/48 PASS；`npm run test:e2e` 2/2 PASS（3.0 min，五幕闭环 + Pixel 7）；`npm run build` PASS；`wrangler pages functions build` PASS；`npm run deploy` 部署成功（Cloudflare 项目 `dhg508`）；`npm run test:e2e:prod` 2/2 PASS（约 17.3 s，线上冒烟 + 移动视口）。
- 清理生成物：删除 `src/node_modules`、`src/dist`、`src/.wrangler`、`tests/.output` 等本地缓存/输出；最终顶层仅 6 项。
- Git 同步：已提交并 push 到 `origin/main`（commit `24f3c78`；本机 `projects/week-10-11/` 已纳入版本库）。
- 最终复查清理（2026-12-29）：删除未引用旧库 `src/web/five_scenes.db`、重复打包文件 `paper/dhg508-paper.zip`；清理 `src/.gitignore` 旧 DB 例外；更新 `README.md`、`docs/plan.md`、`docs/user-feedback.md` 与 `paper/main.tex` 顶部注释（不再要求 zip）；`check-static` 新增断言防止 `five_scenes.db` 回流；`node src/scripts/check-static.mjs` PASS。

### 交付说明（用户确认不再作为待办）

- 物理手机人工确认：用户确认不再补做；自动化 Pixel 7 移动视口已通过。
- 两位组外朋友的设备/浏览器/操作步骤/原始截图未提供：用户确认不再补做，`docs/user-feedback.md` 中如实保留“未提供”。
