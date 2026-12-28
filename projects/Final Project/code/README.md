# Code · 五幕行旅 3D 历史模拟

全部源码在项目根目录的 `code/` 下；重建与运行命令见根目录 [`../README.md`](../README.md)。

| 脚本 | 状态 | 作用 |
|---|---|---|
| `build_journey_data.py` | 新增 | 合并 Week 8 `ask_rites_data.json` + Week 9 `five_scenes_data.json` + 6 条新来源 → `sources/processed/journey_data.json`（36 史料、39 要素）并更新 `sources/raw/manifest.json`（25 来源）；第四幕按“老聃孔丘对弈”口径覆盖幕文案、`go-style` / `go-board` 元素与账本标签 |
| `build_db.py` | 修改 | 读 `journey_data.json`，写 `web/five_scenes.db`（25 来源 / 36 史料 / 39 要素：19 据 · 12 推 · 8 设） |
| `go_engine.py` | 新增/修改 | 围棋规则：占点/越界/禁自杀/提子/简单劫；`group_and_liberties(board, start, n=GO_N)`，`try_move(..., n=19)` 返回 `captured` 与 `captured_points`，供第四幕 19 路对弈逐手校验。离线 AI（`choose_move_strong`“不争·精进”、`choose_move_basic`“初学”、`choose_laozi_move`、`score_area`）仅保留为历史版本与离线基准 |
| `bench_go.py` | 新增（历史） | 精进 vs 初学 6 局离线基准（中国式面积分）；结果 6:0、平均差距约 159 目，详见 `research/notes/go_ai_benchmark.md`；不接入当前第四幕 |
| `journey.py` | 新增 | 五幕状态机 `Journey`：装车、三停观风与后世回响、四则礼案 + 默然、**第四幕孔老对弈**（`go_next / go_prev / go_restart / go_finish`，`go_move` 拒绝自由选点；19 路、4 座子、白先、43 手；终局黑 23、白 23、共 46 子，第 36 手黑提第 7 手白一子；未终局不可 `leave_court`）、三选一赠言 + 涟漪、行旅账本（15/18）、3D 节点—证据映射、每幕对话上下文与 `say()`；舞台态含 `GO_SEATS` `(4.6,0.06,0.0)/(4.6,0.06,1.34)` |
| `world.py` | 继承（未改） | Week 8 洛邑礼院世界裁判：5 节点、局部感知隔离、宥坐欹器三态、防时代错置词、沉默权 |
| `agents.py` | 修改 | DB 改为 `five_scenes.db`；五幕地点关键词；`call_scene_dialogue`（reply/auto）必须使用玩家随请求传入的 `api_key`（不回退 `.env`）与 `_sanitize_scene_reply` 答话越界过滤；对弈幕“对弈论道”规则：二老以对局者身份扣住盘面谈弈，不说后世棋经/棋品/国手等；自动对话可传 `allowed_actions / walk_targets`；旧 `call_agent_api` 与服务器端 Key 读取已删除，成本口径保留 |
| `server.py` | 重写 | 标准库 `ThreadingHTTPServer`（默认 `127.0.0.1:8010`）：五幕页面、GLB/渲染图/史料库静态文件、`/api/journey/*`、`/api/dialogue/*`（读取玩家请求头 `X-DeepSeek-Key`，缺失返回 401 `missing_player_api_key`），保留 `/api/player_action`、`/api/evidence`、`/api/logs`；已删除 `/api/agent_step` 路由 |
| `build_blockbench.py` | 修改 | Week 8 生成器：图集 + 9 个 `.bbmodel` + `luoyi_scene.glb` + 导出器；现人物手臂拆为肩/肘两段（`arm_L/R → forearm_L/R`）、收窄袖口、竹简卷 `{group}_scroll` 挂在 `forearm_R` 下、导出器递归导出子节点 |
| `build_five_scenes.py` | 新增/修改 | 生成 7 个新 `.bbmodel`（`gate_scene / wilds_scene / luoyi_five_scenes / river_scene / go_board / ritual_slips / travel_items`）并导出 4 个 GLB + 节点 JSON；`make_go_board_group` 为真实比例低棋桌/小棋枰（网格 0.432 m / 格距 0.024 m、石台 `±0.64×±0.35` 高 0.22、红漆托沿 `±0.29` y 0.22–0.23、板面 `±0.26` y 0.23–0.255、网格 y 0.255–0.268、九星薄嵌片 0.268–0.274、三张蒲席、地面棋罐） |
| `blender_scene.py` | 继承（未改） | Week 8 Blender 脚本（4 张 Cycles 图 + `.blend`） |
| `blender_five_scenes.py` | 新增 | Blender 5.4 无头：五幕灯光/机位/人物重排、10 张 Cycles 图（1280×720，24 samples，最新 108.3 s）+ 5 个 `.blend`；go 幕 `overrides` `(4.6,0.06,0.0)/(4.6,0.06,1.34)`、`hide:["char_laozi_scroll"]`、小棋枰新机位 |
| `verify_sim.py` | 重写 | 纯离线校验（8 组 PASS）：DB、世界引擎、棋规（含 19 路边界不回绕与 `captured_points`）、五幕两条账本路径、对弈上下文与旧口径词断言、面对面礼仪、资产、安全 |
| `capture_journey.mjs` | 新增 | Playwright（msedge）五幕自动走查 + 23 张截图；第四幕：入席 → 逐手 11 手并等 `goIdle` → 第 12 手 `t≥0.60` 落子中拍 `act4_go_moves.png` → `go_prev` → 自动落子到 43/43 → 等 `finished` 且 3D 46 子 + 提子堆 1 后拍 `act4_go_finished.png`；断言账本 8/6/4=18、0 控制台错误（无 Key 的 503 单独计数） |
| `fetch_sources.py` | 继承（未改） | Week 8 原文抓取脚本 |

## 第五幕之外的舞台与动作（人物 / 自动对话 / 对弈）

- `journey.py`：`STAGE_INIT / GO_SEATS / AUTO_WALK_TARGETS` 与 `_stage_walk / _stage_face / _stage_gesture / _stage_stand_up`；各动作结果带 `stage` 命令。入席后老聃北席、孔丘南席，隔枰面对面；`_go_next` 的 `place` 带 `idx / color / dur`（普通 1.45 s；有提子时 `1.45 + 1.10×提子数`，第 36 手 2.55 s 且带 `captured:[78]`），另一人 `nod`（0.55 s）或 `speak`（0.95 s）带 `delay: 0.80`。`_dialogue_context` 的第四幕 `state_note` 以对局者身份写：老聃执白、孔丘执黑，19 路四座子白先共 43 手，含进度、黑白子数、提子、最近 6 手落子、最近 3 条弈语与二人思想提示；不出现书名、旧记录口径词或对局之外的信息。
- `agents.py`：`call_scene_dialogue` 增 `allowed_actions / walk_targets`，auto 模式返回 `walk_to`；`act_id="go"` 追加“对弈论道”规则（二老执子对弈，扣住当前盘面谈弈；禁后世棋经/棋品/国手等；称“弈”，不说“围棋”）；`JOURNEY_IGNORE_DOTENV=1` 测试钩子。
- `web/app.js`：`ACT_TEXT.go` 标题“庭院弈棋 · 对弈”，`claim=""`；按钮「上一手 / 下一手 / 自动落子 / 从头重来」（自动 1.6 s/手）；面板“对弈 n/43 手”“对弈中/对弈已毕”；话题按钮与快速提问都以对弈为题；`renderGoPanel` 19×19 静态棋盘；`updateRigs` 中跽坐融合、手势队列、**两段右臂 2 骨 IK 落子/右手拿起提子**、左手 IK 放在膝上（落子时 `LAP_LEFT_PLACE`）；`goFx` 3D 棋子与提子堆；`updateLabels` 在落子手势期间隐藏棋枰浮标；自动对话 `startAutoMode / runAutoTick / stopAutoMode`；自由对话页玩家 Key 输入框（`sessionStorage`，随 `/api/dialogue/*` 发送 `X-DeepSeek-Key`，不使用服务器端 `.env` Key）；页面已移除“礼院纪事”栏目，服务端 `/api/agent_step` 路由已删除。
- 节拍：`PLACE_GESTURE_DUR=1.45`、`CAPTURE_EXTRA_DUR=1.10`、`REACT_GESTURE_DELAY=0.80`、`REACT_SPEAK_DUR=0.95`、`REACT_NOD_DUR=0.55`；`GESTURE_DUR={bow 1.55, speak 1.4, nod 0.7, place 1.45, inspect 1.4, still 1.7}`；`REPLAY_AUTO_INTERVAL_MS=1600`。

## 第四幕对弈：规则、数据与 3D

- **对局数据**：`sources/processed/imported_game.json` 只含 `record_id / board_size=19 / first_color="white" / setup`（黑 (15,3)/(3,15)、白 (3,3)/(15,15)，零基 x 列 y 行）/ `moves`（43 手，奇白偶黑）/ `coordinate_note` / `provenance_note`；不含对局者、年代、书名、评注、胜负等字段。
- **规则**：`_fresh_go()` 建 19×19 空盘（361 点）、4 枚座子、`cursor=0`、`total=43`、`finished=False`；每手 `try_move(..., n=19)` 校验，第 36 手黑 (3,4) 提第 7 手白 (2,4)（`captured_idx=[78]`）；终局黑 23、白 23、共 46 子，黑提白 1、白提黑 0。`go_prev` / `go_restart` / 终局后幂等 `go_finish`；`go_move` 与 `set_go_level` 被拒。
- **3D 几何**：`GO3D = {x0:4.384, z0:0.484, step:0.024, n:19, surfaceY:0.2755, stoneR:0.0115, stoneHalfY:0.010, restY:0.2855, topY:0.2955}`；棋子 `SphereGeometry(0.0115, 10, 6)` 压扁 0.010；提子堆 `PRISONER = {white:{x:4.09,z:0.44,dz:0.026}, black:{x:5.11,z:0.96,dz:−0.026}}`（按提子方分：白堆西侧收黑子，黑堆东侧收白子）；`prisonerSlot(capturer, n)` 2 列 × N 行，y = 0.22 + 0.010 = 0.23；`GO_RIG_SCALE=0.74`、`GO_SIT_DROP=0.39875×0.74−0.002=0.293075`（庭院幕人物整体缩放与坐姿下降）；最后一手金环 y 0.2715、脉冲 y 0.2725。
- **手臂 IK**：`ARM = {L1:0.3625, L2:0.41575, sx:−0.325, sy:0.6875, hx:−0.0375, hy:−0.41575}`；`ARM_R_CFG={sx:−0.325,hx:−0.0375}`、`ARM_L_CFG={sx:0.325,hx:0.0375}`；`LAP_RIGHT/LAP_LEFT=(∓0.28,0.76,0.20)`、`LAP_LEFT_PLACE=(0.28,0.76,0.14)`、`POLE_R=[−0.45,1,−0.1]`、`POLE_L=[0.45,1,−0.1]`、`REST_POSE={theta:0.07,rho:0,psi:0,pole:POLE_R}`；先以 IK 解出膝上静止解（`REST_ARM_Q / REST_FORE_R_Q / REST_ARM_L_Q / REST_FORE_L_Q`）并写回 `REST_SIT`。
- `solveTorsoForElbow` 网格 + 坐标下降求躯干 θ/ρ/ψ 使肩到肘恰为 L1；`solveReachPose` 对 β∈{0.05,0.14,0.24,0.34,0.42} 选总代价最小的躯干姿态与 pole；`solveArmIKLocal` 2 骨解析 IK + 5 次侧偏 `hx` 补偿，输出 `q1/q2/err/gap/hand`。43 手静态校验：`maxGap 0.00029 m`、`maxErr 0`、全可达。
- `makePlacePlan / samplePlace`：`toLocal` 把世界目标除以 `rig.root.scale`（IK 在未缩放模型本地坐标进行）；`upR = (lerp(rest.x, Ph.x, 0.45), (HAND_HOVER_Y−0.04−rootY)/rig.root.scale, REST_HAND_LOCAL.z+0.01)`；段表（秒）：`reachUp 0.20 → reachFwd 0.28 → descend 0.22 → hold 0.10(release 中点) → lift 0.22 → [每提子: capMove 0.24 → capDesc 0.12 → capHold 0.08(grab 中点) → capCarry 0.30 → capLower 0.12 → capDrop 0.10(deposit 中点) → capLift 0.14] → retBack 0.24 → retDown 0.19`，共 1.45 + 1.10×提子数；每段 smoothstep 插值手目标与躯干姿态，`ev.release/grab[]/deposit[]` 随 `dur` 缩放。`HAND_UNDER=0.068`、`HAND_CONTACT_Y=restY+0.068=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.22+0.010+0.068=0.298`；持子位置 = 右臂 FK 手心 − `HAND_UNDER`。
- `beginPlace` 捕获起始四元数、创建新子（`g.held.kind='place'`）、`pendingIdx`；`updatePlaceGesture` 在 `release` 入 `goFx.stones`、移金环、脉冲、清 pending，在 `grab` 从 `stones` 取被提子（`kind='prisoner'`），在 `deposit` 放到 `prisonerSlot` 并入 `goFx.prisoners[color]`。`updateRigs` 中 place 激活时躯干直接设为 plan 姿态；右臂 IK 到 plan 目标（首 0.16 s / 末 0.22 s 与起始/静止四元数 slerp）；左臂 IK 始终固定在 `LAP_LEFT_PLACE`；结束帧强制四元数回静止解。
- `pendingPlaceSet(extraIdx)` 返回 `{place, hold}`：`place` = 最新 pending + 各 rig 正在执行/排队 place.idx（不瞬时生成/显示）；`hold` = 已排队/在手但未 `grabbed` 的 captured 点（权威盘面已无此子，但 3D 盘在拿起前仍保留）。`syncGoBoard(pendingIdx, extraSkip, extraPend)`、`syncPrisoners(extraPend)` 以 `state.go.board` 与 `captures_white/captures_black` 对账；`applyPayload` 从 `payload.result.stage` 的 place 命令收集 `idx/captured/color` 作 `extraSkip/extraPend`；`go_prev/go_restart` 调 `cancelGoPlacements()` 清队列、在手棋子、当前 place 手势并重摆；`goFx.events` 记 `sync/begin/release/grab/deposit/cancel`。
- 关键排错：① 收手路点 `upR` 原 z=0.24 使 `forearm_R` 扫进桌沿（−0.23 m）→ 改膝正上方 z=0.21；② 末 0.22 s 前臂原误 slerp 到 `Q_IDENTITY` → 改 `REST_FORE_R_Q`；③ 掌心最低点压相邻棋子（−2.7 cm）→ `HAND_UNDER 0.052→0.068`（缩放 0.74 后掌心最低点约在手心下 5.2 cm）；④ 孔丘左袖探进桌沿（−8.2 cm）→ 落子时左手 IK 到 `LAP_LEFT_PLACE z=0.14`；⑤ `syncGoBoard` 原删掉未拿起的提子 → `hold` 集合 + `extraPend`；⑥ 体型与棋桌不匹配 → 庭院幕人物缩放 `GO_RIG_SCALE=0.74`、坐姿下降 `GO_SIT_DROP=0.293075`、棋桌改为低棋桌（板面高 0.255）、座位收到离棋心 0.64 m（z=0.06/1.34），`makePlacePlan` 世界→本地除以 rig 缩放、`updateRigs` FK 手心乘回缩放。

## 常用命令（在项目根目录下）

```powershell
python -X utf8 code/build_journey_data.py
python -X utf8 code/build_db.py
python -X utf8 code/build_five_scenes.py
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_five_scenes.py
python -X utf8 code/verify_sim.py
python -X utf8 code/bench_go.py
python -X utf8 code/server.py          # http://127.0.0.1:8010/
node code/capture_journey.mjs          # 需先启动服务器；Playwright 取自 reslides-main

# 零成本自动走查（另开终端，无 Key 服务器）：
$env:JOURNEY_IGNORE_DOTENV='1'; python -X utf8 code/server.py --port 8012
$env:JOURNEY_URL='http://127.0.0.1:8012/'; node code/capture_journey.mjs
```

## 校验与测量（六续阶段实测；其后“体型匹配修订”的最新数值见文末）

- `verify_sim.py`：8 组 PASS（含 19 路边界不回绕、`captured_points`、第 36 手 `dur 2.55 / captured [78]`、终局 23/23/46 与提子 1/0、两席 `(4.6,0.06,0.0)/(4.6,0.06,1.34)`、反应 `delay 0.80 / dur 0.95 / 0.55`、对弈上下文含“十九道对弈…”且不含旧记录口径词与书名）。
- 静态 43 手 IK（`artifacts/static_clearance.mjs`）：0 负间隙、`maxGap 0.00029 m`、`maxErr 0`。
- 逐帧防穿模（`artifacts/check_go_clearance.mjs`，无头 SwiftShader 自动走完 43 手）：**1296 帧、0 次负间隙**、`maxGap 0.00017 m`、`maxErr 0`；最小间隙 +1.10 cm（孔丘右前臂距相邻棋子顶）、+1.67 cm（老聃右前臂距棋子顶）、+1.87 cm（下裳距蒲席），左前臂 ≥ 20.0 cm、头/躯干 ≥ 24 cm；事件 `{sync:1, begin:43, release:43, grab:1, deposit:1}`；终态 `board 46 = 3D 46`、提子堆 `{white:0, black:1}`、`captures {black:1, white:0}`、`lastRing 279`。
- 控制测试（`artifacts/test_go_controls.mjs`）：4 连点 → 盘面 8 / 3D 4 / `pending 154` → `go_prev` +0.5 s：盘面 7 / 3D 7 / `pending null` / `lastRing 251` → +3 s 仍 7（无幽灵）→ `go_restart` 4/4 → `go_next` +2.2 s：5/5 / `lastRing 249`；0 错误。提子回退专项（`artifacts/test_capture_prev.mjs`）：第 36 手后 `cursor 36 / board 39 / 3D 39 / has78 false / captures 黑1 / 提子堆 黑1 / lastRing 79`；`go_prev` 到 35：`board 39 / 3D 39 / has78 true / has79 false / captures 0/0 / 提子堆 0/0 / lastRing 39`；`go_next` 回 36 恢复；`go_restart` 4/4/提子堆 0/`lastRing −1`；0 错误。
- 零成本走查（`code/capture_journey.mjs`）：23 张截图重拍、`FINAL TALLY 8/6/4=18`、`go moves 43`、`FINAL STAGE go` 座位 `(4.6,0.06,0.06)/(4.6,0.06,1.34)` 均 `sitting`、`CONSOLE/PAGE ERRORS: 0`、1 次预期 503。`act4_go_seated.png` 标题“庭院弈棋 · 对弈”、进度“对弈 0 / 43 手”；`act4_go_moves.png` 为第 12 手落子 `t≥0.60`；`act4_go_finished.png` 显示 3D 46 子、提子堆 1、黑 23/白 23/黑提白 1/白提黑 0、“对弈已毕”。
- 真实复拍（`artifacts/capture_replay_real.mjs`，8013 正常 `.env`，72.8 s，3 次，0 错误）：第 20 手问老聃“这盘棋，先生观来‘弈’中何者为要？”→ 3,522 tokens / $0.000675；自动论道老聃 3,668 tokens / $0.000670、孔丘 3,652 tokens / $0.000730；共 10,842 tokens / $0.002074；累计 162 次 / 549,199 tokens / $0.084270；0 越界、0 屏蔽史料。`ui_go_philosophy_real.png`、`ui_go_auto_dialogue_real.png` 已重拍。
- Blender：108.3 s，10 图 + 5 `.blend` 更新（`blender_five_07/08_go_*.png` 已查看：小棋枰/新座位/无卷轴正常）。

## 体型匹配修订（2026-12-28 最新）

- **问题**：庭院幕两位人物原按 1.0 缩放坐在 0.60 m 高棋桌后；棋枰缩为 0.432 m 后坐姿含冠约 1.9 m、肩高约 1.05 m，与棋桌/棋盘明显不匹配。
- **改动**：`web/app.js` 新增 `GO_RIG_SCALE = 0.74`、`GO_SIT_DROP = 0.39875 × 0.74 − 0.002 = 0.293075`（`sitDropFor(key)`，仅 `go` 幕；`setupCharacterRigs / applyStageSnapshot` 设置 `rig.root.scale`，`applySitTransform / updateRigs / applyStageSnapshot` 使用新下降量，人物铭牌 lift 同步缩放）。`GO3D = {surfaceY:0.2755, restY:0.2855, topY:0.2955}`；`HAND_UNDER=0.068`、`HAND_CONTACT_Y=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.298`；`prisonerSlot` y=`0.22+0.010`；最后一手金环 y=0.2715、脉冲 y=0.2725。`makePlacePlan` 的 `toLocal` 与 `upR` 按 `rig.root.scale` 做世界↔本地换算；`updateRigs` 计算 `g.lastHand`/持子位置时把 FK 手心乘回 rig 缩放；`window.__journey` 导出 `GO_RIG_SCALE / GO_SIT_DROP`。
- **`build_five_scenes.py`**：`make_go_board_group` 改为低棋桌/低棋枰（石台 0..0.22；红漆托沿 0.22..0.23；板面 0.23..0.255；网格 0.255..0.268；星位 0.268..0.274），重跑 4 GLB（`gate_scene.glb` 109 KB / `wilds_scene.glb` 105 KB / `luoyi_five_scenes.glb` 185 KB / `river_scene.glb` 152 KB）+ 16 `.bbmodel`。
- **`journey.py / verify_sim.py`**：`GO_SEATS` 老聃 `[4.6,0.06,0.06] yaw 0`、孔丘 `[4.6,0.06,1.34] yaw π`；`STAGE_INIT["go"]["laozi"]` z=0.06；`verify_sim.py` 座位断言同步，8 组 PASS。
- **`blender_five_scenes.py`**：go 幕 overrides 改为 `char_laozi (4.6,0.06,0.06) yaw 0 scale 0.74`、`char_confucius (4.6,0.06,1.34) yaw π scale 0.74`，并支持 overrides 第 4 项缩放；机位/灯光下调；重渲 10 图 + 5 `.blend`。
- **实测**：静态 43 手 0 负间隙（最小 +3.18 cm）、`maxErr 0`；逐帧 **1288 帧 0 负间隙**（下裳—蒲席 +2 mm、孔丘右前臂—相邻棋子顶 +6 mm、老聃右前臂 +3.3 cm、左前臂 +6.1 cm、躯干 ≥ +8.7 cm、头 ≥ +15.2 cm），终态 46 子/提子堆 1/`lastRing 279`/事件 `sync1 begin43 release43 grab1 deposit1`；零成本走查 142.8 s、23 图、0 页面错误、账本 18、走完 43 手，`FINAL STAGE go` 座位 `[4.6,0.06,0.06]`/`[4.6,0.06,1.34]`。接触/提子帧 IK 残差 <0.3 mm；提子后收手过渡段 `maxGap 0.0723` 模型单位（约 5 cm，手在无持子回撤时对线性路点的最大偏离，不与物体相交）。
- **诚实边界**：整体缩放只改变庭院幕两人的视觉体型，不改变场景/骰子/棋盘尺寸；人物仍是两段刚体手臂（无腕/指、无袖摆物理）；坐姿下降与腿组缩放仍是近似，不是真实屈膝。

