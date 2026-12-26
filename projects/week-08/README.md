# 孔子适周问礼 · 3D 自主 Agent 历史模拟（Week 8）

**DHG508 Week 8** · 研究对象：约公元前 518 年（鲁昭公二十四年 / 春秋晚期）**孔子适周问礼**与周守藏室之史**老聃**会面的历史场景。

## 核心两三句话陈述

> **本模拟让使用者以鲁国随行弟子南宫敬叔的视角，步入 Blockbench 构建的春秋晚期东周洛邑院落，在可自由观察与漫游的 3D 空间中见证并参与孔子向周守藏室之史老聃问礼、观明堂四门墉画、读后稷庙三缄金人背铭及注水试宥坐欹器的全过程，并随时检视每一处建筑、器物、人物与世界规则的史料证据等级。**
>
> **使用者由此获得的历史认识是：“孔子适周问礼”并非单一现场实录，而是由《礼记·曾子问》的具体丧祭变礼问答、《史记》的去骄气多欲赠言与《孔子家语》《庄子》的观周寓言层累而成的文化记忆——把 evidenced（有据）、inferred（推论）与 invented（虚构）拆开展示，既呈现了周礼衰微之际早期儒道“守礼明制”与“深藏守雌”的思想张力，也让历史复原的证据边界清晰可见。**

---

## 为什么不做成电影，而做成可交互模拟

- **电影只能给出一种定稿，模拟能暴露“我们知道到什么程度”。** 一部电影为了叙事流畅，必须选定一种年代、一条情节线、一套服化道和台词；观众坐在封闭的线性视听里，很难分辨哪些细节出自《礼记》，哪些来自《史记》，哪些只是美术想象。本项目的核心不是讲一个感人的固定故事，而是把 **证据等级** 放在交互界面里：点击孔子、金人、欹器、中庭，立刻弹出 `evidenced / inferred / invented` 徽章、原文引句与判断理由，并可直接打开 `sources/raw/` 原文核对。
- **电影不能让受众亲自检验“人物为什么会这样反应”。** 本模拟中真正行动的是两位自主 Agent：它们只接收“同处一室所能看见的人与器物、最近听见的话”这一小块局部感知，由真实 DeepSeek 模型决定 `move_to / inspect / pour_water / bow / speak / remain_silent` 等 JSON 动作，再由世界引擎裁定是否可行（不能穿墙瞬移、不能隔室对话、不能说出秦汉以后词汇、不能指挥别人、不能强迫对方回话）。使用者可以静止旁观“自由演算”，也可以亲自作为南宫敬叔走入场景提问、行礼、试欹器——每次自由演算都可能产生不同的对话与路径，同时把每一次提示词、输入、输出、tokens 与美元成本完整记录在账本里。这种 **可重复、可核查、可干预、带不确定性** 的体验，正是电影媒介无法提供的。
- **电影是一次性消费，模拟是可修订的研究工具。** 当发现新的史料或调整某条规则时，我们改 `sources/processed/ask_rites_data.json` 与 `world.py` 就能重建数据库与行为；电影的成片、服化道和固定镜头要整体返工。电影当然更擅长具有视听冲击力的情感叙事，但对于“让学生理解一段记载是如何被层累建构的、并亲手检验历史人物的选择”，可交互 3D 模拟是更诚实的媒介。

## 困难及例子

**真实困难：让“会自主决策的历史人物”在 3D 空间里既贴地、面向正确、又不瞬移。** 这不是调用一次模型就能解决的，而是失败、测量、改规则多轮后才收敛：

1. **跨地点移动的“悬空/滑步”**：最初 NPC 用 `position.lerp(targetPos, dt*1.85)` 直接从院门（地面 y=0）插值到守藏室站位（夯土台面 y=0.75），结果人物走到中庭草地中段时高度已提前升到约 0.4–0.6 m，脚不着地还穿墙而过；第一人称跨地点则用 0.8 秒线性飞镜头，像瞬移。**修复**：建立贴地路径点 `NAV`（门道 → 中庭 → 台阶 `y: 0 → 0.38 → 0.75` → 殿内、庙阶坡道 `0 → 0.5`、画廊坡道 `0 → 0.4`），NPC 与第一人称都以恒速沿折线逐段步行（2.0 / 2.75 m/s）。实测孔子从院门到守藏室的采样中，z>-4.3 前 y 始终为 0，台阶段平滑升至 0.75，最终 `y=0.75` 完全贴地；第一人称从院门到中庭再到守藏室也逐帧连续、无瞬移（见截图 `web_09_fp_walking_path.png`）。
2. **朝向与面对对象不符合交往逻辑**：修复贴地前后又暴露出“孔子倒着走”“到守藏室后侧身/背对老聃”的问题——原因是朝向只绑定了上一段移动方向或地点静态朝向。**修复**：世界动作为每次 `speak / bow / inspect / pour_water` 记录 `focus`，前端 `getNpcDesiredYaw()` 按“显式 focus → 孔老同室互面 → 面向第一人称来访者 → 地点默认朝向”的优先级转身。实测孔子站位 `(-0.75,-6.8)`、老聃 `(0,-8.75)` 时，两者 `rotation.y` 分别收敛到 **2.774 rad** 与 **-0.367 rad**，与理论相对方向 `atan2(0.75,-1.95)`、`atan2(-0.75,1.95)` 完全一致（见 `web_11_facing_each_other.png`），不再是侧身交谈。
3. **模型行为与史观边界的摩擦（第二个具体困难）**：真实模型并不知道“自己此刻只能知道什么”，容易在院门就隔空回答守藏室里的老聃、或说出《道德经》《论语》书名；而另一方面，用户又希望自由对话能符合二人的著作思想。我们因此同时做两层限制：`world.py` 拒绝跨室发言/不可达移动/时代错置词（如测试中“先生所著《道德经》五千言”被直接拒绝），`agents.py` 把《论语》《道德经》《礼记·礼运》等作为**不可提书名的思想参照**注入 4 条最相关记忆，并用真实 DeepSeek 调用反复检验——例如老聃能在无人入室时选择 `remain_silent`（“案上墨简未干，主宾两席虚设。来者未至，且理旧典；言多则败，静以待之”），孔子会先嘱竖子守车马再移步入守藏室，而不是原地空谈。这些都是靠“失败样例→修改规则/提示词→真实调用复测”的迭代才得到的结果，全部记录于 `research/journal/research_journal.md` 与 `research/notes/generation_log.md`。

---

## 快速看结果

| 要求 | 交付物 |
|---|---|
| **1) Ground it in sources + 三态标注** | `sources/raw/`（**19 条来源**：维基文库 16 篇传世原文——《史记》2 篇、《礼记》2 篇（曾子问/礼运）、《孔子家语》《荀子》《庄子》、**《论语》8 篇**、**《道德经（道藏本）》**——另加 3 张 Wikimedia Commons 参考图与 `manifest.json`；`web/ask_rites.db` 含 **28 段史料原文**）、`sources/processed/source_extracts.md`、全要素矩阵 [`research/notes/evidence_matrix.md`](research/notes/evidence_matrix.md)（**21 项要素：evidenced=11、inferred=6、invented=4**） |
| **2) Its people（双自主 Agent + 世界裁判）** | `skills/confucius/SKILL.md`、`skills/laozi/SKILL.md`；`code/world.py`（5 节点邻接、局部视听感知隔离、JSON 动作裁决、欹器三态物理、时代错置拦截、自主沉默权）；`code/agents.py`（**DeepSeek 真实 API**、SQLite 时代安全记忆检索、`artifacts/logs/api_calls.jsonl` 全量留痕与实时成本账本） |
| **3) Build it（Blockbench + Three.js + Blender）** | **Blockbench 原生 `.bbmodel` × 9**（[`research/outputs/3d/blockbench/`](research/outputs/3d/blockbench/)）；**GLB 场景** [`luoyi_scene.glb`](research/outputs/3d/luoyi_scene.glb)（131 KB，37 节点：含 4 个关节化人物层级）；**Blender 5.4 工程与 Cycles 渲染 × 4**（[`research/outputs/3d/blender/`](research/outputs/3d/blender/)）；**Three.js 3D 模拟网页** [`web/index.html`](web/index.html) + `code/server.py` |
| **截图与页面验证** | 网页交互截图 [`research/outputs/screenshots/`](research/outputs/screenshots/)（12 张：院门第一人称初见孔子、WASD 走出院门入中庭、守藏室老聃、庙阶金人与欹器、注水后中而正、证据透视、孔子背影行走、第一人称沿路径步行、自由演算自动对话、孔老隔案相对而立、自由演算 5 步逻辑推演、Agent 感知与成本账本；Playwright 控制台 0 报错） |
| **日志、成本与密钥安全** | [`research/notes/generation_log.md`](research/notes/generation_log.md)、`.env.example`（Key 仅服务器端读 `.env`/环境变量，`.gitignore` 屏蔽 `.env` 与 `artifacts/**`） |
| **未决问题 / 设计与日志** | [`questions.md`](questions.md)、[`research/design/design_doc.md`](research/design/design_doc.md)、[`research/journal/research_journal.md`](research/journal/research_journal.md)、[`research/references/references.md`](research/references/references.md) |

---

## 真实渲染与界面预览

- **Blender 5.4 Cycles 渲染（Blockbench 导出 GLB、`Closest` 像素纹理保真）**：
  - `research/outputs/3d/blender/blender_01_compound_overview.png`（东周洛邑礼院全景：北守藏室、东后稷庙阶、西明堂廊、南院门车马）
  - `research/outputs/3d/blender/blender_02_gate_carriage_arrival.png`（院门车马处：孔子、御车竖子与鲁君所赐一乘车两马；第一人称玩家南宫敬叔不出现在画面）
  - `research/outputs/3d/blender/blender_03_archive_hall_laozi.png`（周守藏室：老聃立于竹简木架与漆几案间）
  - `research/outputs/3d/blender/blender_04_temple_golden_man_yiqi.png`（太祖后稷庙右阶：三缄其口金人与斜倾的宥坐欹器）
- **网页实测截图**（`research/outputs/screenshots/`）：
  - `web_01_fp_initial_gate.png`（第一人称·南宫敬叔视角初见孔子：交领右衽靛青深衣、宽袖缘边、大带垂绅与章甫冠簪；画面中不出现玩家自身模型）
  - `web_02_fp_courtyard_arrived.png`（按 W 走出院门自动进入中庭，正望周守藏室与灯下老聃）
  - `web_03_fp_archive_laozi.png`（步入守藏室内与老聃面对面，素色交领右衽、竹简架与漆案）
  - `web_04_fp_temple_golden_man.png`、`web_05_fp_yiqi_poured.png`（庙阶前观三缄金人与欹器；注水至适中后欹器由斜欹转为端平 0°）
  - `web_06_evidence_inspector.png`、`web_08_agents_telemetry.png`（证据透视与真实 API 调用/成本账本）
  - `web_07_fp_confucius_walking.png`（孔子背影面朝中庭方向沿地面路径迈步走去）
  - `web_09_fp_walking_path.png`（南宫敬叔第一人称沿地面路径从院门走向中庭途中，不再瞬移/飞越）
  - `web_10_free_mode.png`（**自由演算模式**运行中：无需点击按钮或输入台词，孔子与老聃自动轮流观物、默思、行走与对话）
  - `web_11_facing_each_other.png`（守藏室漆案两侧：孔子与老聃**正面相对而立**，不再侧身或背对人说话）
  - `web_12_free_dialogue_logic.png`（自由演算 5 步真实推演：孔子先嘱竖子守车马→渐步至中庭并欲入守藏室，老聃先细观漆案、见堂中无人则默然静候）
- **第一人称操作、贴地行走与自由演算**：
  - 玩家即南宫敬叔本人，模型与名牌在画面中隐藏；
  - `W / A / S / D` 或方向键在院内自由走动（`Shift` 疾行），按住鼠标左键拖动环顾四周，走到出口自动切入相邻地点（也可点右侧「步行至…」按钮）；
  - **贴地路径与不瞬移**：所有角色（NPC 与第一人称跨地点过渡）均沿固定贴地路径点（门道 → 中庭 → 台阶坡道 → 殿内/庙阶/画廊站位）以恒定速度步行，脚底高度逐段贴合地面与台阶坡度；不再使用跨房间斜线插值或线性镜头飞行，所以不会悬空、滑行或瞬移；
  - 孔子、老聃、竖子均为关节化 Blockbench 人物（躯干/下裳/头/左右臂独立节点），行走时自动转向行进方向（`yaw = atan2(dx, dz)`）并摆臂、裙摆微摆；作揖、凝视器物、注水、默思各有姿态动画；
  - **自由演算（自动对话与行动）**：点击右侧醒目的「▶ 开启自由演算」后无需再做任何操作，孔子与老聃每约 4 秒轮流自主行动（发言、走近观物、作揖、踱步、保持沉默等，均由真实模型决策），可随时点「⏸ 暂停自由演算」停止；费用逐笔计入账本；
  - **言行逻辑与面向**：每次 `speak` / `bow` / `inspect` / `pour_water` 都会记录动作对象 `focus`，人物在非行走状态下自动面向发言/行礼对象或所观器物；孔子与老聃同处一室时自动面对面（实测朝向误差 ≤0.001 rad），只有一人与第一人称来访者同室时面向来访者；行动与言语需前后一致（说了入内就迈步前往，隔室不可对话，见前辈未揖礼先作揖）；
  - **史实与思想底座**：在原有“适周问礼”史料外，新增《论语》8 篇、《道德经（道藏本）》、《礼记·礼运》等，来源共 **19 条**（16 篇传世原文 + 3 张参考图），DB 含 **28 段史料**（其中 27 段可被 Agent 检索），使自由延伸的对话与行动也符合孔丘（宗周礼、仁恕、好学、入太庙每事问、和而不同、讷言敏行、大同小康）与老聃（道法自然、上善若水、见素抱朴、致虚守静、知者不言、三宝慈俭不敢为天下先）的著作思想与历史记载；台词仍禁止出现后世书名或秦汉以后词汇；
  - 顶部提供「回到初始视角 / 朝孔子看去 / 朝老聃看去 / 证据着色」按钮（同处一室时转头注视并亮起脚下光环，不在同室则提示其所在处，不隔墙偷窥）。
- **时代服饰复原（inferred）**：深衣采用**交领右衽**（衣襟在正面呈“y”形，左襟压右襟斜向右腋下）、**宽袖（广袖）与对比色袖缘**、**大带与垂绅**、**外扩下摆与缘边**、**章甫冠与横簪**，参考《礼记》深衣礼制记载与东汉“孔子见老子”画像石时代风格。

---

## 运行方法

在项目根目录 `projects/week-08` 下执行：

```powershell
# 1) （可选）重建史料数据库：抓取原文+参考图 -> 校验 -> 生成 web/ask_rites.db
python -X utf8 code/fetch_sources.py
python -X utf8 code/build_db.py

# 2) （可选）重新生成 Blockbench .bbmodel 与 GLB
python -X utf8 code/build_blockbench.py

# 3) （可选）用桌面 Blender 5.4 重新装配 .blend 并 Cycles 渲染 4 张图
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_scene.py

# 4) 配置 DeepSeek API Key（复制 .env.example 为 .env，绝不要提交到 Git）
# DEEPSEEK_API_KEY=sk-...
Copy-Item .env.example .env

# 5) 启动模拟服务器（默认 127.0.0.1:8008）
python -X utf8 code/server.py
```

浏览器打开 **<http://127.0.0.1:8008>**。

- **无 API Key 时**：3D 探索、点击建筑/器物/人物查证据透视、证据着色模式、世界裁判动作（移动/观察/注水试欹器/行礼/发言/时代越界拦截）全部可用；Agent 步进会明确提示缺 Key，**不会用假响应冒充真实模型调用**。
- **有 API Key 时**：点击「静观一步：让孔/老自主推演」或「仅驱动孔子/老聃一步」，后端只发送该角色所在节点的局部感知与检索到的相关前 518 年可感知史料给真实 DeepSeek 模型，解析 JSON 动作交由 `world.py` 裁决，并把完整 prompt/感知/输出/tokens/美元成本写入 `artifacts/logs/api_calls.jsonl` 与页面账本面板。

也可以用桌面 **Blockbench 5.x** 直接双击打开 `research/outputs/3d/blockbench/luoyi_ask_rites_scene.bbmodel` 或任一独立资产 `.bbmodel`（含内嵌像素贴图、层级组及人物 `ritual_bow` 揖礼关键帧动画）进行编辑。

---

## 四大模块如何拼装（对应要求 ②）

1. **Agent + Skill（Weeks 3–5）**：`skills/confucius/SKILL.md`、`skills/laozi/SKILL.md` 定义身份、内在目标、前 518 年认知边界与 JSON 动作契约；`servant` 为固定留守院门的脚本 NPC，玩家扮演历史见证者**南宫敬叔**。
2. **循环与工具调用（Week 4）**：每一轮严格按 `局部感知 → 真实 API 提议 JSON → 世界裁判接受/拒绝并回报 → 写入短期记忆与事件流` 闭环执行；角色可选 `remain_silent`，不会被强制作答。
3. **知识库与史料证据（Weeks 3–4）**：`web/ask_rites.db` 保存 **19 条来源、28 段原文**（其中 27 段对前 518 年 Agent 可感知，1 段《庄子·天运》后世层累标记为不可感知已屏蔽）与 21 个三态证据要素；检索时按地点、对话与器物情境加权取最相关的 4 条注入角色记忆。
4. **真实模型 API（Week 5）**：`code/agents.py` 仅使用 DeepSeek 官方 Chat Completions API，Key 仅存于服务器端 `.env`/环境变量 `DEEPSEEK_API_KEY`。

---

## 成本与环境说明

- **Blockbench 建模、GLB 导出、Three.js 渲染、Blender 5.4 Cycles 渲染、Playwright 验证**：全部本地完成，**$0.00**。
- **真实大模型 API 调用**：用户在本地 `.env` 配置 DeepSeek Key 后，截至最近核对已累计记录 **248 次真实调用**（DeepSeek，实际响应模型 `deepseek-flash`），累计 864,170 tokens、$0.156744，逐笔完整日志见 `artifacts/logs/api_calls.jsonl`（约 3.2 MB，已由 `.gitignore` 忽略；单次约 $0.0003–$0.0006，每次只发送局部感知与最相关的 4 条时代可感知史料摘要）。实测孔子在院门叮嘱竖子守车马、与南宫敬叔对话、细观鲁君所赐车马与移步中庭、入守藏室谒老聃；老聃在守藏室引《礼记·曾子问》旧典论宗庙迁主与助葬日食变礼，在自由演算中亦会自主选择“默然不语、敛容静思”。每次调用的计费口径（DeepSeek `deepseek-chat` 输入 $0.27/M、缓存命中 $0.07/M、输出 $1.10/M；`deepseek-flash` 输入 $0.15/M、缓存命中 $0.04/M、输出 $0.60/M）与实测细节见 [`research/notes/generation_log.md`](research/notes/generation_log.md)。

---

## 目录结构

```text
week-08/
├── README.md                         本文件（陈述、索引、运行与复现）
├── questions.md                      未决史学与工程问题
├── .env.example                      DeepSeek API 配置模板
├── .gitignore                        忽略 .env、artifacts/**，特例跟踪 web/ask_rites.db
├── skills/
│   ├── confucius/SKILL.md            孔子 Agent 设定与前518年认知边界
│   └── laozi/SKILL.md                老聃 Agent 设定与自主沉默策略
├── sources/
│   ├── raw/                          manifest.json、texts/(16篇原文)、images/(3张参考图)
│   └── processed/
│       ├── ask_rites_data.json       结构化史料、要素与三态证据定义
│       └── source_extracts.md        核心原文对照摘编
├── code/
│   ├── fetch_sources.py              抓取/校验维基文库与 Commons 来源
│   ├── build_db.py                   构建并校验 web/ask_rites.db
│   ├── world.py                      世界状态机、空间邻接、感知过滤、欹器物理、越界拦截
│   ├── agents.py                     Skill 加载、SQLite 检索、DeepSeek API 与计费日志
│   ├── server.py                     标准库 HTTP 服务 + API 路由
│   ├── build_blockbench.py           生成 9 个原生 .bbmodel + 像素图集 + 导出 GLB
│   ├── blender_scene.py              Blender 5.4 无头装配、保存 .blend 与 Cycles 渲染
│   └── verify_sim.py                 数据库/世界规则/3D资产的自动端到端验证
├── web/
│   ├── index.html                    Three.js 3D 模拟、证据透视、Agent 成本账本
│   ├── ask_rites.db                  SQLite 三态证据与史料库
│   └── vendor/                       本地 vendored three.module.js 与 GLTFLoader/BufferGeometryUtils
├── research/
│   ├── design/design_doc.md          完整设计文档
│   ├── journal/research_journal.md   2026-12-26 构建与调试日志
│   ├── notes/evidence_matrix.md      21 项要素 + 28 段史料三态证据总表
│   ├── notes/generation_log.md       提示词模板、API 计费口径、Blockbench/Blender 生成参数
│   ├── outputs/3d/
│   │   ├── luoyi_scene.glb           Blockbench 导出的东周洛邑院落 GLB
│   │   ├── scene_nodes.json          16 交互节点与证据ID映射
│   │   ├── blockbench/*.bbmodel      9 个原生 Blockbench 模型（含完整总场景）
│   │   └── blender/                  .blend 工程 + 4 张 Cycles 渲染 PNG
│   ├── outputs/screenshots/          12 张第一人称网页实测截图
│   └── references/references.md      文献与图像引用目录
└── artifacts/                        可重新生成的日志/图集/渲染工程/截图（git 忽略）
```
