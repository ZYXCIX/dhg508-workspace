# 用户实测反馈（User Feedback）

> 规则：只记录真实发生的操作与反馈。未提供的信息明确写「未提供」，不得补写、猜测。
> 公开网址：**https://five-scenes-journey.pages.dev/**
> 最新部署：2026-12-28（UTC+8）BYOK 版（玩家自行输入 DeepSeek Key；已删除维护者 `DEEPSEEK_API_KEY`）
> 组外朋友实测：用户 2026-12-28 确认以下两条反馈分别来自**两位组外朋友**；测试者姓名、设备、具体操作步骤与截图未提供，如实留空/标「未提供」，未编造任何细节。

## 实测记录 #1（组外朋友 A）

- 测试者：组外朋友 A（用户 2026-12-28 确认来自两位朋友之一；姓名、与小组关系未提供）
- 日期 / 时区：2026-12-28（用户转述；具体时间未提供）
- 设备 / 操作系统 / 浏览器：未提供
- 网络：未提供
- 公开网址打开结果：未提供
- 操作路径（逐步）：未提供；反馈涉及“礼院纪事”与“自由对话”两个模块
- 实际感受（原话，用户转述）：“‘礼院纪事’和‘自由对话’两个模块有重复（已修复）。”
- 困惑、错误或历史偏移：两个模块功能重复/重叠；具体点击路径与截图未提供
- 是否完成五幕 / 停在哪一步：未提供
- 截图 / 聊天原文存放位置：无附件；来源为用户 2026-12-28 对话转述

## 实测记录 #2（组外朋友 B）

- 测试者：组外朋友 B（用户 2026-12-28 确认来自两位朋友之一；姓名、与小组关系未提供）
- 日期 / 时区：2026-12-28（用户转述；具体时间未提供）
- 设备 / 操作系统 / 浏览器：未提供
- 网络：未提供
- 公开网址打开结果：未提供
- 操作路径（逐步）：未提供；反馈涉及第四幕“庭院弈棋”及人物落子动作
- 实际感受（原话，用户转述）：“模拟的对局水平低，人物落子有bug（已修复bug，并导入了一盘历史棋局）。”
- 困惑、错误或历史偏移：认为模拟对局水平低、人物落子有 bug；具体落子异常表现、复现步骤与截图未提供
- 是否完成五幕 / 停在哪一步：未提供
- 截图 / 聊天原文存放位置：无附件；来源为用户 2026-12-28 对话转述
- 证据口径备注：用户原话称“历史棋局”；当前 `sources/processed/imported_game.json` 未附带对局来源、年代、对局者等元数据，项目证据表仍将该 43 手对局列为「设（设计/模拟对局）」，不升级为「据」；若后续提供可核验棋谱出处再行修订。

## 反馈 → 修复 → 回归测试台账

| # | 反馈来源 / 日期 | 现象与复现步骤 | 根因 | 实质修复 | 永久回归测试（文件::用例） | 状态 |
|---|---|---|---|---|---|---|
| 1 | 组外朋友 A / 2026-12-28（用户转述） | “礼院纪事”和“自由对话”两个模块功能重复；详细点击步骤未提供 | 页面同时提供两套对话/自主言行入口，信息架构重叠 | 删除“礼院纪事”栏目、`renderWorldTab/runWorldStep/worldAuto` 前端入口及 `tab-world`、相关样式；只保留三栏（这一幕 / 自由对话 / 行旅账本） | `scripts/check-static.mjs`（禁止旧栏目/旧 token/`/api/agent_step` 复活）；`tests/e2e/journey.spec.mjs`（断言 tab 数为 3 且不含“礼院纪事”）；`tests/e2e/prod.smoke.spec.mjs`（线上三栏断言） | **已修复，回归通过** |
| 2 | 组外朋友 B / 2026-12-28（用户转述） | 模拟对局水平低；人物落子有 bug；具体落子异常/步骤未提供 | 旧版自由选点/离线 AI 对弈棋力有限，落子与提子同步存在缺陷 | 第四幕改为固定 19 路 43 手棋局逐手回放（不再使用自由对弈 AI/自由选点）；修正 19 路边界提子并按第 36 手提第 7 手一子驱动 3D 落子/提子/回退重摆；导入 43 手固定数据 | `tests/unit/go.spec.js`（43 手合法、第 36 手 `captured_idx=[78]`、终局黑 23/白 23/46 子）；`tests/unit/journey.spec.js`（`go_move` 被拒、`go_prev/go_restart` 重建、落子手势与 2.55 s 提子时长）；`tests/e2e/journey.spec.mjs`（自动走完 43 手、终局 3D 46 子与提子堆 1 子） | **已修复，回归通过**（棋局仍按「设」呈现） |

> 状态说明：第 4 项「真实用户反馈 → 两处实质修复 → 永久回归测试」已记录并回归通过；由于测试者设备、操作步骤、截图与聊天原文未提供，记录中保留了这些缺口，未补造细节。最新 `Final Project` 已包含这两处修复，本地项目已同步并通过全部自动测试。

### 开发期自查发现并已修复的问题（不计入组外反馈）

| 自查问题 | 根因 | 修复 | 回归测试 |
|---|---|---|---|
| 静态适配层把 `reply` 模式错发到 `/api/dialogue/reply`，真实对话会假性 503 | `handleDialogue` 直接用了内部 mode 拼路径 | 改为 `mode === 'reply' ? 'say' : 'auto'` | `tests/unit/static-api.spec.js` |
| 旧版线上无 Key 文案仍提示本地 `.env` 与重启服务器 | 源项目面向本地 Python 服务器 | 改为 Cloudflare Pages BYOK 说明：玩家自带 Key，仅本标签页保存，经同源 Function 转发，费用由玩家账户承担 | `web/app.js`/`web/index.html` + `scripts/check-static.mjs` + 本地/线上 E2E |
| 目录中残留旧版前端与 BYOK/栏目精简不一致、嵌套重复 `code/code/`、未引用 GLB/节点 JSON、旧缓存与旧截图 | 以前复制与迭代的遗留 | 同步最新 Final Project；删除 `code/code/`、`__pycache__`、无用 GLB/`*_nodes.json`、旧 README 副本、旧缓存/旧截图；构建只打包 4 个运行时 GLB | `scripts/check-static.mjs`（旧 token/文件清理检查）+ 5 个构建资产检查 |
| 公开站原先使用维护者云端 Key，访客对话会消耗维护者额度 | 旧架构读取 `env.DEEPSEEK_API_KEY` | 改为 BYOK：Worker 只读请求头 `X-DeepSeek-Key`；无 Key 返回 401 `missing_player_api_key`；部署后删除 Pages 加密变量 `DEEPSEEK_API_KEY` | `tests/unit/worker.spec.js`、`tests/unit/static-api.spec.js`、E2E BYOK 用例、线上 `configured:false, mode:"byok"` 检查 |

## 部署侧确认（与组外用户实测分开记录）

- 公开 URL：https://five-scenes-journey.pages.dev/
- Cloudflare Pages 实际项目名：`dhg508`（`wrangler pages project list`；其生产域名显示为 `five-scenes-journey.pages.dev`；生产分支 `main`）
- 部署命令：`npx wrangler pages deploy dist --project-name=dhg508 --branch=main --commit-dirty=true`
- 部署时间（UTC+8）：2026-12-28（BYOK 版）
- **密钥清理**：`npx wrangler pages secret delete DEEPSEEK_API_KEY --project-name=dhg508` → `Success! Deleted secret DEEPSEEK_API_KEY`。`DEEPSEEK_MODEL`、`DEEPSEEK_BASE_URL` 仍为非密钥配置，值未写入仓库/前端。
- **线上接口检查（BYOK）**：`GET https://five-scenes-journey.pages.dev/api/dialogue/status` → 200，`{"configured":false,"mode":"byok","player_key_required":true,"model":"deepseek-chat",...}`，无任何 Key。
- **线上冒烟（自动化）**：`$env:PROD_URL='https://five-scenes-journey.pages.dev'; npm run test:e2e:prod` → PASS · 2 tests（线上冒烟 + Pixel 7 移动视口）· 三栏页面（无“礼院纪事”）、首屏、3D GLB、装车、未输入玩家 Key 提示、0 非预期错误、0 4xx/5xx。
- **线上真实 BYOK 验证（玩家 Key，非服务端 Key）**：在线上页面“自由对话”输入测试用 DeepSeek Key → 保存后仅显示 `sk-••••91dd`；提问“夫子，鲁君所赐一乘车、两马、一竖子，可够适周之用？”→ 收到真实 `deepseek-flash` 回复（1906 ms / 2617 tokens / $0.000148，0 页面错误）；`full key in page HTML: false`；点击“清除”后 `sessionStorage` 为 `null`，页面恢复“未输入玩家 DeepSeek API Key”提示。截图 `research/outputs/screenshots/week10/prod_04_byok_real_llm.png`。
- **本地 E2E**：`npm run test:e2e` → 2 tests PASS（五幕完整流程 + 移动视口）；BYOK 用例验证未输入 Key 不发请求/不伪造、保存 Key 只写 `sessionStorage`、界面脱敏且不出现完整 Key、清除后恢复无 Key。
- 移动视口自动化确认（Playwright Pixel 7，412×915，非物理手机）：首屏、顶栏无横向溢出、第一幕 GLB 加载与装车入账均正常；截图 `prod_mobile_01_welcome.png`、`prod_mobile_02_gate.png`。
- **组外反馈记录**：已按用户 2026-12-28 转述记录两位组外朋友 A/B 的反馈与修复回归映射（见上）；测试者姓名、设备、操作细节、截图未提供，未编造。最新代码已包含两处修复并通过上述测试。
- **Week 11 封版更新（2026-12-28）**：页面新增 `#page-about` 页脚说明（历史背景 / 据·推断·设 / AI 工具）；`npm run check:static`、`npm test`（48）、本地 E2E（2）与线上 `npm run test:e2e:prod`（2，15.9 s）均 PASS；已重新部署。论文材料、`paper/dhg508-paper.zip`（上一版 10 行表 / 约 1,840 词）与 Overleaf 编译的 `paper/design-paper.pdf`（8 页）已就位；用户选择保持上一版，不做压缩。
- **仍待人工完成**：由用户在另一台物理手机/电脑上人工打开确认；自动化移动视口与自测均不冒充物理设备实测。
