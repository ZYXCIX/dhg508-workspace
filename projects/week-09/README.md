# Week 9 · 孔子适周问礼：五幕行旅（10 分钟设计展示）

**DHG508 Week 9 · 使用 DAIHUM Reslides + 可嵌入互动网页**

以 `projects/week-08` 的“孔子适周问礼”3D 自主 Agent 历史模拟为只读基础，扩展为五幕：

**鲁城门（装车与辞行）→ 宋郑之野（观风与问道）→ 周守藏室（以简问礼）→ 庭院弈棋（礼弈）→ 洛邑河边（临水赠言）**

> 玩家始终是鲁国大夫**南宫敬叔**：赞助车马、在田野记录见闻、向老聃请问四则礼案、与老聃下一局“礼弈”、最后在河边只带走一句赠言。每一幕都标出 **据（evidenced）／推（inferred）／设（invented）**，并写入“行旅账本”。

---

## 30 秒开始

```powershell
# 1) 直接打开可玩原型（无需服务器、无需网络）
start projects\week-09\slides\public\demo\five-scenes.html

# 2) 启动 Reslides 投影片（观众：http://localhost:3100/ ；讲者模式：http://localhost:3100/#/presenter/ ）
cd projects\week-09\slides
npm run dev
```

- 也可直接打开已构建的静态站点（本地静态服务器）：`cd projects\week-09\slides && npm run preview` → <http://127.0.0.1:3101/>。
- 构建：`npm run build`；自动走查/逐页截图：`npm run shots`；原型全流程验证与截图：`npm run demo`。
- Reslides 默认使用 `学期1/reslides-main`；若在别处，设置环境变量 `RESLIDES_DIR`。详见 [`slides/README.md`](slides/README.md)。

---

## 交付物索引

| 要求 | 交付物 |
|---|---|
| **10 分钟 Reslides 投影片** | [`slides/slides.md`](slides/slides.md)（12 页正文 + 2 页备份；9.5 分钟；每页含中文讲稿备注与 `minutes`）；构建站点 `slides/dist/`（本地生成，已 gitignore）；逐页校验截图 [`research/outputs/slides/`](research/outputs/slides/) |
| **嵌入的自制网页** | [`slides/public/demo/five-scenes.html`](slides/public/demo/five-scenes.html)：离线单文件五幕互动原型（原生 HTML/CSS/SVG/JS，无依赖）；投影片第 3 页以 `<iframe>` 嵌入 |
| **逐部分：设计是什么 / 历史文化意义 / 学者 / 贡献** | 投影片第 4–8 页每幕一张（左：原型截图＋证据标签＋怎么玩；右：设计/历史/学者/贡献四问）；讲稿要点见 [`research/notes/outline.md`](research/notes/outline.md) |
| **结合三项学术文献** | ① 时尚（2025）《先秦两汉“孔子问礼于老子”文献用例》（OA 全文已读）② Adam Chapman（2016）*Digital Games as History*（经 Rollinger 2019 书评核对）③ Ian Bogost（2007）*Persuasive Games*（第 1 章；pp. 28, 43 经 OA 引文核对）。详见 [`research/references/references.md`](research/references/references.md) 与 [`research/notes/reading_notes.md`](research/notes/reading_notes.md) |
| **技术架构：为什么、能做什么、限制** | 投影片第 11–12 页；Week 8 真实指标（Blockbench 9 个 `.bbmodel` → 131 KB GLB → Three.js；Python 标准库 HTTP + SQLite 19 来源/28 史料/21 要素；DeepSeek API + `world.py` 规则检查；7 次真实调用 $0.002734；Blender 5.4 Cycles 4 图）；限制与“已实现/原型/设计规格”的诚实区分见 [`research/design/design_doc.md`](research/design/design_doc.md) |
| **设计文档、研究日志、检索与阅读记录** | [`research/design/design_doc.md`](research/design/design_doc.md)、[`research/journal/research_journal.md`](research/journal/research_journal.md)、[`research/notes/search_log.md`](research/notes/search_log.md)、[`research/notes/reading_notes.md`](research/notes/reading_notes.md) |
| **史料、结构化数据与证据标注** | `sources/raw/texts/`（21 种原始文本、22 个文件含《左传·昭公十七年》节录：Week 8 的 16 篇只读复制 + 新增 5 种）、[`sources/raw/manifest.json`](sources/raw/manifest.json)、[`sources/processed/source_extracts.md`](sources/processed/source_extracts.md)、[`sources/processed/five_scenes_data.json`](sources/processed/five_scenes_data.json) |
| **Week 8 未改动** | 本项目对 `projects/week-08/` 只做只读引用（原始文本复制、截图复制、README/证据矩阵阅读）；未写入或修改其中任何文件 |

> **重要**：`projects/week-08/` 未被改动。Week 8 的 3D 洛邑院落（5 节点）、双自主 Agent、证据库、Blender 渲染与 API 日志是“已实现”；Week 9 的五幕离线原型是“可运行原型”；把新增三幕全部接入 3D/Agent 管线是“设计规格/后续工作”。投影片中明确区分三者。

---

## 五幕与证据（速览）

| 幕 | 场景 | 玩法（有趣在哪里） | 历史 / 文化论点 | 核心学者 | 设计贡献 | 证据状态 |
|---|---|---|---|---|---|---|
| 01 | 鲁城门 | 清点行囊：三件有据之物必选、三件可选；点击每件看来源；集齐后揖别启程 | 鲁君赐“一乘车，两马，一竖子俱”；车马是问学的物质条件，出发即礼 | 时尚 2025：汉代把问礼凝练为“孔子师老聃”，编入帝王师序列（pp. 198–201） | 把“师事”还原为有赞助人/车马/随从的旅程，追问谁供养了“帝王师” | 据 车马竖子；推 城门/驻车场；设 行囊清单 |
| 02 | 宋郑之野 | 地图一日三停：宋之社树、郑之乡校、野渡残简；见闻入账却“可完全核实者 0 条” | “殷礼……宋不足征也；文献不足故也”（《论语》3.9）；“天子失官，学在四夷”（《左传》昭17）；“礼失而求诸野”是东汉回响，标为“设” | Chapman 2016：developer/player-historian 共同 historying；概念模拟 vs 现实主义模拟（pp. 15, 22, 51, 82–83） | 无文献的旅程采用概念模拟（地图＋账本），“行者之眼/史家之眼”同屏，让玩家审计开发者选择 | 据 引文；推 三处见闻；设 路线/地形/三停/后世回响卡 |
| 03 | 周守藏室 | 四枚竹简＝四则礼案（日食止柩/迁主必跸/史佚下殇/伯禽金革）；答必有原文出处；可“请老聃默然” | 《史记》“周守藏室之史”；《礼记·曾子问》四引“吾闻诸老聃”：问礼是旧典如何用于例外 | 时尚 2025：孔子所师甚众，唯“师老子”影响最深，因问礼与道接近思想核心（p. 201） | 把“师事”拆成可问/可查/可拒答的礼案；老聃的权威首先是档案馆的制度权威 | 据 守藏室/四问；推 竹简架/漆案；设 Agent 规则/默然权 |
| 04 | 庭院弈棋 | 17×17 礼弈（棋盘取汉魏通行 17 道制式，春秋无实物、盘制属推；规则为十分钟演示作简化）：你执黑对老聃，落子/提子/禁自杀/简单劫，可随时收官；老聃“不争”是评分函数 | 春秋只证“弈”存在（《左传》襄25、论语 17.22）；**春秋道数/材质无实物可考**；汉魏通行 17 道（望都东汉石盘 17×17、69 cm 见方；邯郸淳《艺经》“纵横十七道，合二百八十九道”），隋唐后 19 道；棋盘见木/石/陶/瓷，棋子见卵石/陶/松绿石等。“其争也君子”（3.7）、“游于艺”（7.6） vs “不争/上善若水”（《道德经》） | Bogost 2007：程序修辞——规则与过程在论证，玩家探索规则的可能性空间（ch.1；pp. 28, 43） | 同一棋盘承载“争/不争”两种规则态度；同时标出弈=据、17 道盘制与材质=推、简化规则=设、棋风=推，使程序修辞反身化 | 据 弈；推 17 道盘制与材质、棋风；设 简化规则/交互 |
| 05 | 洛邑河边 | 三句赠言三选一；水面涟漪；孔子“犹龙”叹；展开五幕账本 | 《孔子世家》“送人以言”；《老子韩非列传》“去骄气与多欲/良贾深藏若虚/犹龙”；“逝者如斯夫”为后世回响，不入场 | Chapman 2016：heritage/re-enactment 是接近历史的实践，但临场感始终是重构（pp. 173–230） | 用“只带走一句”拒绝定论；情感体验与证据边界并置——历史谦逊 | 据 赠言/犹龙；推 河边送别；设 三选一/涟漪 |

**账本**：Week 8 已建 21 项要素（据 11 · 推 6 · 设 4）、28 段史料（19 条来源；27 段前 518 年可检索，1 段《庄子·天运》屏蔽）。Week 9 原型最少完成度 15 条（据 5 · 推 6 · 设 4）；四则礼案全问则据增至 8（共 18 条）。原型由 Playwright（msedge）自动走查：五幕全通、0 控制台错误。

---

## 三项核心学术文献（展示中结合）

1. **时尚（2025）**《先秦两汉“孔子问礼于老子”文献用例》，《人文与社会科学学刊》1(3): 198–202。DOI: [10.70693/rwsk.v1i3.786](https://doi.org/10.70693/rwsk.v1i3.786)（开放获取全文已读）
2. **Adam Chapman（2016）** *Digital Games as History: How Videogames Represent the Past and Offer Access to Historical Practice*. Routledge. DOI: [10.4324/9781315732060](https://doi.org/10.4324/9781315732060)（原书付费墙；论点/页码经 Rollinger 2019 开放书评核对，并参 Chapman 2013 摘要）
3. **Ian Bogost（2007）** *Persuasive Games: The Expressive Power of Videogames*. MIT Press. DOI: [10.7551/mitpress/5334.001.0001](https://doi.org/10.7551/mitpress/5334.001.0001)（ch. 1；pp. 28, 43 经作者官网与 OA 引文核对）

> 未纳入展示的线索（Galambos 2016 西夏文写本、陈东 2016 汉画像石、2026 未评议预印本）与全文可及性说明见 [`research/references/references.md`](research/references/references.md) 第三节。

---

## 目录结构

```text
projects/week-09/
├── README.md                         本文件
├── slides/
│   ├── slides.md                     14 页投影片（12 正文 + 2 备份；含讲稿备注）
│   ├── styles/index.css              自定义版式
│   ├── public/demo/five-scenes.html  离线五幕互动原型（可独立打开）
│   ├── public/images/                五幕原型截图 + Week 8 实机截图
│   ├── scripts/                      reslides.mjs / serve.mjs / shoot.mjs
│   ├── package.json · vite.config.ts · README.md
│   └── dist/                         构建产物（已 gitignore；本地可重新生成）
├── code/
│   ├── capture_demo.mjs              原型自动走查 + 截图（Playwright / msedge）
│   └── README.md
├── sources/
│   ├── raw/texts/                    21 种原始文本、22 个文件（16 篇复制自 Week 8 + 5 种新增 + 1 篇节录）
│   ├── raw/manifest.json             来源清单与链接
│   └── processed/
│       ├── five_scenes_data.json     五幕结构化数据、证据条与三项文献摘要
│       └── source_extracts.md        核心史料对照摘编（含引文归属更正）
├── research/
│   ├── design/design_doc.md          完整设计文档（五幕、技术栈、风险）
│   ├── journal/research_journal.md   研究日志（检索、阅读、纠错、验证）
│   ├── notes/
│   │   ├── outline.md                10 分钟大纲 / 讲稿要点 / 现场提示
│   │   ├── reading_notes.md          三项文献阅读笔记（论点/理解/设计落点）
│   │   └── search_log.md             OpenAlex 等实际检索记录
│   ├── references/references.md      书目、可及性、页码定位
│   └── outputs/
│       ├── slides/slide-01…15.png    投影片逐页校验截图
│       └── screenshots/              五幕原型截图（demo-01…05）
└── artifacts/                        （本地临时/可重建产物，gitignore）
```

---

## 展示前检查清单

- [x] `npm run build` 成功；`npm run shots` 14 页均无滚动溢出、控制台 0 报错；Presenter Mode 可打开
- [x] 原型 `npm run demo` 全流程通过：账本 15 条（据 5 · 推 6 · 设 4），0 报错
- [x] `projects/week-08/` 无任何改动（`git status` 核对）
- [ ] 用 Presenter Mode 按 10:00 倒计时完整排练 1–2 次；第 3 页演示点击顺序见 `research/notes/outline.md` 末尾
