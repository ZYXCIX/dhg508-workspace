# 孔子适周问礼 · 五幕行旅（Week 10–11 公开部署版 · BYOK）

**公开网址**：https://five-scenes-journey.pages.dev/

约公元前 518 年，你是鲁国大夫**南宫敬叔**：随孔丘西入洛邑问礼于周守藏室之史老聃。五幕 3D 历史模拟，从鲁城门装车走到洛邑河边赠言；每一处见闻都按 **据 / 推断 / 设** 记入行旅账本。

## 项目状态

- **范围冻结（Scope Frozen · 2026-12-28，Week 11 封版）**：不再新增幕次、玩法或模块。
- **对话模式（BYOK）**：公开站不保存维护者 API Key；玩家在“自由对话”页输入自己的 DeepSeek API Key 后开启真实对话与自动对话，费用由玩家自己的 DeepSeek 账户承担。未输入 Key 时五幕、3D、对弈、账本与史料库仍可完整游玩；前端不发起请求、不伪造答话。
- **页面栏目**：这一幕 / 自由对话 / 行旅账本（三栏；“礼院纪事”已移除）。
- **页脚说明（`#page-about`）**：约前 518 年孔子适周问礼与南宫敬叔视角；“据（传世文献出处）／推断（合理推论）／设（可玩性设计）”区分；所用 AI 工具（OpenCode 中的 DeepSeek 模型 + 玩家自带 Key 的 DeepSeek Chat Completions）。
- **两位组外朋友反馈**（2026-12-28，用户转述，测试者细节未提供）：
  - A：“礼院纪事”和“自由对话”两个模块有重复 → 删除“礼院纪事”，只保留三栏；
  - B：模拟对局水平低、人物落子有 bug → 改为固定 19 路 43 手棋局逐手回放，修正提子与落子/回退重摆；棋局仍按「设」呈现。
  - 详细记录与回归测试映射见 `docs/user-feedback.md`。

## 五幕内容

| 幕 | 场景 | 核心交互 | 证据边界 |
|---|---|---|---|
| 01 | 鲁城门 · 装车 | 清点一乘车 / 两马 / 一竖子（必选）；礼简 / 束脩 / 蓑衣可选 | 车马竖子为据；城门驻车场为推；行囊清单为设 |
| 02 | 宋郑之野 · 观风 | 社树、乡校、野渡三处停靠；“可完全核实者 0 条” | 见闻为推；野渡残简仅作“后世回响”卡 |
| 03 | 周守藏室 · 问礼 | 四则礼案竹简取《礼记·曾子问》原文；可请老聃默然 | 礼案为据；竹简木架为推；默然为设 |
| 04 | 庭院弈棋 · 对弈 | 老聃白、孔丘黑；19 路、4 座子、白先、43 手；上一手 / 下一手 / 自动落子 / 从头重来 | “弈”存在为据；盘制棋风为推；这局 43 手与落子提子交互为设 |
| 05 | 洛邑河边 · 赠言 | 三句赠言只选一句；水面涟漪；账本结算 | 赠言与“犹龙”为据；河边为推；三选一与涟漪为设 |

- 账本最少 15 条（据 5 · 推 6 · 设 4）；四则礼案全问 18 条（据 8 · 推 6 · 设 4）。
- 对弈终局：黑 23、白 23、共 46 子；第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子；黑提白 1、白提黑 0。
- 史料库：25 条来源、36 段史料（33 段前 518 年可检索，3 段永久屏蔽：PAS-11/35/36）、39 项要素（据 19 · 推 12 · 设 8）。

## 最终目录结构

```text
week-10-11/
├── README.md
├── docs/
│   ├── plan.md
│   ├── schematic.png
│   └── user-feedback.md
├── data/                         # 运行时 JSON + 笔记/日志 + evidence.csv
├── src/                          # 源码与构建/部署工具（在此目录运行 npm 命令）
│   ├── core/                     # journey/go/world/prompts/worker(BYOK)
│   ├── web/                      # app.js/index.html/styles.css/static-api.js/vendor/4 GLB
│   ├── functions/                # Cloudflare Pages Functions: api/dialogue/{say,auto,status}.js
│   ├── scripts/                  # build.mjs / serve.mjs / check-static.mjs
│   ├── package.json / package-lock.json
│   ├── playwright.config.js / vitest.config.js
│   ├── wrangler.toml / .gitignore / .env.example
│   └── node_modules/、dist/      # 本地安装/构建产物（gitignore，可删除）
├── tests/
│   ├── unit/                     # Vitest 单元/集成（48 用例）
│   └── e2e/                      # Playwright 本地/线上闭环
└── paper/
    ├── evidence.csv              # 10 条五栏证据：5 据 · 2 推断 · 3 设
    ├── make_evidence_table.py
    ├── evidence-table.tex        # 脚本自动生成（不手敲）
    ├── references.bib            # biblatex-chicago：3 项学术文献 + 一手史料
    ├── main.tex                  # 英文论文，署名 Zhang Yang，约 1,840 词
    ├── schematic.png
    └── design-paper.pdf          # Overleaf XeLaTeX 编译的 8 页 PDF
```

`data/` 内容：`evidence.json`、`journey_data.json`、`imported_game.json`、`passages.json`、`skills.json`、`evidence.csv`，以及 `notes/`（证据矩阵、研究日志、生成日志、参考文献）。

## 运行与测试（在 `src/` 目录）

要求：Node 20+（测试/构建）；本机无需 Python 或 LaTeX 即可运行网站和自动化测试。

```powershell
cd C:\Users\37391\Desktop\课程\学期1\dhg508-workspace\projects\week-10-11\src
npm install
npm run check:static    # <1s 静态门槛（目录结构/数据三态/年代屏蔽/页脚/BYOK/无 TODO/无硬编码 Key）
npm test                # Vitest：48 用例（规则、证据边界、Worker mock、BYOK 适配层）
npm run build           # 生成 src/dist/
npm run dev             # 本地静态预览 http://127.0.0.1:4173/（无对话 Function）
npm run test:e2e        # Playwright 本地闭环（自动起预览服务，截图输出到 tests/.output/screenshots/week10/）
```

线上冒烟（不输入真实 Key，不产生 DeepSeek 费用）：

```powershell
$env:PROD_URL = 'https://five-scenes-journey.pages.dev'
npm run test:e2e:prod
```

## Cloudflare Pages 部署

- 实际 Pages 项目名：`dhg508`；生产域名：`https://five-scenes-journey.pages.dev/`。
- 公开站**没有** `DEEPSEEK_API_KEY` 加密变量；仅保留非密钥配置 `DEEPSEEK_MODEL`、`DEEPSEEK_BASE_URL`。

```powershell
cd C:\Users\37391\Desktop\课程\学期1\dhg508-workspace\projects\week-10-11\src
npx wrangler login
npm run build
npm run deploy
# 确认没有维护者 Key：
npx wrangler pages secret delete DEEPSEEK_API_KEY --project-name=dhg508
```

BYOK 架构：浏览器 `sessionStorage` → 请求头 `X-DeepSeek-Key` → 同源 `/api/dialogue/say|auto` Pages Function → DeepSeek；Worker 仅在单次请求内存中使用玩家 Key，不写日志/数据库、不回显；登录状态接口固定返回 `mode: byok`、`configured: false`。

## 论文（`paper/`）

- 英文论文，署名 **Zhang Yang**，标题 *Confucius Visits Zhou to Ask About Rites: A Five-Act 3D Historical Simulation*，六节正文约 1,840 英文词，8 页 PDF（上一版；用户确认保持不压缩）。
- `paper/evidence-table.tex` 由 `python paper/make_evidence_table.py` 从 `paper/evidence.csv` 自动生成。
- 引用：biblatex-chicago（notes + biber）；学术文献 时尚 2025、Chapman 2016、Bogost 2007、Rollinger 2018，及《史记》《礼记》《论语》《左传》《汉书》等一手史料。
- 重新编译：新建 Overleaf 项目并上传 `paper/` 内的源文件（`main.tex`、`references.bib`、`evidence-table.tex`、`schematic.png` 等）→ Compiler 选 **XeLaTeX** → Recompile → 下载 PDF 覆盖 `paper/design-paper.pdf`。

## 历史边界

`据 evidenced` 仅指“有传世文本出处”，不等于同时代实录或考古实证；`推断` 是合理推论；`设` 是可玩性设计。19 路对弈与具体 43 手（`data/imported_game.json` 无棋谱来源元数据）是为呈现孔老“弈之道”而设计的模拟情境，不声称史料记载了这盘棋。3D 低模视觉、程序化跽坐/落子不是考古复原或物理抓握。3 段被屏蔽的后世文本（PAS-11《庄子·天运》、PAS-35《汉书·艺文志》、PAS-36《论语·子罕》川上章）不进入前 518 年角色检索或 prompt。
