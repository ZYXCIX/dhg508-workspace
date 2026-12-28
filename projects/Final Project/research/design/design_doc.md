# 设计文档：孔子适周问礼 · 五幕行旅 3D 历史模拟

> 本文件取代从 Week 8 复制来的旧设计文档（旧文仍在 `../week-08/research/design/design_doc.md`，相对本项目根目录，只读保存）。
> 项目根：`C:\Users\37391\Desktop\课程\学期1\dhg508-workspace\projects\Final Project`。当前口径：第四幕为**老聃（白）与孔丘（黑）的庭院对弈**。

## 1. 一句话

把 Week 8 已实现的“洛邑礼院 3D 自主 Agent 模拟”按 Week 9 的五幕计划扩展为**五幕皆可走、可点、可问、可观弈的 3D 历史模拟**：鲁城门装车与辞行 → 宋郑之野观风与问道 → 周守藏室以简问礼 → 庭院弈棋·孔老对弈（玩家在东席观弈）→ 洛邑河边临水赠言；玩家始终是南宫敬叔，所有见闻按 `据 / 推 / 设` 写入行旅账本，五幕在场人物均可与玩家真实 DeepSeek 自由对话（需玩家在“自由对话”页输入自己的 DeepSeek API Key，仅保存在本标签页 `sessionStorage`，随请求头 `X-DeepSeek-Key` 发送）。

## 2. 依据与范围

**依据**

- `../week-08`（相对本项目根目录，只读）：已实现 3D 洛邑礼院、Blockbench→GLB→Three.js、Blender 渲染、`world.py` 世界裁判、`agents.py` DeepSeek 管线、SQLite 证据库、`build_blockbench.py` 图集与资产导出器。
- `../week-09`（相对本项目根目录，只读）：五幕设计计划 `research/design/design_doc.md`、`slides/public/demo/five-scenes.html`、`sources/processed/five_scenes_data.json`（18 条账本证据：据 8 · 推 6 · 设 4）。
- 用户要求汇总：新项目放在桌面 `项目` 文件夹；五幕都要有真实自由对话；继续使用 Blender、Blockbench；第四幕不做自由选点，而是老聃与孔丘隔枰对弈的一局十九道（玩家在东席观弈）；**界面、提示词与页面数据不出现旧记录口径的词汇或说明，也不添加对局之外的来源说明**；落子必须由手真正落到交叉点，提子由落子者亲手把被提之子从盘上拿起；第四幕 claim 段留空。

**范围内**

- 新 3D 场景与资产：鲁城门、宋郑之野、洛邑礼院扩展（四枚礼案竹简 + 真实比例小棋枰）、洛邑河边；7 个新 `.bbmodel` + 4 个新 GLB + 10 张 Blender Cycles 渲染 + 5 个 `.blend`。
- 五幕规则：装车清单、三停观风与后世回响卡、四则礼案 + 默然、**老聃孔丘对弈一局（19 路、四座子、白先、43 手；上一手 / 下一手 / 自动落子 / 从头重来）**、三选一赠言 + 3D 涟漪、行旅账本（15/18 条）。
- 五幕自由对话（`/api/dialogue/say`、`/api/dialogue/auto`）：第 1、2 幕孔丘；第 3、4、5 幕老聃/孔丘。真实 DeepSeek，局部感知，时代安全检索，答话越界过滤；**玩家必须在“自由对话”页输入自己的 DeepSeek API Key**（仅保存于本标签页 `sessionStorage`，随请求头 `X-DeepSeek-Key` 发送，不使用服务器端 `.env` Key 作为回退；无玩家 Key 时如实提示）。原“礼院纪事”栏目、`/api/agent_step` 路由与旧 `agents.call_agent_api` 均已删除；`world.py` 仍用于第 3–4 幕对话上下文与离线校验，项目内不再有读取/使用服务器端 Key 的模型调用代码。
- 史料合并：25 来源（原 19 + 6 个新文本/节录）/ 36 史料（33 可检索、3 屏蔽）/ 39 要素（19 据 · 12 推 · 8 设）。
- 验证与文档：离线校验、Playwright 自动走查、真实调用测试、README 与本研究文档。

**范围外**

- 不改动 `week-08`、`week-09` 任何文件；本项目现位于 `projects/Final Project`（已取代旧 `Final project`）；不把本地 `.env` 提交或打包，且自由对话/自动对话只使用玩家在页面输入的 Key；不重建 Week 9 的 Reslides 投影片。
- 不宣称考古复原，不做学习效果实证；不把模拟中的这局对弈说成史料记载的真实棋局。

## 3. 核心设计决策

### 3.1 为什么用“一幕一场景 + 一张权威状态机”

- 五幕对应五个空间上相隔甚远的真实地点（鲁、宋、郑、洛邑院落、洛水），每幕一个 GLB，共用 Three.js 渲染器与同一套第一人称控制/点选/铭牌/证据卡/侧栏。
- 规则全部在 Python 端（`journey.py` + `go_engine.py` + `world.py`）：前端只发动作、渲染结果，账本口径、棋规、时代拦截与对话上下文都可离线单测，`verify_sim.py` 可直接驱动两条完整路径（15 条 / 18 条）。
- 进入一幕即自动登记该幕“场景性”账目（入庭记弈之存在、盘制、对弈三目；入河边记 `river-bank`），玩家动作登记“对象性”账目（问礼案、选赠言等），使“走完五幕、只问一则礼案”的玩家稳定得到 15 条，四案全问得到 18 条。

### 3.2 五幕的“看历史的方法”

| 幕 | 方法 | 3D 与对话中的落实 | 对应学者 |
|---|---|---|---|
| 01 鲁城门 | 清单核查（装车） | 六件行装三必选三可选；车马竖子为据，行囊为设；出发即礼 | 时尚 2025：把“师事”还原为赞助与同行 |
| 02 宋郑之野 | 田野观察（观风） | 三处停靠各有未定见闻；“可完全核实者 0 条”；东汉回响卡标明年代，不入前 518 年角色之口 | Chapman 2016：概念模拟 + developer/player-historian 共同 historying |
| 03 周守藏室 | 档案提问（问礼） | 四枚 3D 竹简 + 老聃；原文直引并有出处；可请老聃默然 | 时尚 2025：把“师事”拆为可问可查的礼案；档案权威 |
| 04 庭院弈棋 | 对弈观变（老聃执白、孔丘执黑） | 小棋枰十九道；四座子 + 43 手由 `go_engine` 棋理逐手校验；手真正落到交叉点，第 36 手黑提白一子并由落子者亲手拿起；每 10 手配孔老弈语；逐条标 据/推/设；对话以对局者身份扣住当前盘面 | Bogost 2007：程序修辞及其反身标注 |
| 05 洛邑河边 | 取舍与回望（赠言） | 三句赠言只取一句；3D 涟漪 + 犹龙之叹；账本揭晓而不给定论 | Chapman 2016：affordances 与历史谦逊 |

### 3.3 自由对话的“在场”原则

- 每幕只开放“在场”的人：act1/2 仅孔丘；act3/4 老聃 + 孔丘；act5 老聃 + 孔丘。`/api/dialogue/say` 对不在场者返回 400。
- 感知上下文（`journey._dialogue_context`）只含：当前幕/地点/环境描述、在场者列表、当前机制状态（已装行囊、已停靠处、已问礼案、对弈进度/黑白子数/提子、已选赠言）、最近 4 条对话与 3 条世界事件。不发送整库、不发送答案以外的隐藏状态。
- 检索沿用 Week 8 的 `retrieve_relevant_memories`，按 `era_accessible_to_agents = 1` 过滤，并为 6 个新地点加关键词加权。
- 人格沿用 `skills/confucius/SKILL.md` 与 `skills/laozi/SKILL.md`，在 system prompt 中叠加“五幕对话规则”（当前场景、80 字内、不得提后世书名/朝代/现代元语言/后世凝练语）。
- 模型答话经 `_sanitize_scene_reply` 过滤，命中时代越界词即整条拒收并如实记录，不把过滤后的假话塞回给玩家。
- 自主一言（`mode=auto`）允许模型选择 `speak / bow / remain_silent`（非对弈幕还可 `walk`）；第 5 幕孔丘曾自主选择 `remain_silent`，体现 Week 8 的“自主沉默权”同样适用于自由对话。

### 3.4 对弈的程序修辞（Bogost）设计

- **有据层（据）**：弈存在（《左传》襄25 前548；《论语》17.22）；“其争也君子”“游于艺”“不争”“上善若水”等孔老思想为对话底色。
- **推论层（推）**：汉魏 17 道与隋唐以后 19 道盘制、材质与棋风；本幕以十九道棋枰呈现孔老对弈，盘制、材质与棋风属推，春秋无实物可考。
- **设计层（设）**：老聃（白）与孔丘（黑）在庭院对弈一局——四枚座子、白先、43 手；角色按固定 43 手进程由玩家逐手推进或自动落子；棋理（气、提子、禁自杀、简单劫）逐手校验；2D 盘 UI、3D 小棋枰、两段手臂 IK 落子与亲手提子、提子堆均为设计。证据卡与账本明确写“设”，不声称史书记载了这盘棋，也不把这盘棋说成其他来源。
- **程序修辞**：玩家不是自由选点，也不是阅读一份现成记录，而是**推动一场正在进行的对弈**：`go_next`（下一手）、`go_prev`（上一手）、`go_restart`（从头重来）或自动落子；每手的变化由服务端棋理校验并驱动 3D 人物亲手落子/提子、2D 盘与孔老对话。界面显示“对弈 n / 43 手”、盘面黑白子数、提子数、“对弈中 / 对弈已毕”、最后一手金环与孔老弈语。
- 原“礼弈”自由对弈 AI（同一 17 道盘运行孔子“其争也君子”与老聃“不争”评分）作为历史版本保留在 `research/notes/go_ai_benchmark.md` 与 `go_engine.py` 的离线评估器中，不接入第四幕；`set_go_level` 与自由 `go_move` 被拒。

### 3.5 场景与叙事细节

- **鲁城门**：夯土城墙、门洞、重檐城楼、两面旗、6 棵柏树、石阍与里程碑；车马在门南西侧，行囊三件在门前草席上；晨光。
- **宋郑之野**：阴云；土路南北贯通，两条支路分别引向社树与乡校；社树、三层远山、野渡溪桥与泥中残简；孔丘在路侧同行。
- **周守藏室**：沿用 Week 8 守藏室，把 `char_confucius` 移入室内站在案侧，`char_laozi` 居中案后；相机限制在廊前—案前小范围，可“俯看几案竹简”；四枚竹简立在漆案前沿，各自可点。
- **庭院弈棋**：真实比例小棋枰（网格 0.432 m、格距 0.024 m、19 路九星）置于礼院东侧石径，配地面两罐棋子与三张蒲席（北席老聃、南席孔丘正对，东席为第一人称南宫敬叔的观弈席）；暮色暖灯。相机限制在东席小范围并可俯看。
- **洛邑河边**：南岸草地与芦苇水际，洛水北去，对岸城墙、双阙楼与树影；泊岸渡船带篷；石案上三枚赠言竹简；老聃、孔丘、竖子在岸上；月色冷蓝 + 石案暖灯。选择赠言时老聃与孔丘走到水边，Three.js 生成 4 圈扩散的 RingGeometry 涟漪。

### 3.6 舞台调度：走动、跽坐、落子与手势

- **权威舞台状态**：`journey.stage[act]` 保存各幕各角色 `{pos:[x, base_y, z], yaw, pose}`；`STAGE_INIT` 为初值，`GO_SEATS` 为入席位置。`snapshot().stage` 随状态一起下发；页面刷新时 `applyStageSnapshot` 瞬时复原（不重播动画），正常流程中动作结果附带 `stage` 命令由前端逐人队列播放。
- **命令类型**（`journey._stage_walk / _stage_face / _stage_gesture / _stage_stand_up`）：`walk {path, yaw, pose_after, speed}`、`sit`、`stand`、`face`、`gesture {bow|speak|nod|place|inspect|still}`。服务端在发出命令时即更新舞台最终状态。
- **各幕编排**：
  - 城门：装入一乘车 → 竖子走到 `(-3.0, 9.8)` 面向车马探看；装入两马 → 走到 `(-2.5, 6.9)`；装入一竖子 → 竖子回 `(-1.3, 10.6)` 向玩家作揖，孔丘走到 `(0.9, 9.3)` 颔首候发。
  - 野地：每次“记下见闻”，孔丘走到该站观景点（社树 `(-5.4, 11.4)`、乡校 `(5.3, 4.9)`、野渡 `(0.6, -7.2)`）并保持探看姿态。
  - 守藏室：首次请问 → 孔丘走到案侧 `(1.9, -8.2)` 面向老聃并作揖；请老聃默然 → 老聃转身走到简架前 `(0, -9.85)`、yaw=π、背身作默然手势；被请回案后或自由对话时先走回案后。
  - 庭院对弈：`scene_shown(4)` 幂等触发——老聃走到北席 `(4.6, 0.06, 0.06)` 朝南（yaw 0）；孔丘走到南席 `(4.6, 0.06, 1.34)` 朝北（yaw π）；庭院幕两位人物整体缩放 `GO_RIG_SCALE=0.74`，到达后 `pose_after=sitting` 融合成跽坐（根节点降 `GO_SIT_DROP=0.293075 m`、下裳 `scale.y` 0.42、双臂由 IK 收在膝上、躯干微前倾），二人始终隔枰面对面；庭院幕隐藏老聃的竹简卷（`char_laozi_scroll`）。每下一手（`go_next`）：白方着法由老聃 `gesture=place`（`idx/color=white/dur=1.45`；有提子时 `dur=1.45+1.10×提子数` 且带 `captured`）、孔丘 `speak`（有弈语时，`dur=0.95, delay=0.80`）或 `nod`（`dur=0.55, delay=0.80`）；黑方着法则孔丘 `place`、老聃反应；两人保持坐姿不转身。终局后仍坐席相对。若页面在对弈中刷新，`scene_shown` 判定已在席则不再发走动命令。
  - 河边：选赠言 → 老聃走到 `(-1.0, 6.0)`、孔丘走到 `(1.1, 6.1)` 面朝来客发言；结束行旅 → 二人转向彼此作揖。
- **前端骨架动画**（`setupCharacterRigs / updateRigs`）：GLB 人物节点 `char_<id>` 下有 `_legs/_torso/_head/_arm_L/_arm_R/_forearm_L/_forearm_R`（六续起手臂为肩、肘两段）。`updateRigs` 处理队列、行走（速度 1.6–1.8 m/s，摆臂 sin×0.55）、跽坐融合、作揖/发言/颔首/探看/默然/落子手势、`face` 转身；对弈落子/提子时右臂 2 骨 IK + 躯干姿态求解，左臂 IK 固定在膝上；静止坐姿由同一 IK 的膝上解反推 `REST_SIT` 四元数/欧拉（详见 §3.12）。人物铭牌跟随 rig 位置；`updateLabels` 在任一人物处于 `place` 手势时隐藏“十九道棋枰（对弈）”浮标，避免挡住手与落点。
- **限制**：无物理碰撞；跽坐是缩放/下沉近似而非真实屈膝；手臂虽拆为两段刚体，但无腕、无指关节、无袖摆物理（见 §6）。

### 3.7 自动对话（参照 Week 8 “自由演算”）

- 前端 `autoMode` 定时器调用 `/api/dialogue/auto`（按 `state.dialogue.agents` 轮流：act1/2 孔丘，act3/4/5 老聃↔孔丘），默认 4.2 秒一步。
- `call_scene_dialogue(mode="auto", allowed_actions, walk_targets)`：非对弈幕默认 `speak|bow|remain_silent` 并加入 `walk`（各幕 `AUTO_WALK_TARGETS` 3–6 个安全落点，带 `hint` 与 `yaw`，避开车马、漆案与棋枰）；**入席对弈时只允许 `speak / bow / remain_silent`**，模型仍返回 JSON，`walk_to` 由后端校验。返回的 `action` 被 `journey.say` 翻译成舞台命令；响应同时写对话记录、日志（`scene/mode=auto`）与成本遥测。
- 前端状态栏每 0.5 秒刷新倒计时，`autoMode.stepCount` 计步；点击按钮、重置、出错或未输入玩家 Key 时停止；无玩家 Key 时只给明确提示（并在前端预检拦截，不发送对话请求）。
- 每次 `/api/dialogue/say|auto` 都必须在请求头携带玩家自己的 `X-DeepSeek-Key`；服务端缺失时返回 401 `missing_player_api_key`，`call_scene_dialogue` 不以服务器 `.env`/环境变量 Key 回退。Key 不写入日志、数据库或 `.env`。
- 真实测试中，城门幕自动对话多次选择 `walk` 到 `gate_by_carriage` 并说“车马既备，吾当亲视舆轮，而后启程”，人物随即走到车马旁；第 5 幕孔丘曾自主选择 `remain_silent`。

### 3.8 对弈中谈“弈之道”

- 目的：让程序修辞不止于对弈操作与固定弈语，而是变成玩家能追问、且会被当前盘面触发的对话。对弈幕（act 4）的 `_dialogue_context` 注入：**对弈进度 `cursor / 43`**、盘面黑/白子数（含四座子）、黑提白/白提黑、最近 6 手坐标（`{n, color, x, y, captured}` 与提子数）、最近 3 条弈语（去掉书名后缀）、是否已终局、入席与执子状态；并明确“十九道对弈：老聃执白、孔丘执黑，正在庭院棋枰上对弈一局（19 路、四座子、白先、共 43 手）……请以这盘棋对局者的身份，扣住当前盘面谈‘弈之道’”。**不写对局之外的来源说明，不写后世书名。**
- `call_scene_dialogue` 在 `act_id == "go"` 时追加“对弈论道”规则：孔丘以“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”“不有博弈者乎？为之，犹贤乎已”为底色；老聃以“上善若水，水善利万物而不争”“夫唯不争，故无尤”“柔弱胜刚强”“知其雄，守其雌”“多言数穷，不如守中”为底色；二老以对局者身份引眼前盘面互相应答、温和驳难；**不要把对方写成后世道家/儒家教主，也不谈后世棋经、棋品、九品、国手（称“弈”，不说“围棋”）**。
- 界面：对弈页“弈中论道”区有 4 个话题按钮（问老聃“此局不争在何处”“弈与水何以相通”；问孔丘“其争也君子”“对弈可当游于艺否”），点击跳到自由对话并预填问题；「自动论道：孔老隔枰边弈边谈」开启 `autoMode`（只做手势、不离席）；「自动落子」为独立按钮（`replayAuto`，1.6 s/手调 `go_next`，终局/切幕/重置即停）。
- 时代词汇：回复经 `_sanitize_scene_reply` 拦截围棋、棋经、十诀、烂柯、九品、当湖、施襄夏、范西屏、黄龙士、吴清源、本因坊、棋谱等后世围棋话语；提示词要求称“弈”。
- 最新真实输出（走到第 20/43 手，黑白各 12 子、未提一子）：问老聃“这盘棋，先生观来‘弈’中何者为要？” → “敬叔问弈之要。观此枰上黑白各十二，未提一子，势犹未分。吾以为弈不在争先，在处下留余；水不争而善胜，子不轻提而势自厚。”；自动论道两轮：老聃“君言‘其争也君子’，善。然此枰上二十手，黑白各十二，未提一子。吾落子唯求不迫，如水流于隙；争者未必得，处下者势自厚。” → 孔丘“先生言水不争而善胜，丘受教。然枰上黑白各十二，势犹未分；丘以为弈如射，揖让而升，争而不失其节，斯为君子之争。”检索命中 PAS-29/31/32/21，`era_guard.rejected` 均 false。

### 3.9 面对面礼仪

- **座位**：`GO_SEATS` = 老聃 `[4.6, 0.06, 0.06]` yaw 0（北席朝南）、孔丘 `[4.6, 0.06, 1.34]` yaw π（南席朝北）；同一 x、分居棋枰两侧 0.64 m、yaw 相差 π，隔枰正对；庭院幕两位人物整体缩放 `GO_RIG_SCALE=0.74`、坐姿下降 `GO_SIT_DROP=0.293075 m`，使坐姿身形与低棋桌匹配。入场起点 `STAGE_INIT["go"]`：老聃 `(3.05, 0, 0.06)` yaw π/2、孔丘 `(6.2, 0, 2.75)` yaw −2.2，分别走到北席、南席后跽坐。
- **相机**：第一人称在东席观弈位，`bounds {minX:6.15, maxX:7.05, minZ:0.15, maxZ:1.25}`，默认 `(6.95, 0.7)`、yaw π/2、pitch −0.40，`groundY(x>7.1)=0.5`；预设视角「对坐手谈 / 俯看十九道 / 老聃（北席）/ 孔丘（南席）」。
- **对话/作揖的朝向规则**（`journey._dialogue_stage` + `_face_cmd` + `VISITOR_ANCHORS`）：
  - 对弈幕：入席后（落子手势、手动/自动发言、作揖、默然）一律不转身、不离席，只做手势，二人始终隔枰面向对方。
  - 两人在场的其他幕（守藏室、河边）自动对话：说话者转向对方，听者也转向说话者；玩家手动发问：被问者转向第一人称来客锚点，同伴转向说话者；作揖/发言/默然手势排在 `face` 队列之后。
  - 只有一位在场者（鲁城门、宋郑之野）：发言/作揖前转向来客锚点。
  - 脚本化动作：`_ask_slip` 老聃先转向来客再答、孔丘面向老聃作揖/颔首；`_choose_saying` 二人走到水边；`_finish_journey` 先转向对方再作揖；对弈幕不设起身式收官作揖，`go_finish` 仅在终局后幂等返回。
  - 有意例外：`_ask_silence`（请老聃默然）老聃故意背身走到简架前；之后被请教或对话时先走回案后、转向来客再作答。
- **校验**：`verify_sim.py` 第 6 组 `verify_facing()` 离线断言上述所有朝向（含同 x、yaw 差 π、互为 `yaw_to`、对弈/发言中不改朝向、43 手后仍坐席相对、自动/手动对话的面对面、作揖前已面向对象）。
- **叙事**：老聃坐北席执白、孔丘坐南席执黑，二人隔枰正对；南宫敬叔在东席观弈问难；白方落子由老聃亲手落到盘上、黑方落子由孔丘亲手落到盘上，另一人待松手（延迟 0.80 s）颔首或出评语。

### 3.10 围棋 AI 升级：“不争·精进”（历史版本，不接入当前第四幕）

> 本节记录第四幕改为固定 43 手对弈之前的 AI 升级。`go_engine.py` 中的评估器与 `bench_go.py` 仍作为离线引擎与基准保留，但第四幕的 `go_move` 已拒绝自由选点，`set_go_level` 被拒；详见 §3.11 与 `research/notes/go_ai_benchmark.md`。

- **评估器**（`go_engine._evaluate_move`）：提子 `+11×子数+3`；救气 `+16+7×被救子数`；自紧气 `−26−2.2×大小`；己方气 `min(气,5)×(1.05+0.13×大小)`；气=2 大块 `−0.7−0.45×(size−2)`；安全打吃 `+2.4×min(大小,8)+2`；连接/切断/竹节形 +2.2~+4.1；填己眼 −15；线值（一线 −3.2、二线 −1.0、三线 +1.5、四线 +2.0、五线 +0.7）与开局星位 +1.5 / 小目 +1.0 / 天元 +0.6；拆边（2 格 +0.55/子、3 格 +0.38/子）；不争克制（紧邻对方 −0.85/子，己方有接应或气≥4 减半；贴健康己块重复 −1.0；孤军深入 −2.6）；造劫无所得 −1.5。
- **一手战术预判**（`_worst_reply_penalty`）：静态前 10 + 至多 6 个战术候选，逐个模拟对手下一手：能提我方 → 扣 `10.5×子数+2.5`（造劫 ×0.5）；能把我方 ≥2 子棋块打成 1 气 → 扣 `1.15×大小`。
- **两档**：`strong`（默认“不争·精进”）与 `basic`（旧“初学”，对照）；对弈幕动作 `set_go_level` 已被拒。
- **基准**（`bench_go.py`，17×17、面积分、无贴目、确定性）：精进对初学 6 胜 0 负（A1–A4 精进执白：69:207、10:184、45:218、10:184；B1–B2 精进执黑：184:7、156:39），平均差距约 159 目。
- **局限**：纯启发式 + 一手预判，非 MCTS/神经网络；对会基本布局的人类仍偏弱；权重为手调设计值，不构成绝对棋力认证。

### 3.11 第四幕对弈：规则、数据与前端

- **对局设定**：老聃（白）与孔丘（黑）在庭院隔枰对弈一局十九道——四枚座子（黑 (15,3)/(3,15)、白 (3,3)/(15,15)，零基 x 列左→右、y 行上→下）、白先、43 手（奇白偶黑）。`journey._fresh_go()` 建 19×19 空盘（361 点）、`cursor=0`、`total=43`、`finished=False`；`go_next` 逐手落子，每手先 `go_engine.try_move(board, idx, color, n=19)` 校验合法性（气、提子、禁自杀、简单劫）并计 `captured` 与 `captured_points`。**第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子**；43 手全部合法；终局 **黑 23 子、白 23 子（含座子），共 46 子，黑提白 1、白提黑 0**。`go_prev` 用前 `cursor-1` 手重建并回退一手；`go_restart` 回到四座子开局；`go_move` 拒绝自由选点（提示用「下一手」或「自动落子」）；`go_finish` 仅在终局后幂等；未终局时 `leave_court` 被拒。`state.go` 暴露 `n_board`、`board`、`moves`（已下着手数）、`cursor`、`total`、`finished`、`last_move`（含 `captured_idx`）、`record`（只含计数/标识，不含其他信息）、`commentary`、`captures_*`；`game_constants.go_n=19`。
- **数据文件**：`sources/processed/imported_game.json` 只含 `record_id / board_size / first_color / setup / moves / coordinate_note / provenance_note` 七个字段；不含对局者、年代、书名、评注、胜负等字段；`verify_sim.py` 显式断言字段集合与说明文字，`_dialogue_context` 也不读取或提及这些字段。
- **3D**：`build_five_scenes.py` 的 `make_go_board_group` 为真实比例小棋枰（19 路、网格 0.432 m、格距 0.024 m、九星 3/9/15、组名 `go_board_19x19`，尺寸详见 §3.12）；已重跑 4 GLB + 16 `.bbmodel`；`blender_five_scenes.py` 同步改座位 (0.0 / 1.4)、隐藏卷轴与新机位后重渲 10 图 + 5 `.blend`。每手白方由老聃、黑方由孔丘 `place`（手落到点，提子时亲手拿起），另一人 `nod/speak`；二人全程坐席、面向对方。
- **前端**：`renderGoPanel` 生成 19×19 静态格（九星、最后一手金环、无按钮无 hover）、进度条、四个按钮（`go_prev` / `go_next` / `data-replay-auto` / `go_restart`）与说明（置于棋盘下方）；标题“庭院弈棋 · 对弈”，按钮「上一手 / 下一手 / 自动落子 / 从头重来」，进度“对弈 n / 43 手”，状态“对弈中 / 对弈已毕”；`replayAuto` 以 1.6 s 间隔调 `/api/journey/action {type:"go_next"}`，终局/切幕/重置/出错即停；与 `autoMode` 自动论道互不干扰。`ACT_TEXT.go`（`claim=""`）、`showEnding`、账本页脚与开篇说明同步为对弈口径；结局显示黑 23 白 23 共 46 子、黑提白 1、白提黑 0。
- **账本**：仍 18 条（最少 15 条）；`go-style` 标签“汉魏 17 道与隋唐以后 19 道盘制、材质与棋风”（推），`go-board` 标签“老聃孔丘对弈一局（19 路 · 43 手）与落子交互”（设），`go-game`（弈之存在）为据；对弈不新增账本条目。

### 3.12 手真正落到交叉点、亲手提子与防穿模

- **真实比例小棋枰（`build_five_scenes.py`，前端 `GO3D` 必须一致）**：
  - 棋心 `(4.6, 0.7)`；19 路网格 `0.432 m` 见方（`x∈[4.384, 5.416]`、`z∈[0.484, 0.916]`，格距 `0.024 m`）；`GO3D = {x0:4.384, z0:0.484, step:0.024, n:19, surfaceY:0.2755, stoneR:0.0115, stoneHalfY:0.010, restY:0.2855, topY:0.2955}`。
  - **低棋桌/低棋枰**：宽石台 `x±0.64 / z±0.35`、高 0.22（两侧台面放提子堆）；红漆托沿 `±0.29`、y 0.22–0.23；板面 `±0.26`、y 0.23–0.255；网格竹丝 y 0.255–0.268；九星薄嵌片 y 0.268–0.274（9 个，距中心 ±0.144）；棋子半径 0.0115、半高 0.010、棋底 0.2755、棋心 0.2855、顶 0.2955；最后一手金环 y 0.2715、落子脉冲 y 0.2725。蒲席北 `x[4.16,5.04], z[-0.33,0.31]`、南 `z[1.09,1.73]`、东访客席 `x[5.42,6.42], z[0.20,1.20]`；地面装饰棋罐白 `(4.06,0,−0.34)`、黑 `(5.17,0,1.45)`（顶 0.122）。
  - 提子堆（按提子方分）：`PRISONER = {white:{x:4.09,z:0.44,dz:0.026}, black:{x:5.11,z:0.96,dz:−0.026}}`（白堆西侧收黑子，黑堆东侧收白子），2 列 × N 行，槽位 y = 0.22 + 0.010 = 0.23（石台顶 0.22）。
  - **人物缩放**：庭院幕（含走入与入席）`GO_RIG_SCALE=0.74` 作用于 `char_laozi / char_confucius / char_servant` 的 GLB 根节点；`GO_SIT_DROP = 0.39875×0.74 − 0.002 = 0.293075`（0.39875 为腿组缩到 0.42 时腰枢轴到袍摆的距离）；坐姿含冠约 1.42 m、肩高约 0.78 m；人物铭牌抬升按 `baseLift×0.74 − GO_SIT_DROP×sitBlend` 计算。`makePlacePlan` 的 `toLocal` 将世界目标除以 `rig.root.scale`（IK 仍在未缩放的模型本地坐标中）；`updateRigs` 把 FK 手心乘回 rig 缩放得到持子世界坐标。
  - 相机 `ACT_CONFIGS.go`：`bounds {minX:6.15,maxX:7.05,minZ:0.15,maxZ:1.25}`、`groundY(x>7.1)=0.5`、`start {x:6.95,z:0.7,yaw:π/2,pitch:−0.40}`；views：对坐手谈 `(6.95,0.7)`、俯看十九道 `(6.1,0.7,pitch −0.72)`、老聃（北席）`(6.5,1.0,yaw 1.15,pitch −0.18)`、孔丘（南席）`(6.5,0.42,yaw 1.98,pitch −0.18)`；点光 `(5.2,2.2,1.2) intensity 7.5`；锚点 `obj_go_board [5.06,0.86,0.7]`、`char_laozi [4.6,1.55,0.06]`、`char_confucius [4.6,1.59,1.34]`。
- **两段手臂与 2 骨 IK（`build_blockbench.py`、`web/app.js`）**：
  - 人物右臂拆为 `arm_R`（肩→肘）与子节点 `forearm_R`（肘→手），左臂同样；袖子上袖/下袖、肘盖、袖口、手全部收窄；竹简卷 `{group}_scroll` 挂在 `forearm_R` 下（`char_laozi_scroll`，只在庭院幕隐藏）；导出器递归 `add_child_nodes` 导出前臂与卷轴。
  - `ARM = {L1: 0.3625, L2: 0.41575, sx: −0.325, sy: 0.6875, hx: −0.0375, hy: −0.41575}`；`ARM_R_CFG = {sx:−0.325, hx:−0.0375}`、`ARM_L_CFG = {sx:0.325, hx:0.0375}`；肩点 = 躯干欧拉 (θ 前倾, ψ 偏航, ρ 侧倾) 下的 `(sx, sy, 0) + WAIST_LOCAL`。
  - 静坐膝上姿态由 IK 求得：`LAP_RIGHT = (−0.28, 0.76, 0.20)`、`LAP_LEFT = (0.28, 0.76, 0.20)`、`LAP_LEFT_PLACE = (0.28, 0.76, 0.14)`、`POLE_R = [−0.45,1.0,−0.1]`、`POLE_L = [0.45,1.0,−0.1]`、`REST_POSE = {theta:0.07, rho:0, psi:0, pole:POLE_R}`，由 `solveArmIKLocal` 求出 `REST_ARM_Q / REST_FORE_R_Q / REST_ARM_L_Q / REST_FORE_L_Q / REST_HAND_LOCAL` 并把欧拉写入 `REST_SIT`。
  - `solveTorsoForElbow(ex,ey,ez)` 在 θ∈[−0.3,0.65]、ρ/ψ∈±0.45 上网格 + 坐标下降使肩到肘恰为 `L1`；`solveReachPose(lx,lz,handYLocal)` 对前臂前倾 β∈{0.05,0.14,0.24,0.34,0.42} 令肘在 `H − L2·sinβ·û + L2·cosβ·↑`，求躯干姿态并选总代价最小，返回 `{theta,rho,psi,pole,beta}`；`solveArmIKLocal(pose,target,out,arm)` 对真实手心侧偏 `hx` 做 5 次迭代补偿，输出 `q1,q2,err,gap,hand`。43 手接触帧静态校验：可达、误差 0、前臂倾角 0–1°。
- **手势分段（`makePlacePlan / samplePlace`，秒）**：`PLACE_TIME = {reach:0.48, descend:0.22, hold:0.10, lift:0.22, ret:0.43, capMove:0.24, capDesc:0.12, capHold:0.08, capCarry:0.30, capLower:0.12, capDrop:0.10, capLift:0.14}`。普通一手：`reachUp 0.20`（膝上→`upR`，`upR` 在膝正上方、桌沿以北，z = `REST_HAND_LOCAL.z+0.01`）→ `reachFwd 0.28`（→目标上方悬停 `Ph`，躯干姿态过渡到 `pose`）→ `descend 0.22`（垂直下放至接触点 `Pc`）→ `hold 0.10`（中点松手 release）→ `lift 0.22` → `retBack 0.24`（→`upR`）→ `retDown 0.19`（→膝上），共 **1.45 s**；手目标与躯干姿态按段 `smooth01`，`samplePlace` 写 `g.curSeg/g.curT`。有提子时在 `lift` 后插入每子 7 段 `capMove 0.24 → capDesc 0.12 → capHold 0.08（中点 grab）→ capCarry 0.30 → capLower 0.12 → capDrop 0.10（中点 deposit）→ capLift 0.14`，再 `retBack/retDown`；总长 `1.45 + 1.10×提子数`（第 36 手 2.55 s）。`ev.release/grab[]/deposit[]` 按 dur 缩放。
- **持子高度与事件**：`HAND_UNDER = 0.068`、`HAND_CONTACT_Y = restY + HAND_UNDER = 0.3535`、`HAND_HOVER_Y = 0.5235`、`PILE_HAND_Y = 0.22 + 0.010 + HAND_UNDER = 0.298`；掌心网格最低点约在手心下方 7 cm（×0.74 缩放后约 5.2 cm），取 0.068 使接触帧手底仍高于相邻棋子顶 0.2955，同时持子中心 = 手心 − 0.068 正好落在 0.2855。`beginPlace` 捕获起始四元数、把新子挂到右手（`g.held.kind='place'`）、`pendingIdx`/取消旧金环；`updatePlaceGesture` 在 `release` 把子放入 `goFx.stones`、移金环、脉冲并清 pending；在 `grab` 把被提之子从 `stones` 取出（`kind='prisoner'`）由手带着走；在 `deposit` 放到 `prisonerSlot(color, baseSlot+k)` 并加入 `goFx.prisoners[color]`。`updateRigs` 中：躯干直接设为 plan 姿态；右臂 2 骨 IK 到 plan 目标（首 0.16 s 从起始四元数 slerp、末 0.22 s slerp 回 `REST_ARM_Q/REST_FORE_R_Q`）；左臂 IK 始终把左手固定在 `LAP_LEFT_PLACE`（随躯干 θ/ρ/ψ 变化，首末同样 slerp 回静止四元数）；持子位置 = 右臂 FK 手心下 `HAND_UNDER`；手势结束帧强制四元数回到静止解。`updateLabels` 在任一人物处于 `place` 手势期间隐藏“十九道棋枰（对弈）”浮标。
- **对账与回退（`goFx`）**：`pendingPlaceSet(extraIdx)` 返回 `{place, hold}`：`place` = 最新 pending + 各 rig 正在执行/排队 place.idx（不瞬时生成/显示）；`hold` = 已排队/在手但尚未 `grabbed` 的 captured 点（权威盘面已无此子，但 3D 盘在拿起前仍保留）。`syncGoBoard(pendingIdx, extraSkip, extraPend)` 按 `state.go.board` 增删子（跳过 place/hold；`extraSkip/extraPend` 来自 `payload.result.stage` 的 place 命令），`syncPrisoners(extraPend)` 以 `state.go.captures_white/captures_black` 对账提子堆；`go_prev / go_restart`（`ok!==false && go_summary && 无 place`）调 `cancelGoPlacements()` 清队列、在手棋子、当前 place 手势与 pending/lastRing 后重摆。`loadScene('go')` 首次 `goFxInit(); syncGoBoard(null)` 从盘面/提子数瞬时复原。
- **节拍（`journey.py` / `app.js`）**：`PLACE_GESTURE_DUR=1.45`、`CAPTURE_EXTRA_DUR=1.10`、`REACT_GESTURE_DELAY=0.80`、`REACT_SPEAK_DUR=0.95`、`REACT_NOD_DUR=0.55`；`GESTURE_DUR={bow 1.55, speak 1.4, nod 0.7, place 1.45, inspect 1.4, still 1.7}`；`REPLAY_AUTO_INTERVAL_MS=1600`。
- **关键排错**：① 收手路点 `upR` 原 z=0.24 使 `forearm_R` 扫进桌沿（−0.23 m）→ 改膝正上方 0.21；② 末 0.22 s 前臂误 slerp 到 `Q_IDENTITY` → 改 `REST_FORE_R_Q`；③ 掌心最低点压相邻棋子（−2.7 cm）→ `HAND_UNDER 0.052→0.068`；④ 孔丘左袖探进桌沿（−8.1 cm）→ 落子时左手 IK 改 `LAP_LEFT_PLACE z=0.14`；⑤ `syncGoBoard` 原会删掉未拿起的提子 → `hold` 集合 + `extraPend`。
- **实测与校验（体型匹配后）**：`verify_sim.py` 8 组全 PASS。无头 SwiftShader 自动走完 43 手逐帧顶点—高度间隙采样：**1288 帧，0 次负间隙**（`worstCount 0`），`maxErr 0`；最小间隙：下裳距蒲席 **+2 mm**、孔丘 `forearm_R` 距相邻棋子顶 **+6 mm**、老聃 `forearm_R` 距棋子顶 +3.3 cm、左前臂 ≥ +6.1 cm、躯干 ≥ +8.7 cm、头 ≥ +15.2 cm；终态 `board 46 / 3D 46`、提子堆 `{white:0, black:1}`、盘面提子 `{black:1, white:0}`、`lastRing 279`，事件 `{sync:1, begin:43, release:43, grab:1, deposit:1}`。静态 43 手：0 负间隙（最小 +3.18 cm）、`maxErr 0`。接触/提子帧 IK 残差 <0.3 mm；提子后收手过渡段 `maxGap 0.0723` 模型单位（约 5 cm，手在无持子回撤时对线性路点的偏差，不与物体相交）。控制测试与提子回退专项结果见 README 与 `research/journal/research_journal.md`。
- **诚实边界**：人物是低模方块 + **两段刚体手臂（上臂、前臂）**，无腕、无手指关节、无袖摆/布料物理；落子与提子是 2 骨解析 IK 把手/前臂带到点上方并垂直下放/拿起，不是物理抓握；能覆盖 361 点是因为棋枰按真实比例缩到 0.432 m 网格并把座位收近到 0.64 m。防穿模是采样帧的顶点—高度几何检查，不是连续碰撞检测或物理引擎；无头 SwiftShader 低帧率下动画慢于实时，真实 GPU 60 fps 无此问题。

## 4. 数据与证据

- `sources/processed/journey_data.json`：由 `build_journey_data.py` 合并。
  - `historical_passages`：PAS-01…PAS-36；新增 PAS-29…PAS-36（八佾 3.7/3.9、述而 7.6/7.7、阳货 17.22、左传昭 17、左传襄 25、汉书艺文志[屏蔽]、论语子罕[屏蔽]）。
  - `elements`：Week 8 的 21 项（无 `is_ledger`）+ 18 项五幕账本要素（`is_ledger=true`，带 `act`、`tier_zh`、`ledger_label`、`detail`、`scene_node`；礼案带 `quote/gloss/source_label`，赠言带 `sayings` 与“犹龙”引文）。
- `web/five_scenes.db`：表结构完全沿用 Week 8，仅数据换成 journey_data。
- 三态计数：全库 39 = 据 19 + 推 12 + 设 8；其中五幕账本 18 = 据 8 + 推 6 + 设 4；Week 8 原 21 = 据 11 + 推 6 + 设 4。逐条见 `research/notes/evidence_matrix_five.md`。
- 第四幕账本：`go-game`（弈之存在，据）、`go-style`（汉魏 17 道与隋唐以后 19 道盘制、材质与棋风，推）、`go-board`（老聃孔丘对弈一局（19 路 · 43 手）与落子交互，设）。对弈着法数据文件 `sources/processed/imported_game.json` 只含盘大小、先手、座子与 43 手着法及两条短说明，不含对局者、年代、书名、评注、胜负字段。

## 5. 资产与渲染规格

- Blockbench：16 个 `.bbmodel`，共用 256×256、16×16 像素块图集（32 个 tile）；新场景全部复用 Week 8 图集，不新增贴图 tile。
- 单位：16 BB 单位 = 1 m；面片纹理 Closest 过滤；GLB 用 trimesh 导出，顶层组名即节点名。
- 人物：`make_character_group` 关节层级 legs/torso/head/arm_L/arm_R + 六续新增 forearm_L/forearm_R；保持 Week 8 的深衣、交领右衽、章甫冠等外观；竹简卷挂在 `forearm_R` 下。
- 交互节点命名：`place_*`（地点/大件景物）、`obj_*`（器物/小件）、`char_*`（人物）；`journey.ACT_NODE_MAPS` 把节点映射到 `element_id`，`web/app.js` 的 `anchors` 给每个节点一个手动调好的铭牌锚点（米）。
- 资产体量：`gate_scene.glb` 109 KB / 8 节点、`wilds_scene.glb` 105 KB / 6、`luoyi_five_scenes.glb` 185 KB / 21、`river_scene.glb` 152 KB / 7；各带 `*_nodes.json`，另有 `scene_nodes_five.json`。
- Blender：CPU Cycles，24 samples + denoise，1280×720，AgX；五幕各 2 机位；场景按 glTF→Blender 坐标转换；每幕保存 `.blend`；go 幕隐藏 `char_laozi_scroll`，按座位 `(4.6,0.06,0.0)/(4.6,0.06,1.34)` 与小棋枰新机位渲染；最新重渲 108.3 s。

## 6. 限制

- 前端为单页原生 JS，无框架、无构建；状态集中在 `state` 与 `charRigs`；大屏桌面体验最佳，窄屏仅基本适配。
- 3D 为低模像素风格；人物有腿/躯干/头/两段手臂关节与程序化行走、跽坐、作揖、落子/提子手势，但只有落子/提子时的右臂与静坐时的左臂使用 2 骨解析 IK，其余动作仍是程序化关键帧/欧拉平滑；无步态相位锁定、无碰撞；跽坐是根节点下沉 + 下裳纵向缩放 + 双臂 IK 收在膝上的近似；庭院幕两位人物整体缩放 0.74 以匹配低棋桌与 0.432 m 棋枰；守藏室与庭院的位置由舞台状态驱动，路径为直线段。
- 对弈盘面同时显示在前端 2D 棋盘（19×19 静态格）与 3D 小棋枰（网格 0.432 m、格距 0.024 m；终局 46 枚扁圆低模棋子，按盘面坐标同步；提子堆在石台两侧）；白/黑落子由对应坐席的两段右臂 2 骨 IK 把手落到交叉点并松手，提子时由同一只手拿起被提之子放到本侧提子堆（本局 1 次提子）；人物仍是无指/无腕的单刚体两段手臂，无袖摆物理，不是物理抓握。这局对弈的具体进程与交互属模拟设计，不声称史料记载。
- 自由与自动对话依赖外部 DeepSeek API 的可用性与稳定性，且必须由玩家在页面输入自己的 DeepSeek API Key（仅本标签页 `sessionStorage`，随 `X-DeepSeek-Key` 发送，不使用服务器端 `.env` 回退）；未输入 Key 时规则、3D、走动、坐席与对弈仍可玩；真实调用费用由玩家自己的 Key 承担，可随时暂停自动对话或清除 Key。
- 自动对话的选择（说/走/揖/默然）由模型决定，可能重复、绕圈或与当前机制状态不完全贴合；已用 `allowed_actions`、`AUTO_WALK_TARGETS`、入席禁走与时代词表约束降低风险，但不能保证每次输出都理想。
- 关键词检索而非语义向量；礼案回答为固定原文（不调 LLM），自由/自动对话与“弈中论道”才调 LLM；两者在界面上分别标注来源。

## 7. 工作假设

- 会面年代仍取约前 518 年；《庄子·天运》“行年五十有一南之沛”异说保留为屏蔽文本。
- “弈”在春秋已存在，但道数/材质无实物；汉魏通行 17 道、隋唐以后通行 19 道，均属推；本幕以十九道盘呈现孔老对弈。
- 洛邑河边送别、郑地乡校旧仪、鲁城门形态为推；三选一、涟漪、棋规、对局进程、行囊清单为设。
