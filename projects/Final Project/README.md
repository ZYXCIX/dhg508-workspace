# 孔子适周问礼 3D 历史模拟

**DHG508 · 从 Week 8「洛邑 3D 自主 Agent 模拟」扩展为 Week 9 计划的五幕历史模拟**  
研究对象：约公元前 518 年（鲁昭公二十四年 / 春秋晚期）**孔子适周问礼**与周守藏室之史**老聃**会面的历史场景。  
玩家始终是鲁国大夫**南宫敬叔**：在鲁城门装车辞行 → 宋郑之野观风 → 周守藏室以简问礼 → **庭院弈棋（老聃执白、孔丘执黑，你对坐观弈）** → 洛邑河边临水赠言。

> 本项目位于 `C:\Users\37391\Desktop\课程\学期1\dhg508-workspace\projects\Final Project\`。Week 8 的代码、模型与史料以只读方式复制进本项目后再扩展，原 Week 8 / Week 9 文件夹未被修改。

> **最新修订（对弈呈现 + 体型匹配 · 第四幕为老聃与孔丘的对弈）**
> - 第四幕完全按**老聃（白）与孔丘（黑）在庭院隔枰对弈**来呈现：一局十九道，四枚座子、白先、共 **43 手**；第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子，终局 **黑 23 子、白 23 子，共 46 子；黑提白 1、白提黑 0**。南宫敬叔在东席观弈，并可与二老谈“弈之道”。
> - **界面、提示词与页面数据统一为对弈口径**：第四幕标题为“庭院弈棋 · 对弈”；按钮为「上一手 / 下一手 / **自动落子** / 从头重来」；进度为“对弈 n / 43 手”；状态为“对弈中 / 对弈已毕”；按钮为“观弈盘 · 盘制与来源（推/设）”与“自动论道：孔老隔枰边弈边谈”。对话提示词明确要求二老**以这盘棋对局者的身份**说话，只扣住当前盘面（手数、落点、提子、形势）谈“弈之道”，不引入对局之外的来源说明。第四幕 claim 保持为空（`ACT_TEXT.go.claim = ""`；`build_journey_data.py` 的 `ACT_META_OVERRIDES["go"]["claim"] = ""`，HUD 与“这一幕”页在 claim 为空时均不渲染）。
> - **证据边界**：在模拟中这一局作为孔老对弈呈现；史料只证“弈”存在（据），十九道盘制、材质与棋风为合理推论（推），具体对局进程、落子与提子交互为设计（设）——不声称史书记载了这盘棋，它是模拟情境中的对弈。
> - **落子必须由手真正落到交叉点**：白子由老聃、黑子由孔丘从膝上持子，经桌沿上方探身到手位、垂直下放、松手，再经桌沿上方收回膝上（无飞石/抛物线）。右臂为肩、肘两段刚体（`arm_R → forearm_R`），2 骨解析 IK + 躯干姿态求解；静坐膝上姿态由同一 IK 反推。43 手静态校验全部可达（`maxErr 0`；接触/提子帧 IK 残差 <0.3 mm，提子后收手过渡段残差最大 0.075 模型单位）。
> - **真实比例低棋桌与体型匹配**：网格 **0.432 m**（19 路、格距 0.024 m），棋心 `(4.6, 0.7)`；**低棋桌/棋枰**：石台 `x±0.64 / z±0.35` 高 0.22（两侧台面放提子堆），红漆托沿 `±0.29` 高 0.22–0.23，板面 `±0.26` 高 0.23–0.255，网格竹丝 0.255–0.268，九星嵌片 0.268–0.274；棋子半径 0.0115 m、扁高 0.020 m、棋底 0.2755、棋心 y 0.2855、顶 0.2955；最后一手金环 y 0.2715。**下棋时两位人物整体缩放 `GO_RIG_SCALE=0.74`**（只在庭院幕；未缩放时约 2.2 m 的方块人坐在 0.43 m 小枰后会高到 1.9 m、体型与棋桌不匹配），坐姿根节点下降 `GO_SIT_DROP=0.39875×0.74−0.002=0.293075`（袍摆离席 2 mm），坐姿含冠约 1.42 m、肩高约 0.78 m。座位离棋心 0.64 m：老聃 `(4.6, 0.06, 0.06)`、孔丘 `(4.6, 0.06, 1.34)`；`STAGE_INIT["go"]` 老聃 `(3.05,0,0.06)` yaw π/2、孔丘 `(6.2,0,2.75)` yaw −2.2。相机在东席收近（`x 6.15–7.05, z 0.15–1.25`，默认 `(6.95,0.7)`、俯 −0.40）。
> - **提子由落子者亲手拿起**：第 36 手松手后，孔丘的右手依次移到被提白子处 → 拿起 → 带到本侧石台提子堆 → 放下（每子 +1.10 s，第 36 手共 2.55 s）。提子堆按提子方分：白堆西侧 `(x 4.09, z 0.44)` 收黑子，黑堆东侧 `(x 5.11, z 0.96)` 收白子。`go_prev` 回退时被提白子回到盘上、提子堆清空；`go_restart` 回到四座子。
> - **节拍**：`PLACE_GESTURE_DUR=1.45`、`CAPTURE_EXTRA_DUR=1.10`、`REACT_GESTURE_DELAY=0.80`、`REACT_SPEAK_DUR=0.95`、`REACT_NOD_DUR=0.55`；「自动落子」1.6 秒/手。
> - **实测**：无头 SwiftShader 自动走完 43 手（含提子拿起、携带、放下全程）逐帧采样 **1288 帧、0 次负间隙**（`worstCount 0`），`maxErr 0`；最小间隙：下裳距蒲席 **+2 mm**、孔丘右前臂距相邻棋子顶 **+6 mm**、老聃右前臂距棋子顶 +3.3 cm、左前臂 +6.1 cm、躯干 ≥ +8.7 cm、头 ≥ +15.2 cm；提子事件 `grab 1 / deposit 1`，终态 3D 46 子、提子堆 1 子。Blender 10 张 Cycles 渲染图与 5 个 `.blend` 已重渲（见下）。

---

## 30 秒开始

```powershell
cd "C:\Users\37391\Desktop\课程\学期1\dhg508-workspace\projects\Final Project"

# 1) 启动模拟服务器（默认 http://127.0.0.1:8010）
python -X utf8 code/server.py

# 2) 浏览器打开
start http://127.0.0.1:8010/

# 3)（自由对话）浏览器打开后，在“自由对话”页输入玩家自己的 DeepSeek API Key
#    Key 仅保存在本标签页 sessionStorage，随请求头 X-DeepSeek-Key 发给本机服务器
#    服务器端 .env 中的 Key 不会用于自由对话/自动对话
```

- **不输入玩家 Key**：五幕 3D 漫游、装车、观风、四则礼案、**第四幕孔老对弈（上一手 / 下一手 / 自动落子 / 从头重来，19 路 43 手，含 1 次提子）**、赠言选择、行旅账本、证据卡、史料库全部可玩；自由对话与自动对话按钮会如实提示“未输入玩家 DeepSeek API Key”，不会伪造模型答话，也不会消耗服务器端 Key。
- **输入玩家自己的 Key**：五幕在场人物自由对话与自动对话由真实 DeepSeek Chat Completions 驱动（第 1、2 幕孔丘；第 3、4、5 幕老聃与孔丘）。提示词、局部感知、检索史料、输出、tokens 与美元成本逐笔写入 `artifacts/logs/api_calls.jsonl` 并在界面显示。玩家 Key 只保存在浏览器本标签页 sessionStorage，由浏览器随对话请求发往本机服务器再直连 DeepSeek，不写入 `.env`、日志或数据库。
- 需要 **Python 3.10+**（仅标准库 + `Pillow`/`trimesh`/`numpy`，后三者只在重建 3D 资产时需要）；Node 仅在自动走查截图时需要。

### 可选：重建全部资产 / 数据 / 校验 / 截图

```powershell
python -X utf8 code/build_journey_data.py     # 合并 Week 8/9 史料与证据 → journey_data.json + manifest
python -X utf8 code/build_db.py               # 重建 web/five_scenes.db
python -X utf8 code/build_five_scenes.py      # 生成新 .bbmodel + 4 个新 GLB + 节点映射
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_five_scenes.py
python -X utf8 code/verify_sim.py             # 端到端离线校验（纯规则，不调用 API）
node code/capture_journey.mjs                 # Playwright / msedge 五幕自动走查 + 逐幕截图（需先启动服务器）
```

---

## 五幕玩法

| 幕 | 场景 | 玩法（3D 交互） | 账本（据 / 推 / 设） |
|---|---|---|---|
| **01 鲁城门**<br>装车与辞行 | 夯土城墙、门洞与重檐城楼，鲁君所赐一乘车、两马、御车竖子；车前草席上摆着礼简、束脩、蓑衣 | 点击车/竖子/城门/行囊看证据卡；右侧行装清单把“一乘车、两马、一竖子”三件必选收入行囊，礼简、束脩、蓑衣可选；集齐三件必选后“揖别启程” | 据 1：鲁君赐一乘车两马一竖子<br>推 1：鲁城门与驻车场<br>设 1：行囊清单 |
| **02 宋郑之野**<br>观风与问道 | 一条土路经三处停靠：宋之野社树与石坛、郑之野乡校（白墙红柱小堂、阶前旧简）、野渡木桥与泥中残简；孔丘同行 | 沿路步行或点右侧“记下见闻”：孔丘会先走到该处地标前探看（社树前、乡校阶前、野渡桥头），再入账；面板常驻大字“**0 条 · 可完全核实者**”；野渡弹出标“东汉·约公元1世纪”的**后世回响卡**，明示不入前 518 年角色之口 | 推 2：社树见闻、乡校见闻<br>设 1：野渡残简（后世回响） |
| **03 周守藏室**<br>以简问礼 | 复用并扩展 Week 8 守藏室：漆案上立着四枚礼案竹简，老聃在案后，孔丘在侧 | 点击漆案竹简或右侧按钮“请问”老聃：日食止柩 / 迁主必跸 / 史佚用棺 / 伯禽金革；孔丘首次问礼时走到案侧侍立并作揖；每则回答取《礼记·曾子问》原文并标出处；点“请老聃默然”时老聃转身走到简架前理简；至少问一则方可辞别 | 据：守藏室之史 + 四则礼案（至少一则，四则全问再 +3）<br>推：竹简木架与漆几案 |
| **04 庭院弈棋**<br>对弈 | 洛邑礼院中庭：**真实比例小棋枰（网格 0.432 m、格距 0.024 m、19 路 361 点、九星）**、地面黑白棋罐、三张蒲席；老聃北席（z=0，执白）、孔丘南席（z=1.4，执黑）跽坐，**隔枰正对、彼此面对面**；第一人称在东席观弈（相机 x 6.15–7.05；视角：对坐手谈 / 俯看十九道 / 老聃（北席）/ 孔丘（南席）） | **老聃与孔丘对弈一局十九道**：四枚座子（黑白各二，对角星位），白先，共 43 手着法。右侧 19×19 棋盘显示当前盘面（最后一手金环高亮）与进度 `n / 43`，按钮 **「上一手 / 下一手 / 自动落子（1.6 s/手）/ 从头重来」**；每一步由 `go_engine.try_move(..., n=19)` 棋理校验（气、提子、禁自杀、简单劫）。**白方着法由老聃、黑方着法由孔丘屈肘探身，亲手把棋子落到交叉点；提子时由落子者亲手把被提之子拿起，放到本侧石台提子堆**，二人全程坐席相对、面向对方。第 36 手黑 (3,4) 提掉第 7 手白 (2,4) 一子；终局黑 23 子、白 23 子、共 46 子（黑提白 1、白提黑 0），此后“往洛邑河边”可用。可随时与二老谈“弈之道”，或开启自动论道让二人隔枰边弈边谈 | 据 1：弈之存在（《左传》襄25 前548、《论语》17.22）<br>推 1：汉魏 17 道与隋唐以后 19 道盘制、材质与棋风<br>设 1：老聃孔丘对弈一局（19 路 · 43 手）与落子交互 |
| **05 洛邑河边**<br>临水赠言 | 暮色洛水、芦苇垂柳、泊岸渡船、对岸洛邑城墙剪影；石案上三枚赠言竹简，老聃、孔丘、竖子在侧 | 三句赠言**只选一句**：去骄气与少多欲 / 深藏若虚 / 送人以言；选择后老聃与孔丘走到水边（老聃发言、孔丘望水而叹），Three.js 水面出现扩散涟漪；点“展开行旅账本”看全旅程账本并结束，二人相对作揖 | 据 1：临别赠言（+ 犹龙叹）<br>推 1：洛邑河边送别<br>设 1：三选一与涟漪 |

**行旅账本**：最少完成度 **15 条**（据 5 · 推 6 · 设 4）；四则礼案全问则据 +3，共 **18 条**（据 8 · 推 6 · 设 4）。自动走查实测最终账本 `{"evidenced":8,"inferred":6,"invented":4,"total":18}`。

---

## 自由对话：五幕都有，且是真实模型

`/api/dialogue/say` 与 `/api/dialogue/auto`（`code/agents.py: call_scene_dialogue`）共用同一份 SQLite 史料与同一套成本口径；API Key 必须由玩家在“自由对话”页输入并由前端随请求头 `X-DeepSeek-Key` 发送（仅本标签页 sessionStorage；服务端不使用 `.env` 中的 Key 作为对话回退）：

| 幕 | 可对话者 | 局部感知注入（不发整库） | 示例（真实调用结果） |
|---|---|---|---|
| 01 鲁城门 | 孔丘 | 城门晨景、在场竖子、行囊已备清单、最近对话 | 玩家：“夫子，鲁君所赐一乘车两马，可够适周之用？” → 孔丘：“车一乘、马二匹、竖子一人，足矣。适周非为车马之盛，为观先王遗制、礼乐之所极耳。竖子善守车马，吾与子并载而行。” |
| 02 宋郑之野 | 孔丘（同行） | 当前停靠点（社树/乡校/野渡）、“可完全核实者 0 条”、已停靠处 | “宋，殷之余也，吾能言之；然文献不足，故不足征。足则吾能征之矣。此亦吾所以欲适周，亲观先王遗制也。” |
| 03 周守藏室 | 老聃、孔丘 | WorldSim 当前位置/同处者、已问礼案、事件流 | 玩家：“先生，助葬遇日食，为何止柩道右？” → 老聃：“日食，天之变也。止柩道右，听变以俟其复，惧以人事夺天时耳。” |
| 04 庭院弈棋（对弈） | 老聃（白）、孔丘（黑） | 当前对弈进度 `n/43`、盘面黑白子数、黑提白/白提黑、最近 6 手落子、最近 3 条弈语（去书名后缀）、二人执子与落子/提子状态；明确“老聃与孔丘正在对弈，你是这盘棋的对局者” | 玩家：“这盘棋，先生观来‘弈’中何者为要？” → 老聃：见下“真实调用验证记录” |
| 05 洛邑河边 | 老聃、孔丘 | 洛水送别、三句赠言与已选句、犹龙语境 | 玩家：“先生临别，为何只说一句？” → 老聃：“多言数穷，不如守中。道不在多，一句足矣，在汝能行。” |

**自动对话（参照 Week 8 的“自由演算”）**

- 入口：自由对话页的「▶ 开启自动对话」；对弈页的「▶ 自动论道：孔老隔枰边弈边谈」。再点一次即暂停。
- 机制与 Week 8 `FREE_MODE_INTERVAL_MS = 4200` 一致：每约 **4.2 秒**轮流调用 `/api/dialogue/auto`（对弈时按老聃→孔丘交替；其余幕按在场者列表），模型在 `allowed_auto_actions` 中选择 `speak / walk / bow / remain_silent`（**入席对弈时只允许 `speak / bow / remain_silent`**，不可离席），并在 `walk_to` 里填 `AUTO_WALK_TARGETS` 给出的安全地点编号。服务端把它翻译成舞台命令；前端逐人排队平滑播放（`updateRigs`）；自动对话与“自动落子”是两个独立按钮（后者以 1.6 秒/手推进对局，与 1.45 s 落子手势对齐）；可随时暂停。
- 自动对话与人工发言共用同一套局部感知、时代安全检索、越界过滤与成本账本；状态栏显示“自动对话进行中 · 已自动 N 步 · 下一位：XX（约 Xs 后）”。**没有输入玩家 Key 时点开启只显示缺 Key 提示并停止**（自动走查里实测 `ui_talk_no_key_auto.png`），不会伪造内容，也不会使用服务器端 Key。

**对弈中谈“弈之道”（根据孔老本人思想）**

- 对弈页有 4 个话题按钮（点后跳到自由对话并预填问题）：问老聃“此局‘不争’在何处？”“弈与水何以相通？”；问孔丘“何谓‘其争也君子’？”“对弈可当‘游于艺’否？”。也可直接输入任何问题，或开启「自动论道」让二人**坐在席上**轮流对谈。
- 对话上下文包含：**对弈进度 `n / 43`、盘面黑/白子数（含四座子）、黑提白/白提黑、最近 6 手落子坐标与提子、最近 3 条弈语（已去掉书名后缀）、是否已终局**，并明确：老聃执白、孔丘执黑，二人在庭院隔枰对弈；白子由老聃亲手落、黑子由孔丘亲手落、提子由落子者亲手提起；南宫敬叔在东席观弈问难。system prompt 要求二老**以这盘棋对局者的身份**扣住当前盘面谈“弈之道”，从本人思想出发，**不得把对方写成后世道家/儒家教主，也不谈后世棋经、棋品、九品、国手（称“弈”，不说“围棋”）**：
  - **孔丘**：以“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”“饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已”为底色：弈中有争，但争须有节、有礼、可游可习；重揖让、重反己。
  - **老聃**：以“上善若水，水善利万物而不争”“夫唯不争，故无尤”“柔弱胜刚强”“知其雄，守其雌”“多言数穷，不如守中”为底色：弈中不必争先，处下、守柔、留余、知止；重不言之教。
  - 二人可互相应答、引眼前棋势为喻、就“争/不争”温和驳难。**时代禁用词**：围棋、棋经、十诀、烂柯、九品、当湖、施襄夏、范西屏、黄龙士、吴清源、本因坊等（先秦只称“弈”，后世棋经/棋品/国手不可入角色之口）。
- 本轮真实复拍（对弈口径；走到第 20 手时 3D 盘 24 子含四座子）见下“真实调用验证记录”。

**面对面礼仪（对弈、对话、作揖）**

- **对弈**：`GO_SEATS` 正对——老聃北席 `(4.6, 0.06, 0.06)` 朝南（yaw 0），孔丘南席 `(4.6, 0.06, 1.34)` 朝北（yaw π）：同一 x、分居棋枰两侧 0.64 m、yaw 相差 π，隔枰**正对**；庭院幕两位人物整体缩放 `GO_RIG_SCALE=0.74`、坐姿下降 `GO_SIT_DROP=0.293075`，使坐姿身高与低棋桌相称。对弈时（白方着法由老聃落子、黑方着法由孔丘落子）、发言、自动论道都不转身、不离席，始终面对面。第一人称在东席观弈视角（`bounds x 6.15–7.05, z 0.15–1.25`，默认 `(6.95, 0.7)`，俯仰 −0.40；`groundY(x>7.1)=0.5`），可一键切换“对坐手谈 / 俯看十九道 / 老聃（北席）/ 孔丘（南席）”。
- **落子动作**：`_go_next` 给落子者发 `gesture: "place"`（带 `idx / color / dur`；普通手 1.45 s，有提子时 `1.45 + 1.10×提子数`，并带 `captured:[被提点]`），另一人发 `nod`（0.55 s）或 `speak`（0.95 s）并带 `delay: 0.80`。前端 `makePlacePlan / samplePlace / solveArmIKLocal / beginPlace / updatePlaceGesture` 负责落子与提子：**膝上持子 → 抬到桌沿上方（`upR` 在膝正上方、桌沿以北）→ 前伸到目标交叉点上方 → 垂直下放 → 松手 → 抬起 →（若有提子：依次移到被提点、下放、拿起、带到本侧提子堆、放下、抬起）→ 经 `upR` 回到膝上**。右臂 2 骨 IK（`ARM = {L1 0.3625, L2 0.41575, sx −0.325, sy 0.6875, hx −0.0375, hy −0.41575}`），左臂 IK 始终把左手放在膝上（落子时用 `LAP_LEFT_PLACE=(0.28,0.76,0.14)` 略靠身 6 cm，防止左袖探进桌沿）；静止坐姿即同一 IK 的膝上解。持子高度 `HAND_UNDER=0.068`、`HAND_CONTACT_Y=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.298`，使掌心最低点仍高于相邻棋子顶 0.2955，同时持子中心落在 0.2855；`makePlacePlan` 把世界目标除以 `rig.root.scale` 换成模型本地坐标，`updateRigs` 再把 FK 手心乘回 rig 缩放。
- **对话**：`_face_cmd / _visitor_point / _dialogue_stage`（`journey.py`）。① 只有一位在场者（第 1、2 幕）：发言/作揖前转向第一人称来客锚点 `VISITOR_ANCHORS[act]`；② 两人在场（第 3、5 幕）自动对话：说话者转向对方、听者也转向说话者，**彼此面对面**；③ 两人在场而玩家发问：被问者转向来客、同伴转向说话者；④ 对弈幕为“手谈”：无论如何发问/自动发言，二人保持隔枰相对、面向对方，不转身离席；⑤ 转向用 `face` 命令（最短角 0.48 s 平滑），与 `speak/bow/still` 手势按队列顺序播放。
- **作揖**：第 1 幕竖子回身向玩家作揖、孔丘面向玩家颔首；第 3 幕孔丘走到案侧**面向老聃**作揖；第 4 幕不设起身/收官动作，二人始终坐席相对（自动论道选 `bow` 时在坐席上相对作揖）；第 5 幕结束行旅二人先转向彼此再作揖。唯一例外是“请老聃默然”：老聃**故意转身背对**走到简架前（礼有不应）；之后玩家再请教或与他自由对话，他会先走回案后、面向来客再作答。
- 校验独立组 `verify_facing()`：断言对弈两席同 x、yaw 差 π、白/黑落子手势与发言/作揖不改朝向；43 手后仍坐席相对；第 3/5 幕自动对话双方转向彼此、手动发问者面向来客且同伴面向说话者、作揖前已面向对象。

**第四幕对弈的规则、数据与前端**

- **对局设定**：十九道、四枚座子（黑 (15,3)/(3,15)、白 (3,3)/(15,15)，零基 x 列 y 行）、白先、43 手（奇白偶黑）；每手用 `go_engine.try_move(..., n=19)` 校验合法性（气、提子、禁自杀、简单劫）。**第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子**；全程 43 手合法；终局 **黑 23 子、白 23 子（含座子）共 46 子；黑提白 1、白提黑 0**。`go["cursor"]` 为已下手的数量；`_replay_to` 每手带 `captured_idx`；`go_move` 拒绝自由选点（固定以「下一手 / 自动落子」推进），`go_finish` 仅在终局后幂等，未终局时 `leave_court` 被拒。
- **着法数据**：`sources/processed/imported_game.json` 只含对局所需的 `record_id / board_size / first_color / setup / moves / coordinate_note / provenance_note` 七个字段（`verify_sim.py` 显式断言）；不含对局者、年代、书名、评注、胜负等字段，程序与提示词也不读取其他信息。
- **原自由对弈 AI 的处置**：`go_engine.choose_move_strong / choose_move_basic / choose_laozi_move / score_area` 与 `bench_go.py` 保留为**离线引擎与历史版本**，不再被第四幕调用；先前的“不争·精进”6:0 基准仍记录在 `research/notes/go_ai_benchmark.md`。`set_go_level` 与自由 `go_move` 动作被拒。
- **前端**：`renderGoPanel` 生成 19×19 静态棋盘（九星 3/9/15，最后一手金环高亮）、进度条、四按钮（`go_prev` / `go_next` / `data-replay-auto` / `go_restart`）与说明；`replayAuto` 以 1.6 s 间隔调 `/api/journey/action {type:"go_next"}`，终局/切幕/重置/出错即停；`updateLabels` 在任一人物处于 `place` 手势时隐藏“十九道棋枰（对弈）”浮标以免挡住手与落点。**3D 棋盘与提子堆**：`goFx` 组按 `state.go.board` 摆立体棋子（`GO3D = {x0:4.384, z0:0.484, step:0.024, n:19, surfaceY:0.2755, stoneR:0.0115, stoneHalfY:0.010, restY:0.2855, topY:0.2955}`，棋子 `SphereGeometry(0.0115,10,6)` 压扁 0.010）；`goFx.prisoners.{white,black}` 为提子堆（按提子方分：白堆 x 4.09,z 0.44；黑堆 x 5.11,z 0.96，格距 0.026）。`pendingPlaceSet` 返回 `{place, hold}`：待落点/排队/在手落子不进瞬时同步，提子被拿起前在 3D 盘上继续保留（即使权威盘面已无此子）；`syncGoBoard(pendingIdx, extraSkip, extraPend)` 与 `syncPrisoners(extraPend)` 在 `applyPayload` 与 `loadScene('go')` 时对账；`cancelGoPlacements` 在 `go_prev / go_restart` 时清空队列、在手棋子并重摆；`updateGoFx` 只推进金圈脉冲。
- **证据表述**：`go-game`（弈之存在）仍为据；`go-style` 为“汉魏 17 道与隋唐以后 19 道盘制、材质与棋风”（推）；`go-board` 为“老聃孔丘对弈一局（19 路 · 43 手）与落子交互”（设）。账本仍 18 条。

**历史边界如何守住**

1. 只检索 `era_accessible_to_agents = 1` 的 33 段史料；《庄子·天运》PAS-11、《汉书·艺文志》PAS-35（礼失而求诸野）、《论语·子罕》PAS-36（逝者如斯）永久屏蔽——校验里用“塞满屏蔽词”的假感知做对抗测试也取不到它们。
2. 每幕对话的 system prompt 写明：只能谈当前场景可感之人与物；保持历史人格与著作思想；不得提《论语》《道德经》《史记》《汉书》等后世书名与秦汉以后词汇；不得引用后世才凝练的“逝者如斯”“礼失而求诸野”、不得谈“模拟/玩家/AI/证据等级”等现代元语言；对弈幕另加“对弈论道”规则（二老以对局者身份谈当前盘面；不写后世教主/棋经等）。
3. 模型答话返回后再经 `_sanitize_scene_reply` 时代越界词表过滤；命中则整条拒收、记入 JSONL 的 `era_guard.rejected=true` 并提示换问法（**截至最新累计 407 次真实调用 0 次触发**）。
4. 未输入玩家 Key：`/api/dialogue/say|auto` 返回 401 `missing_player_api_key` 与明确中文提示；前端在发送前也会拦截并提示先输入玩家 Key；不生成假答话；自动对话按钮在无玩家 Key 时会提示并停止。服务端 `.env` 中的 Key 不参与自由对话/自动对话。
5. 已删除 `/api/agent_step` 路由及其 `step_single_agent` / `LAST_AGENT_TELEMETRY` 等死代码，并删除旧的 `agents.call_agent_api`（项目内不再有读取或使用服务器端 Key 的模型调用代码）；`world.py` 仍用于第 3–4 幕对话上下文与离线校验，`/api/player_action` 保留；页面上不再设置“礼院纪事”栏目，前端只保留“这一幕 / 自由对话 / 行旅账本”三栏。

**真实调用验证记录**（DeepSeek 真实 API；玩家 Key 仅存于本页 `sessionStorage`，不入 `.env`/日志/仓库；以下为历史真实调用记录）：

- **截至最新核对累计 407 次真实调用，1,470,630 tokens，$0.240907**（`artifacts/logs/api_calls.jsonl` 逐条含 prompt、感知、输出、usage、latency、cost、检索史料 ID、`scene/mode/era_guard`；不含 API Key）。
  - 历史分段（此前核对）：以前各轮合计 162 次 / 549,199 tokens / $0.084270：含五幕基线、走动/坐下/自动对话/弈中论道/面对面复拍、四续/五续/六续复拍、浏览器端使用；其中 95→159 的 64 次 / 233,828 tokens / $0.034476 是期间你在页面上开启自动对话/自由演算产生的真实调用（go auto 60、luoyi world_step 4）；对弈口径统一后的首次复拍 3 次为 10,842 tokens / $0.002074。
  - **体型匹配后复拍（3 次，10,793 tokens，$0.001409，测试端口 8013，`artifacts/capture_replay_real.mjs`，74.3 s）**：逐手落子到第 20/43 手（3D 盘 24 子含四座子）后，玩家问老聃“这盘棋，先生观来‘弈’中何者为要？”（3,506 tokens / $0.000350 / 900.1 ms）→ “此枰二十手，黑白各十二，未提一子。要不在争先，在留余：水不争而善下，子不迫而势自长。”；自动论道 2 轮：老聃（3,648 tokens / $0.000533 / 1,164.9 ms）“二十手未提一子，君之黑子皆成阵，吾白子散而相连。散者如水，遇石则绕，绕则自全——君争其形，吾守其势。” → 孔丘（3,639 tokens / $0.000529 / 1,311.2 ms）“先生言水善下，然水绕石而流，终必归于海；吾黑子成阵，非欲争形，欲使阵有纪耳。礼者，节也，弈亦须节。”。检索命中 PAS-29/31/32/21，`era_guard.rejected` 均 false；两轮自动时前端 rig 老聃 yaw 0.000 / 孔丘 yaw −3.142、`sit=1`，0 错误。
  - **截至当时 165 次合计**：**屏蔽史料被检索 0 次、越界拦截 0 次**；之后新增调用同样未触发越界拦截。
- 检索命中示例：对弈幕稳定命中 PAS-29（君子无所争/其争也君子）、PAS-31（游于艺/束脩）、PAS-21（上善若水/不争）、PAS-32（博弈）等；act1 孔丘 ↔ PAS-01/27/25/29；act2 孔丘 ↔ PAS-30（宋不足征）；act3 老聃 ↔ PAS-05/06/07（曾子问）。
- 真实截图：`ui_talk_real_llm_gate.png`、`ui_talk_real_llm_river.png`、`ui_auto_dialogue_real_gate.png`（自动对话 · 孔丘走到车马旁）、`ui_go_philosophy_real.png`（本轮复拍：3D 小棋枰 20 手、问老聃“弈中何者为要”）、`ui_go_auto_dialogue_real.png`（本轮复拍：孔老坐席上自动论道）。这些截图拍摄于“玩家 Key 输入框”上线之前；当前界面显示玩家 Key 就绪/未输入、模型、延迟、tokens 与单次美元成本。
- 自动走查 `capture_journey.mjs` 在全新浏览器会话中没有玩家 Key，前端会预检拦截对话/自动对话请求（不产生网络请求、不调用真实 API），保证走查零成本、可重复；真实 Key 测试需由玩家在页面输入自己的 Key。

---

## Blockbench 资产（原生可编辑）

目录 `research/outputs/3d/blockbench/`（共 16 个 `.bbmodel`，均内嵌 256×256 像素图集 `luoyi_pixel_atlas.png`，可直接用 Blockbench 5.x 打开）：

| 新增文件 | 内容 | 对应幕 |
|---|---|---|
| `gate_scene.bbmodel` | 鲁城门全景：夯土城墙/门洞/重檐城楼/旗/道路/树/车马/行囊三件/孔丘与竖子（8 个交互/静态顶层组） | 01 |
| `wilds_scene.bbmodel` | 宋郑之野：土路、社树石坛、乡校小堂、野渡木桥溪水、泥中残简、阶梯远山、同行孔丘（6 组） | 02 |
| `luoyi_five_scenes.bbmodel` | Week 8 礼院全部 16 组 + `obj_go_board`（真实比例小棋枰）+ `obj_slip_eclipse/masters/shiyi/boqin`（21 组） | 03 / 04 |
| `river_scene.bbmodel` | 洛邑河边：南岸、洛水、对岸城墙剪影、渡船、芦苇、垂柳、赠言三简案、老聃/孔丘/竖子（7 组） | 05 |
| `go_board.bbmodel` | 独立十九道小棋枰（网格 0.432 m、九星、`go_board_19x19`）+ 两罐棋子 + 三席（北席老聃、南席孔丘正对，东席为第一人称南宫敬叔的观弈席） | 04 |
| `ritual_slips.bbmodel` | 独立四枚礼案竹简 | 03 |
| `travel_items.bbmodel` | 独立行囊三件（礼简/束脩/蓑衣） | 01 |

**GLB 导出**（`code/build_five_scenes.py`，复用并扩展 `build_blockbench.py` 的图集/人物/导出器）：`gate_scene.glb`（109 KB, 8 节点）、`wilds_scene.glb`（105 KB, 6）、`luoyi_five_scenes.glb`（185 KB, 21；含两段手臂 `forearm_L/R` 与挂在 `forearm_R` 下的 `char_laozi_scroll`）、`river_scene.glb`（152 KB, 7），各带 `*_nodes.json` 与汇总 `scene_nodes_five.json`；Week 8 的 `luoyi_scene.glb` 原样保留。节点命名即证据映射：`place_* / obj_* / char_*`。

---

## Blender 渲染（Blender 5.4 alpha · Cycles CPU · 1280×720 · 24 samples · AgX）

脚本 `code/blender_five_scenes.py`（无头运行，最新六续重渲 108.3 s 完成 5 幕 10 图 + 5 个 `.blend`）；`research/outputs/3d/blender/` 中与 `blender_0*.png`（Week 8 的 4 张）并列：

| 文件 | 画面 |
|---|---|
| `blender_five_01_gate_overview.png` / `_02_gate_carriage_departure.png` | 鲁城门与城楼全景；车马、竖子、孔丘与行囊近景（晨光） |
| `blender_five_03_wilds_overview.png` / `_04_wilds_ford_and_slips.png` | 宋郑之野三停全景；野渡木桥与泥中残简（阴云） |
| `blender_five_05_archive_ritual_cases.png` / `_06_archive_slips_closeup.png` | 守藏室内老聃、孔丘与四枚礼案竹简；竹简特写（灯火） |
| `blender_five_07_go_courtyard_overview.png` / `_08_go_board_closeup.png` | 庭院真实比例小棋枰（19 路九星）、站姿对照的新座位（z=0.0/1.4，无卷轴老聃与孔丘）；小枰特写（暮色） |
| `blender_five_09_river_farewell.png` / `_10_river_boat_moonlight.png` | 洛邑河边赠言三简与三人；泊岸渡船、洛水与对岸城郭（月色） |

`.blend` 工程：`five_scenes_gate/wilds/archive/go/river.blend`（均在渲染目录与 `artifacts/blender/`）。Blender 中以站姿对照展示（实时网页入席后跽坐）；go 幕已隐藏 `char_laozi_scroll` 并按新座位/新棋枰安排机位。

---

## 技术架构

```text
浏览器（web/index.html + app.js + styles.css，Three.js 本地 vendored）
   │  GET  /api/journey/state           五幕状态 + 账本 + 3D 节点表 + 对话记录 + LLM 状态
   │  POST /api/journey/action          权威规则：click / pack_item / depart_gate / visit_stop /
   │                                     leave_wilds / ask_slip / ask_silence / leave_archive /
   │                                     inspect_board / go_next / go_prev / go_restart / go_finish / leave_court /
   │                                     choose_saying / finish_journey / scene_shown / reset
   │  POST /api/dialogue/say|auto       真实 DeepSeek 自由对话（五幕；玩家自带 X-DeepSeek-Key）

   │  GET  /assets/3d/*.glb, /api/evidence, /api/logs
   ▼
Python 标准库 ThreadingHTTPServer（code/server.py，127.0.0.1:8010）
   ├─ journey.py   五幕状态机 + 行旅账本 + 各幕规则 + 舞台调度 + 每幕局部感知上下文 + say()
   ├─ go_engine.py 围棋规则（气/提子/禁自杀/简单劫；默认 17×17，对弈按 n=19 校验）+ 离线 AI 评估器
   ├─ world.py     Week 8 洛邑世界引擎（邻接、感知隔离、宥坐欹器三态、时代拦截、沉默权）
   ├─ agents.py    SKILL 人设、SQLite 时代安全检索、DeepSeek 调用、JSONL 成本留痕、答话越界过滤
   └─ web/five_scenes.db（25 来源 / 36 史料 / 39 要素）+ sources/raw/texts/（22 个原文文件）
```

**主要脚本**：

| 脚本 | 作用 |
|---|---|
| `code/build_journey_data.py` | 合并 Week 8 的 `ask_rites_data.json`、Week 9 的 `five_scenes_data.json` 与 6 条新来源，产出 `journey_data.json` 与 `manifest.json`；第四幕元素与幕文案按“老聃孔丘对弈”口径覆盖 |
| `code/build_db.py` | 读 `journey_data.json`，写 `web/five_scenes.db`（表结构同 Week 8） |
| `code/go_engine.py` | 服务端权威棋规（`group_and_liberties(..., n)`、`try_move(..., n=19)` 返回 `captured_points`）；离线 AI 评估器仅保留为历史版本 |
| `code/bench_go.py` | 离线棋力基准（历史版本，不接入当前第四幕）：精进 vs 初学 6 局确定性对弈 |
| `code/journey.py` | 五幕规则、账本、3D 节点—证据映射、对话上下文与 `say()`；舞台状态与调度命令（入席坐下、亲手落子/提子手势、作揖、河边临水、自动对话 `walk_to`）；对弈幕 `state_note` 以对局者身份注入当前盘面/手数/提子/弈语与孔老思想 |
| `code/build_blockbench.py` | 图集/人物/导出器（六续：手臂拆肩肘两段 `forearm_L/R`、收窄袖口、卷轴挂 `forearm_R`、递归导出） |
| `code/build_five_scenes.py` | 7 个新 `.bbmodel` + 4 个 GLB + 节点映射；真实比例小棋枰（网格 0.432 m / 格距 0.024 m）+ 三张蒲席 + 石台两侧提子堆位 |
| `code/blender_five_scenes.py` | Blender 5.4 无头五幕装配、灯光预设、10 张 Cycles 渲染、5 个 `.blend` |
| `code/agents.py` | DB 路径 `five_scenes.db`；新增五幕场景关键词加权；`call_scene_dialogue`（reply/auto，`allowed_actions / walk_targets`；必须接收玩家随请求传入的 `api_key`，不回退 `.env`）、对弈幕“对弈论道”提示与时代禁用词；`JOURNEY_IGNORE_DOTENV=1` 测试钩子；`_sanitize_scene_reply` |
| `code/server.py` | 保留 Week 8 的 `/api/evidence`、`/api/logs`、`/api/player_action`，新增 journey/dialogue 路由与静态 GLB 服务；已删除 `/api/agent_step` 路由 |
| `code/verify_sim.py` | 纯离线校验 DB / 世界 / 棋规 / 五幕流程 / 舞台调度与自动对话能力 / 对话上下文 / 面对面礼仪 / 资产 / 安全（8 组 PASS） |
| `code/capture_journey.mjs` | Playwright（msedge）走通五幕并截 23 张图；`JOURNEY_IGNORE_DOTENV=1` 服务器零成本运行；断言账本 18 条与错误数 |
| `web/index.html`、`app.js`、`styles.css` | 五幕第一人称 3D 前端（三栏：这一幕 / 自由对话 / 行旅账本；“礼院纪事”栏目已删除）；自由对话页玩家 DeepSeek Key 输入框（`sessionStorage` + `X-DeepSeek-Key`）；`setupCharacterRigs / updateRigs`（行走、跽坐融合、两段臂 2 骨 IK 落子/提子、作揖、发言、颔首、默然）、`goFx` 3D 棋子与提子堆、舞台队列、自动对话循环、对弈话题按钮 |

**坐标与单位**：Blockbench 16 单位 = 1 米；GLB 与 Three.js 为 Y-up、米；Blender 按 glTF→Z-up 导入（`gltf(x,y,z) → blender(x,-z,y)`）。网页里人物的最终位置、朝向、坐/站与手势由权威 `stage` 状态驱动（`state.stage[act]` = 各幕各角色 `{pos:[x, base_y, z], yaw, pose}`，`STAGE_INIT` 为其初值，`GO_SEATS` 为入席位置），刷新页面时按当前 `stage` 瞬间复原（不重播入席动画），正常流程中由 `stage` 命令队列逐步播放。

---

## 验证结果（均在本机实际运行通过）

```powershell
python -X utf8 code/build_journey_data.py   # 25 sources, 36 passages (33 accessible), 39 elements (19/12/8), +18 ledger elements
python -X utf8 code/build_db.py             # 同数，写入 web/five_scenes.db
python -X utf8 code/build_five_scenes.py    # 16 native .bbmodel；4 GLB: 109 / 105 / 185 / 152 KB
blender ... --python code\blender_five_scenes.py   # 10 renders + 5 .blend，108.3 s
python -X utf8 code\verify_sim.py           # ALL VERIFICATION CHECKS PASSED（8 组）
python -X utf8 code\bench_go.py             # （历史版本，离线）精进 vs 初学：6/6 胜，平均差距约 159 目
# 零成本自动走查（不读 .env、不调用真实 API）：
$env:JOURNEY_IGNORE_DOTENV='1'; python -X utf8 code\server.py   # 另开终端
node code\capture_journey.mjs               # 23 张截图；FINAL TALLY 8/6/4=18；CONSOLE/PAGE ERRORS: 0；前端预检拦截无玩家 Key 请求
```

- `verify_sim.py`：[PASS] DB（25/36/33/39）· [PASS] 洛邑世界引擎（感知隔离/邻接/欹器/越界/沉默/RAG）· [PASS] Go（17×17 规则与离线 AI 单测仍在；另含 19 路边界不回绕与 `captured_points` 单测）· [PASS] 五幕流程（账本 15 与 18 两条路径、五幕对话上下文、答话越界词、**第四幕对弈：19 路 361 点、初始仅四座子、`go_move`/早退被拒、`go_next` 43 手白先黑后、`go_prev`/`go_restart`、第 36 手 `captured_idx=[78]`、终局黑 23 白 23 共 46 子、黑提白 1 白提黑 0、数据文件字段校验**）· **[PASS] 舞台与自动对话**（入席/坐姿/两席 `(4.6,0.06,0.0)/(4.6,0.06,1.34)`、`place` 手势 `dur 1.45`（第 36 手 `2.55` 且带 `captured [78]`）、反应手势 `delay 0.80 / dur 0.95 / 0.55`、对弈幕上下文含“十九道对弈/43/不争/其争也君子/游于艺/上善若水”且不含旧记录口径词汇与书名、无玩家 Key 时即使服务器存在 `.env` Key 也抛 `MissingAPIKeyError` 且不改舞台/对话）· [PASS] 资产（16 `.bbmodel`、4 新 GLB + Week 8 GLB、10+4 Blender 图、5 `.blend`）· [PASS] 前端与安全（`.env` 被 `.gitignore` 忽略、`.env.example` 不含 Key 字段、`app.js` 含骨架/坐姿/舞台/自动对话与玩家 Key 输入/请求头钩子、页面不含“礼院纪事”栏目与 `/api/agent_step`、`/week08` 死路由）。
- **手落到点、提子与防穿模实测（体型匹配后；无头 SwiftShader，`JOURNEY_IGNORE_DOTENV=1` 测试端口 8012）**：自动走完 43 手（含第 36 手提子拿起、携带、放到提子堆全程）逐帧采样 **1288 帧**，对两人物 `arm_R / forearm_R / arm_L / forearm_L / torso / head / legs` 全部网格顶点与石台（顶 0.22）、托沿（0.23）、板面/网格/星位/盘上棋子（0.255–0.2955，含提子堆棋子）、蒲席（0.06）求高度间隙：**0 次负间隙**（`worstCount 0`），`maxErr 0`；最小间隙：下裳距蒲席 **+2 mm**、孔丘右前臂距相邻棋子顶 **+6 mm**（y 0.302 vs 0.296，x 4.701,z 0.541）、老聃右前臂距棋子顶 +3.3 cm、左前臂 ≥ +6.1 cm、孔丘躯干 ≥ +8.7 cm、头 ≥ +15.2 cm。IK 残差在接触/提子帧 <0.3 mm，提子后收手过渡段 `maxGap 0.0723` 模型单位（约 5 cm，手在无持子回撤途中对线性路点的最大偏离，不与物体相交）。事件计数 `{sync:1, begin:43, release:43, grab:1, deposit:1}`；终态 `board 46 = 3D 46`、提子堆 `{white:0, black:1}`、盘面提子 `{black:1, white:0}`、`lastRing 279`。静态 43 手 IK 校验：0 负间隙（最小 +3.18 cm，孔丘右前臂在提子堆放下时）、`maxErr 0`、IK `maxGap 0.0723`（同上回撤段）。
- **控制测试**（`artifacts/test_go_controls.mjs`）：4 连点（90 ms 间隔）后盘面 8 子 / 3D 4 子 / `pending 154` → 点 `go_prev` +0.5 s 后盘面 7 / 3D 7 / `pending null` / `lastRing 251`，+3 s 仍 7 无幽灵；`go_restart` 回到 4 座子；`go_next` +2.2 s 后 5 子、`lastRing 249`，0 错误。提子回退专项（`artifacts/test_capture_prev.mjs`）：自动走到第 36 手并等队列播完 → `cursor 36 / 盘面 39 / 3D 39 / has78 false / captures 黑1 / 提子堆 黑1 / lastRing 79`；`go_prev` 到 35 并等空闲 → `cursor 35 / 盘面 39 / 3D 39 / has78 true（被提白子回到盘上）/ has79 false / captures 0/0 / 提子堆 0/0 / lastRing 39`；再 `go_next` 回 36 恢复；`go_restart` → `cursor 0 / 4 / 4 / 提子堆 0 / lastRing −1`；0 错误。
- **零成本走查**（`code/capture_journey.mjs`，8012，体型匹配后 142.8 s）：自动走完五幕并重拍 23 张图；`FINAL TALLY {"evidenced":8,"inferred":6,"invented":4,"total":18}`、`complete=true`、`go moves=43`；`FINAL STAGE go` 老聃 `[4.6,0.06,0.06] yaw 0 pose sitting`、孔丘 `[4.6,0.06,1.34] yaw π pose sitting`；`CONSOLE/PAGE ERRORS: 0`（当前无玩家 Key 路径由前端预检拦截，不发出网络请求）。`act4_go_seated.png` 显示“庭院弈棋 · 对弈”、对弈 0/43、按钮“上一手 / 下一手 / 自动落子 / 从头重来”；`act4_go_moves.png` 为第 12 手落子 `t≥0.60` 手向盘面下放途中（落子期间自动隐藏棋枰浮标）；`act4_go_finished.png` 可见 3D 46 子、石台东侧黑提子堆 1 子与“对弈 43/43 手、黑 23 子、白 23 子、黑提白 1、白提黑 0、对弈已毕”。
- **真实 LLM 测试**：截至最新核对累计 407 次调用 / 1,470,630 tokens / $0.240907（历史分段与体型匹配后复拍 3 次 / 10,793 tokens / $0.001409 / 74.3 s 见上节）；全部调用 0 次越界拦截、0 次屏蔽史料检索。
- **Blender 重渲**：108.3 s，10 图 + 5 `.blend` 更新；`blender_five_07/08_go_*.png` 已人工查看（小棋枰、新座位、无卷轴老聃、新机位）。

**截图索引**（`research/outputs/screenshots/`，28 张 + Week 8 原 12 张）：自动走查 23 张 —— `act0_welcome.png`、`act1_gate.png`、`act1_card_carriage.png`、`act1_gate_depart_ready.png`、`act2_wilds.png`、`act2_wilds_ford_echo.png`、`act3_archive.png`、`act3_archive_reply_eclipse.png`、`act3_archive_all_cases.png`、`act4_go_walking.png`、`act4_go_seated.png`、`act4_go_moves.png`、`act4_go_finished.png`、`act5_river.png`、`act5_river_chosen.png`、`act5_river_ripple.png`、`act5_river_bank.png`、`act5_ending_ledger.png`、`ui_ledger_tab.png`、`ui_talk_tab_no_key.png`、`ui_talk_no_key_auto.png`、`ui_talk_no_key_message.png`、`ui_sources_modal.png`；真实 DeepSeek 5 张 —— `ui_talk_real_llm_gate.png`、`ui_talk_real_llm_river.png`、`ui_auto_dialogue_real_gate.png`、`ui_go_philosophy_real.png`（本轮复拍，问老聃“弈中何者为要”）、`ui_go_auto_dialogue_real.png`（本轮复拍，孔老坐席自动论道）；`web_01…12_*.png` 为 Week 8 原 12 张实机截图。

---

## 目录结构

```text
Final Project/
├── README.md                         本文件
├── .env.example / .gitignore / questions.md
├── code/
│   ├── build_journey_data.py         史料/证据合并脚本
│   ├── build_db.py                   SQLite 构建（five_scenes.db）
│   ├── go_engine.py                  棋规（n 路可配；对弈按 19 路校验）+ 离线 AI
│   ├── journey.py                    五幕状态机与证据映射
│   ├── world.py / agents.py          洛邑世界与真实 LLM 调用
│   ├── server.py                     HTTP 服务（:8010）与 API
│   ├── build_blockbench.py           Week 8 生成器（六续扩展两段手臂/卷轴挂前臂/递归导出）
│   ├── build_five_scenes.py          新 .bbmodel + 4 GLB（含小棋枰）
│   ├── blender_scene.py              Week 8 原 Blender 脚本（保留）
│   ├── blender_five_scenes.py        五幕 Blender 装配与渲染
│   ├── verify_sim.py                 离线校验
│   ├── bench_go.py                   离线 AI 棋力基准（历史版本）
│   ├── capture_journey.mjs           Playwright 自动走查与截图
│   └── README.md
├── web/
│   ├── index.html · app.js · styles.css
│   ├── five_scenes.db
│   └── vendor/                       three.module.js + GLTFLoader/BufferGeometryUtils
├── skills/confucius/SKILL.md · laozi/SKILL.md
├── sources/
│   ├── raw/texts/（22 个原文文件）· raw/images/ · raw/manifest.json（25 来源）
│   └── processed/journey_data.json · ask_rites_data.json（Week 8 原）· five_scenes_data.json（Week 9 计划原数据）
│       · imported_game.json（对局着法数据：19 路/4 座子/43 手，仅棋局字段）· source_extracts.md
├── research/
│   ├── design/design_doc.md          五幕 3D 扩展设计文档
│   ├── journal/research_journal.md   研究日志（含真实调用记录与修复）
│   ├── notes/evidence_matrix.md（Week 8 原 21 项）· evidence_matrix_five.md（18 条账本要素 + 总表）
│   │        · go_ai_benchmark.md（围棋 AI 升级记录、战术单测与 6 局基准）
│   │        · generation_log.md（生成参数、对话提示词、真实调用汇总）
│   ├── references/references.md
│   ├── outputs/3d/（gate/wilds/luoyi_five_scenes/river GLB、blockbench/16 .bbmodel、blender/10 图 + 5 .blend + Week 8 4 图）
│   └── outputs/screenshots/（28 张 = 自动走查 23 + 真实 5；另 Week 8 原 12 张）
└── artifacts/                        本地产物（gitignore）：logs/api_calls.jsonl、blender/、3d/、server 日志、测量脚本等
```

---

## 证据边界与诚实限制

- **三态** 沿用 Week 8：`evidenced 据` 只表示有传世文本出处，**不等于同时代实录或考古实证**；`inferred 推` 是合理推论；`invented 设` 是为可玩性做的设计。所有 39 项要素的来源/推演理由可在“史料库”弹窗与 `journey_data.json` 查到。
- **最实的部分**：守藏室、四则礼案、赠言、犹龙之叹、弈之存在、鲁君赐车马竖子。**最虚的部分**：宋郑之野三停、洛邑河边实景、鲁城门/守藏室/礼院的建筑形制、行囊三件、19 路盘制（春秋无实物，取后世通行制式）、庭院这一局对弈的具体进程与落子/提子交互（模拟设计）、三选一与涟漪。界面上逐条标 `据/推/设`；对弈以孔老对局呈现，但不声称史料记载了这盘棋。
- **时代屏蔽**：《庄子·天运》PAS-11、《汉书·艺文志》“礼失而求诸野”PAS-35、《论语·子罕》“逝者如斯”PAS-36 的 `era_accessible_to_agents=0`，不进入任何角色/Agent 记忆与提示词；第二幕只以“东汉·后世回响卡”出现，且明确标注。
- **LLM 的不确定性**：自由对话与自动对话都是真实模型生成，可能延迟、偶发越界、重复或幻觉；已有词表拦截 + 提示词约束 + JSONL 留痕，但不宣称零错误。未输入玩家 Key 时不做任何假响应，也不使用服务器端 Key 回退。
- **人物动作是程序化近似**：行走为沿直线段的平滑位移 + 摆臂/躯干摆动；跽坐通过降低根节点（庭院幕 `GO_SIT_DROP=0.293075 m`，其余幕 0.38 m）、把下裳缩放至 0.42、庭院幕整体缩放 `GO_RIG_SCALE=0.74`，并把两段手臂用 IK 收在膝上实现，不是真实屈膝关节。庭院落子/提子用**两段刚体手臂（上臂 `arm_R` + 前臂 `forearm_R`）的 2 骨解析 IK**，让手心真正到达交叉点上方并垂直下放/拿起，提子由同一只手从盘上拿起放到本侧提子堆；但**无腕、无手指关节、无袖摆/布料物理，不是物理抓握**，能到达全部 361 点是因为棋枰按真实比例缩成 0.432 m 网格、低棋桌板面高 0.255 m、人物按 0.74 缩放且座位离棋心 0.64 m。棋子是半径 0.0115 m 的扁圆低模球体；本局有且只有 1 次提子（第 36 手黑提第 7 手白一子）。作揖/颔首/默然为程序手势；人物之间无碰撞；防穿模实测为采样帧顶点—高度几何检查，不是物理引擎。
- **自动对话的节奏与费用**：默认 4.2 秒一步、每步一次真实 API 调用（约 $0.0003–$0.0007），长时间开启会持续计费；可随时暂停。自动选 `walk` 时只在 `AUTO_WALK_TARGETS` 预置的安全地点间移动，不会穿桌/穿人/越过棋枰。
- **本地 `.env` 与玩家 Key**：本地 `.env` 已删除（`.gitignore` 仍会忽略未来的 `.env`）；`provider_status` 只读取可选的 `DEEPSEEK_MODEL / DEEPSEEK_BASE_URL`，项目内没有任何读取或使用服务器端 API Key 的模型调用代码（`/api/agent_step` 与 `call_agent_api` 均已删除）。自由对话/自动对话只接受玩家在页面输入并随 `X-DeepSeek-Key` 发来的 Key，没有服务器端回退。自动走查在无玩家 Key 的全新浏览器会话中由前端预检拦截；不要把 `.env` 提交或打包进交付物。
- **低模像素视觉**：Minecraft/Blockbench 方块语汇、服饰冠式、车制、建筑与灯光均为设计拟构，不是考古复原；Blender Cycles 渲染是同一 GLB 的离线出图，与实时网页为两条可重建管线（Blender 中人物为站姿，实时网页入席后才跽坐）。
- **范围**：不修改 Week 8/9 原项目；Week 9 的 Reslides 投影片没有在本项目中重建；本项目也不声称做了学习效果实证。

---

## 已知困难与修复（详细见研究日志）

1. **礼案竹简悬空 6.7 cm**：初版竹简底面高度算错并藏在书卷后面，标签互相叠压；修正为 `y = 1.34375 + 0.008`、前移到 `z=-7.70`、加长并把悬浮铭牌错开（2.02/2.34/2.66/2.98 m）。
2. **守藏室与棋枰过曝**：Three.js PointLight 强度原为 42，把人物与墙面打爆；按物理光照量级下调并降 hemi/sun 能量，保留暖色灯火。
3. **第二幕孔丘挡镜头**：同行孔丘原在路中央近处；相机西移、孔丘让到路侧并删去相机旁一棵树，远山改三层阶梯体块，视野才通透。
4. **账本最小值的口径**：进入守藏室即自动登记 `archive-place`，应为 7 条而非 6 条；为让“只问一则礼案”稳定得到 15 条，把 `gate-kit`、`archive-shelf`、`go-style/go-board`、`river-bank` 设为随机制自动入账。修正后最少 15 条（据 5 · 推 6 · 设 4）与全问 18 条（8/6/4）均在线校验与走查中复现。
5. **无 Key 探测的控制台记录**：浏览器会把 401/503 的 `Failed to load resource` 记为 console error；当前自由对话在前端预检就会拦截无玩家 Key 的请求（不产生网络错误），服务端仍会对缺少 `X-DeepSeek-Key` 的对话请求返回 401。自动走查把预期内的无 Key 响应单独计数，其余错误必须为 0。
6. **多实例服务器抢占端口**：后台多次启动曾让旧进程占住 8010；按命令行筛选 `server.py` 清理后只留单实例（带 `-u` 与日志重定向）。
7. **让人物“坐下”而不换模型**：在 GLB 站姿关节层级上做 `sitBlend` 融合：根节点下降 0.38 m、`legs.scale.y` 压到 0.42、躯干微前倾、双臂收在膝上；行走结束时同步 `baseY = path 终点 y`，入席后用 `scene_shown(4)` 幂等刷新。
8. **入席镜头与标签遮挡**：孔丘入场点贴近相机 → 改从东南入场；`obj_go_board` 标签下移到枰沿以免挡脸，人物铭牌改为每帧跟随 rig；对弈时在 `place` 手势期间自动隐藏棋枰标签，避免手被浮标挡住。
9. **自动对话如何驱动走路**：把 `call_scene_dialogue` 的 auto 模式扩为可传 `allowed_actions` 与 `walk_targets`，解析 `walk_to` 并在后端校验；入席对弈时收窄为 `speak|bow|remain_silent`，前端逐人队列播放，`applyStageSnapshot` 只在场景加载时瞬时复原。
10. **对弈提示词被书名污染**：弈语注释原带“——《论语》…”后缀会被模型照抄；改为只保留引文本身，并断言对弈上下文不含《论语》《道德经》《史记》《礼记》等书名。
11. **并发渲染让 SwiftShader 走查“慢放”**：Blender Cycles 占满 CPU 时同时跑 Playwright，`dt` 被钳到 0.05 s，人物还没走到位就截图；自动走查应在无重负载时运行，真实 GPU 浏览器不受影响。
12. **第四幕旧 UI 与自由对弈清理**：改为固定 43 手进程后，原 17×17 可点击棋盘、棋力切换、自由落子都需重写；`go_move`/`set_go_level` 被拒，`go_engine` 保留 `GO_N=17` 默认给离线基准，对弈显式传 `n=19`。
13. **手真正落到交叉点（落子姿势改正）**：早期单刚体手臂的“悬停 + 指尖飞石”不是真正落子；改为肩/肘两段手臂与 2 骨 IK、真实比例小棋枰（网格 0.432 m）与收近到 0.64 m 的座位。排错：`upR` 收手路点改到膝正上方（z=0.21）避免手指/袖口扫进桌沿（原 −0.23 m）；末 0.22 s 前臂改 slerp 回 `REST_FORE_R_Q`（原误用单位四元数，袖口下压 −0.13 m）；`HAND_UNDER 0.052→0.090`（六续，未缩放掌心最低点原压到相邻棋子顶 −2.7 cm）→`0.068`（体型匹配 0.74 缩放后）；落子时左手 IK 改到 `LAP_LEFT_PLACE=(0.28,0.76,0.14)`（原左袖探进桌沿 −8.2 cm）。六续阶段逐帧 1296 帧 0 负间隙（最小 +1.10 cm）；体型匹配后复测 1288 帧 0 负间隙（最小 +2 mm 下裳—蒲席、+6 mm 右前臂—棋子顶），见下与第 16 条。
14. **19 路提子 bug 与提子拿起**：`go_engine.group_and_liberties` 原固定按 17 路找邻居判气，19 路边界气/提子算错；加 `n` 参数并让 `try_move` 传入后，发现本局第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子，终局黑 23、白 23、共 46 子。前端 `pendingPlaceSet` 分 `{place, hold}`、`applyPayload` 传 `extraSkip/extraPend`，避免 3D 盘提前删掉尚未拿起的提子导致 `grab/deposit` 不触发；`go_prev` 回退到 35 手时被提白子回到盘上、提子堆清空。
15. **第四幕统一为“孔老对弈”口径**：按要求清除界面、提示词与页面数据里的旧记录口径与相关词汇；`journey._dialogue_context` 的对弈 `state_note` 改为“老聃执白、孔丘执黑，以对局者身份扣住当前盘面”，`agents.py` 的“对弈论道”规则同步；`build_journey_data.py` 重写 `go-style`/`go-board` 元素与账本标签，并重跑 `build_journey_data.py` + `build_db.py`；`verify_sim.py` 显式断言对弈上下文不含旧口径词汇；重拍全部 UI 截图与真实复拍。

16. **下棋时体型与棋桌不匹配（低棋桌 + 人物缩放）**：原先庭院幕两人物仍按 1.0 缩放站在（后为坐在）0.60 m 高的大棋桌后；棋枰缩为 0.432 m 后，坐姿含冠仍约 1.9 m、肩高约 1.05 m，像两个巨人俯在儿童小桌上。修正：① 庭院幕（含走入、对弈）两位人物整体缩放 `GO_RIG_SCALE=0.74`，坐姿根节点下降 `GO_SIT_DROP=0.39875×0.74−0.002=0.293075 m`（袍摆离席 2 mm），坐姿含冠约 1.42 m、肩高约 0.78 m；② 棋桌改为低棋桌/低棋枰：石台仍 0.22 m（两侧放提子堆）、红漆托沿 0.22–0.23、板面 0.23–0.255、网格 0.255–0.268、星位 0.268–0.274、棋心 0.2855、顶 0.2955；③ 座位收到离棋心 0.64 m（z=0.06/1.34），`makePlacePlan` 按 `rig.root.scale` 把世界目标换算为模型本地坐标、`updateRigs` 再把 FK 手心乘回缩放，持子高度改 `HAND_UNDER=0.068`（`HAND_CONTACT_Y=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.298`），最后一手金环/脉冲改 y=0.2715/0.2725；④ 重跑 `build_five_scenes.py`、`blender_five_scenes.py`（go 幕人物 overrides 也缩放 0.74 并改新座位/机位）、`verify_sim.py`、静态/逐帧间隙采样与零成本走查。结果：43 手全部可达（`maxErr 0`）、静态 0 负间隙、逐帧 1288 帧 0 负间隙（最小 +2 mm 下裳—蒲席、+6 mm 右前臂—棋子顶），走查 0 错误、账本 18、走完 43 手。
---

## 与三项核心学术文献的对应（沿用 Week 9，落在新机制上）

1. **时尚（2025）**《先秦两汉“孔子问礼于老子”文献用例》，《人文与社会科学学刊》1(3): 198–202。DOI: 10.70693/rwsk.v1i3.786（OA 全文已读）——把汉代凝练的“孔子师老聃/帝王师”还原为有赞助人（鲁君赐车马竖子）、有随从、有具体礼案的旅程：第 1 幕“谁供养问学”、第 3 幕“权威首先是档案馆的制度权威”。
2. **Adam Chapman（2016）** *Digital Games as History*（论点/页码经 Rollinger 2019 书评核对）——宋郑之野用概念模拟（三站 + 账本 + 0 条可核实）而非写实复原；河边送别以“只带走一句”保留历史谦逊。
3. **Ian Bogost（2007）** *Persuasive Games*（ch.1；pp. 28, 43 经 OA 引文核对）——第四幕以一局十九道对弈的逐手推进承载对“弈”的观照，并逐条标出弈之存在为据、盘制/材质/棋风为推、对弈进程与落子/提子交互为设，使程序修辞本身可被审计；对弈中的自由/自动对话把两种思想（孔：其争也君子、游于艺；老：不争、上善若水、处下）变成可被玩家追问、并会反过来引用当前盘面的“活的修辞”，模型被禁止把后世棋经/棋品/国手等后来的围棋话语套到春秋人物口中。原“同一 17 道盘运行两套评分”的设计作为离线棋力基准与研究记录保留在 `go_ai_benchmark.md`。

---

## 未决问题与后续

见 [`questions.md`](questions.md)。简言之：春秋棋枰道数/材质仍无实物可证（十九道盘制属推/设）；这局对弈的具体进程与交互属模拟设计，不声称史料记载；自由对话的史实准确度只能靠提示词、检索与越界词表约束，仍需课堂小样本评估；五幕的“游戏化学习效果”未做实证；移动端触控与性能未优化；人物仍无腕/指关节与袖摆物理；如需投影片更新，可在 Week 9 的 Reslides 中以本项目新截图与 Blender 图替换第 3–8 页素材。
