# 研究日志（Research Journal）

- [设计文档](../design/design_doc.md)

> 注：第四幕庭院的几何、座位、人物缩放与持子数值以最上方“2026-12-28（体型匹配）”条目为准；更早条目中的旧数值（如 0.60 m 棋桌、0.6205 棋底、0.090 持子高度、座位 0 / 1.4）仅作过程记录。
>
> 注（2026-12-29）：本文为历史过程记录，其中提到的“礼院纪事”栏目、`/api/agent_step`、服务器端 `.env` Key 用法、旧截图数量等均已被后续修订取代；当前口径（三栏界面、玩家自带 Key、已删除 `/api/agent_step` 与 `/week08`、`call_agent_api` 已删除）以根目录 `README.md` 与 `questions.md` 为准。

## 2026-12-28（体型匹配）— 低棋桌 + 人物缩放，修正下棋时体型不匹配

### 1. 要求与问题
- 用户：“下棋时的体型有点不匹配”。
- 诊断（临时调试图已清理）：第四幕人物仍按 1.0 缩放，只把根节点降 0.38 m；3/4 幕棋桌高 0.60 m、棋枰网格 0.432 m，坐姿含冠约 1.9 m、肩高约 1.05 m，像两个巨人俯在儿童小枰前；腿组被压到 0.42 而躯干/头/手臂保持站立尺寸，上下身比例也失真。另核对到 `makePlacePlan` 的本地目标未按人物缩放换算，若只缩人物会够不到/悬空。

### 2. 改法
- `web/app.js`：`GO_RIG_SCALE = 0.74`（庭院幕含走入与入席，`setupCharacterRigs / applyStageSnapshot` 设 `rig.root.scale`）；`GO_SIT_DROP = 0.39875×0.74 − 0.002 = 0.293075`（`sitDropFor(key=currentActKey)`，仅 go 幕；其余幕仍 0.38；袍摆离席 2 mm，修正最初 `sitDropFor()` 无参默认返回 0.38 的 bug）；`applySitTransform / applyStageSnapshot / updateRigs` 用新下降量；人物铭牌高度按 `baseLift×0.74 − GO_SIT_DROP×sitBlend`。
- 低棋桌/低棋枰（`build_five_scenes.py: make_go_board_group` 与 `web/app.js GO3D`）：石台 0..0.22（提子堆仍在两侧台面）；红漆托沿 `±0.29` 0.22..0.23；板面 `±0.26` 0.23..0.255；网格竹丝 0.255..0.268；九星薄嵌片 0.268..0.274；棋底 0.2755、棋心 0.2855、顶 0.2955；最后一手金环 y=0.2715、落子脉冲 y=0.2725（原 0.6165/0.6175）。重跑 `build_five_scenes.py`：4 GLB 109/105/185/152 KB、16 `.bbmodel`。
- 座位与持子：`GO_SEATS` 老聃 `[4.6,0.06,0.06]`、孔丘 `[4.6,0.06,1.34]`（离棋心 0.64 m）；`STAGE_INIT["go"]["laozi"]` z=0.06；锚点 `char_laozi [4.6,1.55,0.06]`、`char_confucius [4.6,1.59,1.34]`。`HAND_UNDER=0.068`（原 0.064 调大 4 mm 以提高对相邻棋子的余量）、`HAND_CONTACT_Y=restY+0.068=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.22+0.010+0.068=0.298`；`prisonerSlot` y=0.23。`makePlacePlan` 的 `toLocal` 与 `upR` 把世界目标除 `rig.root.scale`；`updateRigs` 把 FK 手心乘回缩放得 `hxw/hzw/hyw` 与持子位置。`solveArmIKLocal` 迭代 5→12 次（对缩放后少数极限点无坏处）。
- `journey.py` 座位/注释同步；`verify_sim.py` 座位断言 `(4.6,0.06,0.06)/(4.6,0.06,1.34)`，8 组 PASS。
- `blender_five_scenes.py`：overrides 支持第 4 项缩放；go 幕 `char_laozi (4.6,0.06,0.06) yaw0 ×0.74`、`char_confucius (4.6,0.06,1.34) yawπ ×0.74`，灯光/机位下调（overview `g2b(8.2,2.25,2.0)→g2b(4.55,0.62,0.7)` 36 mm；closeup `g2b(6.5,1.5,0.72)→g2b(4.6,0.47,0.7)` 44 mm）；重渲 107.9 s，`blender_five_07/08_go_*.png` 已查看（低棋桌、0.74 站姿对照人物比例正常）。

### 3. 实测与验证
- 可达性：43 手（含提子点与提子堆）静态 `maxErr 0`，接触/提子帧 IK 残差 <0.3 mm；提子后收手过渡段 `maxGap 0.0723` 模型单位（约 5 cm，无持子回撤时对线性路点的最大偏离，不与物体相交）。
- 静态 43 手（`artifacts/static_clearance.mjs`，新座位/新高度）：**0 负间隙**；最小 +3.18 cm（孔丘 `forearm_R` 在提子堆放下时，台面 0.22）、老聃 `forearm_R` +3.94 cm、左臂 +5.91 cm、躯干 ≥ +8.51 cm、头 +11.21 cm。
- 逐帧防穿模（`artifacts/check_go_clearance.mjs`，无头 SwiftShader，8012 无 Key，自动走完 43 手含提子）：**1288 帧，0 次负间隙**（`worstCount 0`），`maxErr 0`；最小间隙：下裳—蒲席 **+2 mm**、孔丘 `forearm_R`—相邻棋子顶 **+6 mm**（y 0.302 vs 0.296，x 4.701,z 0.541）、老聃 `forearm_R`—棋子顶 +3.32 cm、左右 `arm_L` +6.11 cm、孔丘躯干 +8.71 cm、头 ≥ +15.22 cm。终态 `board 46 / 3D 46 / prisoners {white:0,black:1} / captures {black:1,white:0} / lastRing 279`，事件 `{sync:1, begin:43, release:43, grab:1, deposit:1}`。
- 零成本走查（`code/capture_journey.mjs`，8012）：142.8 s、23 张截图重拍、`FINAL TALLY 8/6/4=18`、`go moves 43`、`FINAL STAGE go` 座位 `[4.6,0.06,0.06]/[4.6,0.06,1.34]` 均 sitting、0 页面错误、1 次预期 503；`act4_go_seated.png`、`act4_go_moves.png`、`act4_go_finished.png` 已查看：人物与低棋桌/小枰比例协调，落子姿势自然。
- 真实调用：见生成日志 5.11 与 README 最新累计。

### 4. 边界
- 整体缩放只改庭院幕人物视觉体型，不改棋盘/场景/骰子尺寸；人物仍是两段刚体手臂（无腕/指/袖摆物理），坐姿下降与腿组缩放仍是近似。
- 棋盘降低后，原“坐姿手要向下探”的路径成为自然低手位；提子堆保留在 0.22 m 石台侧条上，兼顾可达与构图。
- 之前“最新 / 六续”条目中 0.6205/0.6305/0.6405、HAND_UNDER 0.090、0.60 m 棋桌、座位 0/1.4 等数值均为本轮之前的记录，已被本节取代。

---

## 2026-12-28（最新）— 第四幕统一为“老聃与孔丘对弈”口径

### 1. 要求与改动
- 用户要求：第四幕不再使用旧记录口径的词汇，要把这盘棋当作老聃与孔丘的对弈；也不添加对局之外的来源说明。
- 界面：第四幕副标题“对弈”；按钮「上一手 / 下一手 / 自动落子 / 从头重来」；进度“对弈 n / 43 手”；状态“对弈中 / 对弈已毕”；“观弈盘 · 盘制与来源（推/设）”“自动论道：孔老隔枰边弈边谈”；快速提问改为“这盘棋，先生观来‘弈’中何者为要？”“对弈可当游于艺否？”等；结果文案改为“对弈：第 n/43 手…”“对弈已毕…”“此局已终…”“已回到开局…”等。
- 提示词：`journey._dialogue_context` 的 act 4 `state_note` 改为“十九道对弈：老聃执白、孔丘执黑，正在庭院棋枰上对弈一局（19 路、四座子、白先、共 43 手）……请以这盘棋对局者的身份，扣住当前盘面来谈‘弈之道’”；`agents.py` 的规则改为【对弈论道】，删除旧记录口径、对局外来源说明与相关禁令，保留对后世棋经/棋品/国手等词的禁用；`updateLabels` 在落子期间隐藏棋枰浮标。
- 数据：`build_journey_data.py` 重写 `go-style`（“汉魏 17 道与隋唐以后 19 道盘制、材质与棋风”，推）、`go-board`（“老聃孔丘对弈一局（19 路 · 43 手）与落子交互”，设）与幕文案（副标题“对弈”、`claim=""`、design/history 为对弈口径），重跑 `build_journey_data.py` + `build_db.py`（25/36/39，账本 18 = 8/6/4）；`imported_game.json` 的 `provenance_note` 改为“仅含对局数据：盘大小、先手、座子与 43 手着法；不含对局者、年代、书名、评注、胜负等信息”。`verify_sim.py` 断言对弈上下文含“十九道对弈”等词且不含旧记录口径词汇与书名。
- 证据：在模拟中把这局棋作为老聃与孔丘的对弈；`go-game` 据、`go-style` 推、`go-board` 设；不声称史书记载了这盘棋。

### 2. 验证与真实调用
- `verify_sim.py` 8 组全 PASS；逐帧 1296 帧 0 负间隙、静态 43 手 `maxGap 0.00029 m / maxErr 0`（落子/提子逻辑未改，数据不变）。
- 零成本走查 `capture_journey.mjs`（8012）：23 张截图重拍；`FINAL TALLY 8/6/4=18`、`go moves 43`、席位 `[4.6,0.06,0]`/`[4.6,0.06,1.4]` 均 sitting、`CONSOLE/PAGE ERRORS: 0`、1 次预期 503。`act4_go_seated.png` 显示“庭院弈棋 · 对弈、对弈 0 / 43 手、自动落子”；`act4_go_finished.png` 显示 3D 46 子、提子堆 1、“对弈 43/43 手、黑 23 子、白 23 子、黑提白 1、白提黑 0、对弈已毕”。
- 真实复拍（8013 正常 `.env`，`artifacts/capture_replay_real.mjs`，72.8 s，3 次，0 错误）：第 20 手问老聃“这盘棋，先生观来‘弈’中何者为要？”（3,522 tokens / $0.000675 / 978.3 ms）→“敬叔问弈之要。观此枰上黑白各十二，未提一子，势犹未分。吾以为弈不在争先，在处下留余；水不争而善胜，子不轻提而势自厚。”；自动论道老聃（3,668 tokens / $0.000670 / 1,823.6 ms）“君言‘其争也君子’，善。然此枰上二十手，黑白各十二，未提一子。吾落子唯求不迫，如水流于隙；争者未必得，处下者势自厚。” → 孔丘（3,652 tokens / $0.000730 / 1,046.0 ms）“先生言水不争而善胜，丘受教。然枰上黑白各十二，势犹未分；丘以为弈如射，揖让而升，争而不失其节，斯为君子之争。”检索 PAS-29/31/32/21，0 次越界。3 次共 10,842 tokens / $0.002074。
- 日志累计：**162 次 / 549,199 tokens / $0.084270**。其中 95→159 的 64 次 / 233,828 tokens / $0.034476 为期间你在页面上开启自动对话/自由演算产生的真实调用（go auto 60、luoyi world_step 4）；本轮复拍 3 次为最后 10,842 tokens / $0.002074。全部 162 次 0 次越界拦截、0 次屏蔽史料检索。`ui_go_philosophy_real.png`、`ui_go_auto_dialogue_real.png` 已重拍并查看。

---

## 2026-12-28（六续）— 手真正落到交叉点与亲手提子

### 1. 要求、定位与棋规修正
- 用户：“落子的姿势不对，不能‘扔棋子’。棋盘中的提子要拿起。”并删去第四幕原 claim 段。
- 定位：五续的落子是“右臂悬停/指向 + 棋子末段 0.30 s 低弧线飞落”（`launchStone / flights / launchSkip`）；单刚体手臂够不到 1.62 m 大棋盘，看起来像从指尖扔石；`goFx` 只有 `stones`，没有提子拿起与提子堆。
- **19 路提子 bug**：`go_engine.group_and_liberties(board, start)` 固定用 `GO_N=17` 的邻居判气，19 路边界的气与提子会算错。改为 `group_and_liberties(board, start, n=GO_N)`，`try_move` 把 `n` 传进去，并返回 `captured_points`。修正后本谱**有 1 次提子**：第 36 手黑 (3,4)（idx 79）提第 7 手白 (2,4)（idx 78）；终局 **黑 23、白 23、共 46 子；黑提白 1、白提黑 0**。`journey._replay_to` 每手带 `captured_idx`；`_go_next` 的 `place` 仅在提子时带 `captured:[...]`，`dur = PLACE_GESTURE_DUR + CAPTURE_EXTRA_DUR×提子数`（第 36 手 2.55 s）；终局消息由写死的“47 子/0 提子”改为动态子数与提子数；`verify_sim.py` 加 19 路边界不回绕与 `captured_points` 单测、第 36 手 `dur 2.55 / captured [78]`、终局 23/23/46 与提子 1/0。
- **claim 段留空**：`ACT_TEXT.go.claim = ""`；HUD `#act-claim` 与 `actIntro` 仅在 claim 非空时渲染；`build_journey_data.py` 的 `ACT_META_OVERRIDES["go"]["claim"] = ""`，并重跑 `build_journey_data.py` + `build_db.py`（不变：25 来源 / 36 史料 / 39 要素；账本 18 = 8/6/4）。

### 2. 真实比例小棋枰与人物手臂资产
- `code/build_five_scenes.py: make_go_board_group`：为了让坐姿右臂真正够到 361 点，棋枰缩为真实比例——棋心 (4.6, 0.7)，网格 **0.432 m 见方（格距 0.024 m）**；石台 `x ±0.64, z ±0.35, y 0–0.22`，桌身 `±0.29, 0.22–0.545`，板面 `±0.26, 0.545–0.60`，网格竹丝 0.60–0.613，九星薄嵌片 0.613–0.619（±0.144）；蒲席北 `z[-0.33,0.31]`、南 `z[1.09,1.73]`、东访客席 `x[5.42,6.42], z[0.20,1.20]`；地面装饰棋罐白 `(4.06,0,-0.34)`、黑 `(5.17,0,1.45)`。重跑：`luoyi_five_scenes.glb` 185 KB / 21 节点、`river_scene.glb` 152 KB、`gate_scene.glb` 109 KB、`wilds_scene.glb` 105 KB，16 个 `.bbmodel` 重新保存。
- `code/build_blockbench.py`：手臂改为两段——`arm_L/R`（肩→肘）下挂 `forearm_L/R`（肘→手）；袖子上袖/下袖（x 4.35–7.1u、z ±1.75u）、肘盖（4.5–6.95u、±1.65u）、袖口（4.2–7.25u、±1.95u）、手（4.75–6.85u、±1.05u）全部收窄；竹简卷 `{group}_scroll` 从 `arm_R` 改挂到 `forearm_R`（`char_laozi_scroll`，只在 go 幕隐藏）；`export_compound_to_glb` 用递归 `add_child_nodes` 导出前臂与卷轴子节点。在坐姿下肘在肩下 5.8u = 0.3625 m（肘 y=16.2u），前臂长 0.41575 m。
- `code/journey.py`：`GO_SEATS` → 老聃 `(4.6, 0.06, 0.0)` yaw 0、孔丘 `(4.6, 0.06, 1.4)` yaw π；`STAGE_INIT["go"]` 老聃 `[3.05,0,0] yaw π/2`、孔丘 `[6.2,0,2.75] yaw −2.2`；节拍 `PLACE_GESTURE_DUR=1.45`、`CAPTURE_EXTRA_DUR=1.10`、`REACT_GESTURE_DELAY=0.80`、`REACT_SPEAK_DUR=0.95`、`REACT_NOD_DUR=0.55`；`_replay_to` 记录 `captured_idx`。
- `code/blender_five_scenes.py`：go `overrides` 改 `(4.6,0.06,0.0)` / `(4.6,0.06,1.4)`、隐藏 `char_laozi_scroll`、机位改 overview `g2b(8.8,2.7,2.2)→g2b(4.55,0.9,0.68)` 32 mm、closeup `g2b(6.9,2.0,0.72)→g2b(4.6,0.72,0.7)` 36 mm、光照微调并重渲。
- `web/app.js`：`GO3D = {x0:4.384, z0:0.484, step:0.024, n:19, surfaceY:0.6205, stoneR:0.0115, stoneHalfY:0.010, restY:0.6305, topY:0.6405}`；棋子 `SphereGeometry(0.0115,10,6)`；相机 `ACT_CONFIGS.go` 改为东席小范围 `bounds {minX:6.15,maxX:7.05,minZ:0.15,maxZ:1.25}`、start `(6.95,0.7,yaw π/2,pitch −0.40)`，views 对坐手谈 `(6.95,0.7,π/2,−0.40)`、俯看 `(6.1,0.7,π/2,−0.72)`、老聃 `(6.5,1.0,1.15,−0.18)`、孔丘 `(6.5,0.42,1.98,−0.18)`；锚点 `char_laozi [4.6,2.35,0.0]`、`char_confucius [4.6,2.35,1.4]`；`ACT_TEXT.go.claim=''`，`design` 文案改为“白子由老聃、黑子由孔丘探身亲手落到盘上，提子时由落子者亲手把被提之子提起”。

### 3. 两段手臂 IK 与“手落到点”
- `ARM = {L1:0.3625, L2:0.41575, sx:−0.325, sy:0.6875, hx:−0.0375, hy:−0.41575}`；`ARM_R_CFG={sx:−0.325,hx:−0.0375}`、`ARM_L_CFG={sx:0.325,hx:0.0375}`；`WAIST_LOCAL=(0,0.6875,0)`，肩点 = 躯干欧拉 (θ, ψ, ρ, XYZ) 旋转 `(sx,sy,0)` 再加腰位。
- 静坐姿态由 IK 反推：`LAP_RIGHT=(−0.28,0.76,0.20)`、`LAP_LEFT=(0.28,0.76,0.20)`、`POLE_R=[−0.45,1.0,−0.1]`、`POLE_L=[0.45,1.0,−0.1]`、`REST_POSE={theta:0.07,rho:0,psi:0,pole:POLE_R}`；用 `solveArmIKLocal` 求膝上解，得 `REST_ARM_Q / REST_FORE_R_Q / REST_ARM_L_Q / REST_FORE_L_Q / REST_HAND_LOCAL`，并把四元数转成欧拉写入 `REST_SIT`。此前手写欧拉静止姿态与 IK 解不一致，起手/收手时会突然甩袖，已改。
- `solveTorsoForElbow(ex,ey,ez)`：网格 θ∈[−0.3,0.65]、ρ/ψ∈±0.45 + 坐标下降，使肩到肘 = L1 且姿态代价最小；`solveReachPose(lx,lz,handYLocal)`：对 β∈{0.05,0.14,0.24,0.34,0.42} 取肘在 `H − L2 sinβ·û + L2 cosβ·↑` 的躯干解并选总代价最小，返回 `{theta,rho,psi,pole,beta}`；`solveArmIKLocal(pose,target,out,arm)` 对 `hx` 侧偏迭代 5 次补偿，输出 `q1/q2/err/gap/hand`。43 手接触帧静态校验：接触可达、误差 0、前臂倾角 0–1°（`artifacts/analyze_plans.mjs`）。
- `makePlacePlan / samplePlace`：手目标从 `REST_HAND_LOCAL` 出发，经路点 `upR = (lerp(rest.x, Ph.x, 0.45), HAND_HOVER_Y−0.04−rootY, REST_HAND_LOCAL.z+0.01)`；段表（秒）`reachUp 0.20 → reachFwd 0.28 → descend 0.22 → hold 0.10(release 中点) → lift 0.22 → [每提子: capMove 0.24 → capDesc 0.12 → capHold 0.08(grab 中点) → capCarry 0.30 → capLower 0.12 → capDrop 0.10(deposit 中点) → capLift 0.14] → retBack 0.24 → retDown 0.19`，总长 1.45 + 1.10×提子数；每段用 `smooth01` 插值手目标与躯干姿态（`theta/rho/psi/pole`），`ev.release/grab[]/deposit[]` 随 `dur` 缩放。
- **“手放到点”的关键教训**：第一轮把 `upR` 放在 z=0.24 时，收手最后 0.19 s 手从 `upR` 垂到膝上，手指/袖口在桌沿前下方扫进棋盘边（`forearm_R` 最差 −0.23 m）。把 `upR.z` 改到膝正上方 `REST_HAND_LOCAL.z+0.01=0.21`，收手先回到膝上方再垂直落膝，手臂完全不碰桌沿。
- **末段混合 bug**：`updateRigs` 末 0.22 s 把右臂 slerp 回静止四元数时，前臂误用了 `Q_IDENTITY`（旧单段手臂时代遗留），而新静止前臂 IK 解不是单位四元数——导致收手最后 0.2 s 前臂被拉直、袖口下压（`forearm_R` 最差 −0.13 m）。改为 `REST_FORE_R_Q` 后消失。
- **持子高度与相邻棋子**：掌根/手部网格最低点约在手心下方 7 cm；`HAND_UNDER=0.052` 时接触帧手掌后缘压到相邻棋子顶（最深 −2.7 cm，`forearm_R` 对 `top=0.6405`）。把 `HAND_UNDER` 提到 **0.090**（`HAND_CONTACT_Y=restY+0.090=0.7205`，`HAND_HOVER_Y=0.8905`，`PILE_HAND_Y=0.22+0.010+0.090`；持子位置 = 手心 − `HAND_UNDER` 仍落在 0.6305）后，手掌最低点高于相邻棋子顶，持子仍贴盘面。
- **左臂**：落子时左臂同样用 IK 把左手固定在膝上（随手躯干 θ/ρ/ψ 变化），首 0.16 s / 末 0.22 s 分别与起始/静止左臂四元数 slerp；空闲坐姿 `bow` 改成躯干前倾 + 手臂只略收，`still` 也保持手在膝上，`forearm_L/R` 的欧拉通道在非落子时按 `REST_SIT` 平滑（含 x/y/z），避免与两段前臂静止姿态不一致。
- **左袖碰桌沿**：保持左手在原 `LAP_LEFT z=0.20` 时，孔丘某些右臂前伸姿态下左袖会探到近侧桌沿以下（`forearm_L` 最差 −0.08 m，如第 12 手 idx 267）。新增 `LAP_LEFT_PLACE=(0.28,0.76,0.14)`：落子期间左手比静止时靠身体 6 cm，袖口/手指不再越过桌沿；静止时仍用 `LAP_LEFT`。静态 43 手全部检查：所有部位对台座/桌身/板面最小间隙为正（`forearm_R` 最差 +4.45 cm，`forearm_L` ≥ +39 cm），IK gap ≤ 0.0003 m、err 0。
- **持子与释放**：`beginPlace` 捕获 `startArmQ/startForeQ/startArmLQ/startForeLQ`、建新子网格并 `g.held={mesh,kind:'place'}`、清旧金环；`updatePlaceGesture` 到 `release` 把子写入 `goFx.stones`、移动金环、脉冲、清 pending；`grab` 时从 `stones` 取出被提之子（`kind:'prisoner'`）；`deposit` 时放到 `prisonerSlot(capturer, slotIndex)` 并入 `goFx.prisoners[color]`。`updateRigs` 持子位置 = 右臂 FK 手心下 `HAND_UNDER`；手势结束帧强制四元数回到四个静止解。

### 4. 提子拿起、提子堆与对账
- `goFx.prisoners = {white:[], black:[]}`（按**提子方**分：白堆西侧 `x 4.09,z 0.44,dz 0.026` 收黑子；黑堆东侧 `x 5.11,z 0.96,dz −0.026` 收白子，2 列 × N 行，y=0.22+0.010）；`prisonerSlot(capturer,n)` 计算槽位。
- `pendingPlaceSet(extraIdx)` 改为返回 `{place, hold}`：`place`=最新 pending+各 rig 正在执行/队列 place.idx；`hold`=已排队/在手但尚未 `grabbed` 的 captured 点。**踩坑**：`syncGoBoard` 曾把“权威盘面已无此子”的 captured 点当成消失的子直接删掉，导致轮到拿时盘上已没有可拿的提子，`grab/deposit` 不触发；改为 `hold` 集合后，提子从落子（第 36 手）松手到拿起前都保留在 3D 盘上，`stones` 在 `place.has(idx) || (!board[idx] && !hold.has(idx))` 时才删，添加时跳过 `place/hold`。
- `applyPayload` 从 `payload.result.stage` 的 place 命令收集 `idx/captured/color` 作 `extraSkip/extraPend` 传给 `syncGoBoard`，并用 `state.go.captures_white/captures_black` 调 `syncPrisoners(extraPend)` 对账；`go_prev / go_restart` 条件不变（`ok!==false && go_summary && 无 place`）时 `cancelGoPlacements()` 清排队 place、当前手势（含 `g.held` 网格）、pending 与 lastRing，再按权威盘面重摆；`goFx.events` 保留 `sync/begin/release/grab/deposit/cancel` 调试事件。
- 结果：自动打满 43 手的逐帧采样里 `eventCounts = {sync:1, begin:43, release:43, grab:1, deposit:1}`；终态 `board 46 / 3D stones 46 / prisoners {white:0, black:1} / captures {white:0, black:1} / lastRing 279`。

### 5. 实测、走查与真实调用（六续）
- **逐帧防穿模（无头 SwiftShader，8012 无 Key 服务器，`artifacts/check_go_clearance.mjs`）**：自动打满 43 手（含第 36 手提子全过程），**1296 帧，0 次负间隙**（`worstCount 0`）；`maxGap 0.00017 m`、`maxErr 0`（最大发生在第 36 手 idx 79 接触/提子段）、`gapAt {t:1.67, idx:79, side:0.144, fwd:0.82, beta:0.42}`。最小间隙：孔丘 `forearm_R` 距相邻棋子顶 **+1.10 cm**（y 0.652 vs top 0.641，x 4.444,z 0.677）、老聃 `forearm_R` 距棋子顶 +1.67 cm、两人下裳距蒲席 +1.87 cm、`forearm_L` +20.0 cm、`arm_R` +20.0 cm（孔丘）/ +26.5 cm（老聃）、头 +30 cm、躯干 +24 cm。终态：`finalCursor 43, boardStones 46, stones3d 46, prisoners {white:0, black:1}, captures {black:1, white:0}, lastRing 279`，事件计数 `{sync:1, begin:43, release:43, grab:1, deposit:1}`。图例：对两人物 `arm_R/forearm_R/arm_L/forearm_L/torso/head/legs` 全部网格顶点，按 (x,z) 取台座（0.22）、桌身沿（0.545）、板面/网格/星位/盘上棋子（0.60–0.6405，含当前 `goFx.stones` 与提子堆）最高面求高度间隙；蒲席（0.06）另查下裳。
- **静态 IK 校验（`artifacts/static_clearance.mjs`）**：43 手 0.02 s 步长，四段手臂/躯干/头对台座/桌身/板面最小间隙 +4.45 cm（孔丘 `forearm_R` 在提子堆放下时），`maxGap 0.00029 m`、`maxErr 0`。43 手接触帧前臂倾角 0–1°。
- **Blender 重渲**：`blender_five_scenes.py` 108.3 s，10 图 + 5 `.blend` 更新；`blender_five_07/08_go_*.png` 已人工查看：小棋枰（19 路网格与九星）、新座位（0.0/1.4，站姿对照）、无卷轴老聃与新机位，均正常。
- **零成本走查（`code/capture_journey.mjs`，8012，外加标签隐藏小改后复跑）**：146.8 s，23 张截图重拍；`FINAL TALLY {"evidenced":8,"inferred":6,"invented":4,"total":18}`、`complete=true`、`go moves=43`；`FINAL STAGE go` 老聃 `[4.6,0.06,0] yaw 0 pose sitting`、孔丘 `[4.6,0.06,1.4] yaw π pose sitting`；`CONSOLE/PAGE ERRORS: 0`，`EXPECTED NO-KEY 503 RESPONSES: 1`。`act4_go_moves.png` 为第 12 手黑（2,15，idx 267）落子手势 `t≥0.60` 手向盘面下放途中；截图前发现“十九道棋枰（对弈）”悬浮标签正好挡在手与盘之间，故在 `updateLabels` 里于任一人物处于 `place` 手势时隐藏该标签，重跑后截图无遮挡。最新一轮零成本走查（对弈口径）：23 张截图重拍，`act4_go_seated.png` 标题“庭院弈棋 · 对弈”、进度“对弈 0 / 43 手”；`act4_go_finished.png` 可见 3D 46 子、石台东侧黑提子堆 1 子与右侧统计“对弈 43/43 手、黑 23 子、白 23 子、黑提白 1、白提黑 0、对弈已毕”；claim 段为空，0 页面错误。
- **控制测试（`artifacts/test_go_controls.mjs`）**：0 错误。`start` 盘面 4 / 3D 4 / 提子堆 0；4 连点（90 ms 间隔）后 `cursor 4`、盘面 8、3D 4、`pending 154`、有排队 place；点 `go_prev` +0.5 s 后 `cursor 3`、盘面 7、3D 7、`pending null`、`lastRing 251`（place 队列已清）；+3 s 仍 7（无幽灵）；`go_restart` 后 `cursor 0 / 4 / 4 / 0`；`go_next` +2.2 s 后 `cursor 1 / 5 / 5 / 0 / lastRing 249`。提子回退专项（`artifacts/test_capture_prev.mjs`，87.8 s，0 错误）：自动落子到第 36 手后暂停并等队列播完 → `cursor 36, boardStones 39, stones3d 39, has78 false, has79 true, captures {black:1,white:0}, prisoners {black:1,white:0}, lastRing 79, busy false`；点 `go_prev` 回退到 35 并等空闲 → `cursor 35, board 39, 3D 39, has78 true, has79 false, captures 0/0, prisoners 0/0, lastRing 39`（被提白子回到盘上、提子堆清空）；再 `go_next` 到 36 → 恢复 `has78 false/has79 true/prisoners black 1/lastRing 79`；`go_restart` → `cursor 0, 4/4, prisoners 0/0, lastRing −1, busy false`。
- **真实 DeepSeek 复拍**：六续阶段曾复拍 3 次（共 10,964 tokens / $0.001416，累计到 95 次）；随后第四幕统一为对弈口径并做了最新一轮复拍，结果与累计见文首“2026-12-28（最新）”记录。
- **离线校验**：`python -X utf8 code/verify_sim.py` 8 组全 PASS；`node --check web/app.js` 通过。

### 6. 诚实边界与遗留
- 人物是低模方块 + **两段刚体手臂（上臂、前臂）**，无腕、无手指关节、无袖摆/布料物理；落子与提子是 2 骨解析 IK 把手/前臂带到点上方并垂直下放/拿起，不是物理抓握；可覆盖 361 点是因为棋枰按真实比例缩到 0.432 m 网格并把座位收近到 0.70 m（不是人物能伸到 1.62 m 大棋盘的远侧）。
- 防穿模是采样帧的顶点—高度几何检查，不是连续碰撞检测或物理引擎；无头 SwiftShader 帧率低且 `dt≤0.05`，自动走完 43 手耗时被拉长（真实 GPU 60 fps 无此问题）；在极慢机器上队列可能让 3D 与 2D 盘短暂不同步，暂停/放慢即可。
- 第四幕在模拟中呈现为老聃（白）与孔丘（黑）的对弈：19 路盘制、材质与棋风为推，具体对局进程与落子/提子交互为设，不声称史料记载了这盘棋；“提子堆”放在石台两侧是按小型对坐棋枰做的设计，不是考古复原。
- 早期单刚体手臂、悬停飞子、大棋枰与旧座位等做法均已被本轮取代；相关历史文字不再保留。

---

## 2026-12-28 早期改版纪要（单刚体手臂 → 两段手臂 IK，过程留档）

- 第四幕经历了两轮主要改版：先建立固定 43 手进程、19 路棋规与轻量落子手势；后因手臂够不到大棋枰、手没有真正落到点，改为真实比例小棋枰（网格 0.432 m）、两段手臂 2 骨 IK、手落到点与亲手提子，并把提子堆放到石台两侧。
- 这些改版的现行为、几何与实测以文首“最新”和“六续”两节、`README.md` 与 `design_doc.md` 为准；早期的飞石、单刚体手臂、大棋枰、旧座位与 17 路邻居误算等做法均不再使用。

---

## 2026-12-27（三续）— 围棋 AI 升级：“不争·精进”

### 1. 动因与现状
- 用户：“围棋对弈的水平能否再提高些。”
- 旧 `choose_move_basic`（原 `choose_laozi_move`）：`2.2×己方气 − 4.0×提子数 − 1.3×相邻黑子数 − 0.02×距中心 + 0.35×静着`。单测发现：己方两子被打吃时它走天元 144 不救；黑两子被打吃时它走 75 不提（提子被 −4/子 罚）；不识别己眼；不做对手应手预判。

### 2. 新评估器（`code/go_engine.py`）
- `_evaluate_move`：在精确 `try_move` 上综合 提子（+11×子数+3）、救气（+16+7×被救子数）、禁自紧气（−26−2.2×大小；气=2 大块再 −0.7−0.45×(size−2)）、己方气（min(气,5)×(1.05+0.13×大小)）、安全打吃（+2.4×min(大小,8)+2；压大块到 2 气 +0.6）、连接（≥2 己块 +2.5+1.6×弱块数；接应弱棋 +2.0；断点 +2.2；竹节 +1.2）、不填己眼（−15）、线与开局（一线 −3.2/二线 −1.0/三线 +1.5/四线 +2.0/五线 +0.7；开局≤14 子三·四线 +0.8、星位 +1.5、小目 +1.0、天元 +0.6）、拆边（2 格 +0.55/子、3 格 +0.38/子）、不争克制（紧邻对方 −0.85/子，己方有接应或气≥4 减半；非开局贴健康己块 −1.0；孤军深入 −2.6）、造劫 −1.5。
- `_worst_reply_penalty`：一手预判——对静态前 10 + 至多 6 个战术候选，模拟对手下一手，能提我方棋块按 10.5×子数+2.5（造劫 ×0.5），能把我方 ≥2 子块打成 1 气按 1.15×大小；提子类候选不被“同数回提”误罚。
- `choose_move(board, color, ko, n, level)`：`level="strong"` 默认、`"basic"` 旧启发式；`choose_laozi_move` 保持兼容并新增 `level` 参数。`score_area` 供基准计分。
- 修复过程：`_adjacent_groups` 返回 `(black, white)` 二元组而评估器一度按颜色下标取用导致 `IndexError`，改为按 `color` 解包；自构“白单子被打吃”测试时曾把四邻全放黑子造成无气非法局面，改为三黑留一气（124）后精进正确走出 124。

### 3. 集成
- `journey._fresh_go()` 增 `"level": "strong"`；`_go_move` 将 `level` 传入 `choose_laozi_move`；动作 `set_go_level`（仅第 4 幕；合法值 strong/basic；否则拒绝）；快照 `state.go.level`。
- `web/app.js` 对弈页新增「老聃棋力：精进（新·默认）/ 初学（旧）」按钮与评估说明；侧栏委托把 `data-level` 并入动作；`ACT_TEXT.go.design` 与占位提示更新；对弈论道的 `state_note` 写明“精进评估/初学旧启发式”。
- `verify_sim.verify_go` 增战术单测（空盘首手星位；救气 107；提子 107；不填眼 144；逃孤子 124；初学对照不走 107），`verify_facing` 增档位切换（默认 strong → basic → strong、非法档位拒绝、切 basic 仍能合法应手）。
- `code/bench_go.py` + `research/notes/go_ai_benchmark.md`：精进 vs 初学 6 局确定性对弈，**6 胜 0 负**（A1 69:207、A2 10:184、A3 45:218、A4 10:184 精进执白；B1 184:7、B2 156:39 精进执黑），平均差距约 159 目；每局约 400 手、22–29 s；精进每手平均 96–125 ms，开局 18–22 ms。
- 真实 LLM 调用：本次 AI 升级为纯本地计算，不产生任何 API 调用；日志在开发验证阶段为 40 次 / 120,971 tokens / $0.018640，其后浏览器端实际使用自动对话再产生 20 次，最终累计 60 次 / 187,360 tokens / $0.028949（`speak` 48、`walk` 8、`remain_silent` 1；越界 0、屏蔽 0）。
- 自动走查（`JOURNEY_IGNORE_DOTENV=1`）重跑：23 张截图、账本 8/6/4=18、0 页面错误、1 次预期 503；`act4_go_seated.png` 等已含棋力切换 UI。`verify_sim.py` 8 组全部 PASS。

### 4. 诚实边界
- 纯启发式 + 一手战术预判，非 MCTS/神经网络；对会基本布局的人类仍偏弱（死活、征子、复杂对杀、官子精确计算与劫争未建模）。
- 基准只对旧启发式 6 局、中国式面积分、无贴目、下到无合法点为止；说明的是相对旧版在提子/救气/不填眼/大场上的实质改进，不是绝对棋力认证。
- 权重为手调设计值（设）；精进档仍保留“少接触、不贪小利、不主动启战”的不争偏好，只是不再以不救棋/不提子为代价。

---

## 2026-12-27（再续）— “下棋、对话、作揖时要面对面”

### 1. 用户要求与现状问题
- 用户：“人物下棋、对话、作揖时要面对面。”
- 现状：对弈时老聃坐北朝南、孔丘坐东朝西（各朝棋枰），二人并非正对，且从南侧相机看孔丘只给侧/背；对话/作揖虽有一次性 yaw，但自动对话、手动提问、河边论道后并不随说话对象转身；孔丘在野地观景时被问也不转回来。

### 2. 座位与相机重排（对弈）
- `GO_SEATS` 改为正对：老聃 `[4.6, 0.06, −0.78]` yaw 0（北席朝南）；孔丘 `[4.6, 0.06, 2.18]` yaw π（南席朝北）；同一 x、分居棋枰（z −0.02…1.42）两侧 0.76 m，隔着棋枰面对面。两席均在原蒲席范围内（北席 −1.65…−0.65、南席 2.05…3.05）。
- `STAGE_INIT["go"]` 入场起点：老聃 `(3.05, 0, −0.78)` yaw π/2（向东走到北席）；孔丘 `(6.35, 0, 3.9)` yaw −2.2（斜向西南走到南席，路线在棋枰南侧之外）。
- 第一人称相机改到东席观弈：初始 `(8.05, 0.7)` 朝西（yaw π/2，pitch −0.20），站在礼院东侧台基上（`groundY(x)=0.5 if x>7.1`，眼高 2.12 m，距棋枰 3.45 m）；边界 `x∈[7.25,8.75], z∈[−0.6,2.0]`；视角预设：「对坐手谈」「俯看十七道」「老聃（北席）」「孔丘（南席）」。第一次尝试把相机放在 `x=7.35` 的地面，预览截图显示棋枰与二人过近且被裁切，遂移到台基上并后撤，重拍 `act4_go_seated.png` / `act4_go_moves.png` 后二人上半身与棋枰完整、隔枰相对，老聃探袖落子（红袖缘）清楚可见。
- 文案与叙事同步：老聃北席执白；孔丘南席与南宫敬叔同执黑；南宫敬叔在东席观弈、落黑子并发问（右侧棋盘仍是权威落子 UI）。`_go_move` 首手评语由“孔子观弈曰”改“孔子落子曰”；`obj_go_board` 铭牌锚点移到枰东沿 `[5.6, 0.9, 0.7]`；页面标签“孔丘（南席）/老聃（北席）”跟随 rig。
- Blender：`blender_five_scenes.py` 对弈幕 overrides 同步为正对站位（站姿），两个机位改为东侧/东南侧的 `g2b(9.6,3.0,2.6)→(4.55,1.0,0.65) lens 28` 与 `g2b(7.6,2.3,0.72)→(4.6,0.9,0.62) lens 34`；重渲 10 图（约 104 s）。`blender_five_07_go_courtyard_overview.png` 可见孔丘与老聃隔着棋枰相对而立。

### 3. 对话/作揖时的面对面规则（`journey._face_cmd / _visitor_point / _dialogue_stage`）
- 新增 `VISITOR_ANCHORS`：各幕第一人称来客锚点（gate 0.4/17.0；wilds 0.0/16.5；archive 0.35/−4.0；go 8.05/0.7；river 0.0/12.0）。
- `_face_cmd(stage_key, actor, tx, tz, min_delta=0.03)`：算出朝向目标点的 yaw，若已有朝向差 < 0.03 rad 则省略命令，否则 `_stage_face` 更新 `stage[actor].yaw` 并返回 `{op:"face", yaw}`（前端 `startRigTurn` 0.48 s 最短角平滑转身）。
- `_dialogue_stage(agent_id, mode, action, walk_target)`：
  - auto + `walk`：按 `AUTO_WALK_TARGETS` 生成 `walk`（终点 yaw 朝向目的地）；来不及/目标不合法降级 `speak`。
  - 对弈幕（go）：不发 `face`/`walk`，只发手势——落子/说话/作揖/默然全程坐席并保持二人正对（`speak` / `bow` / `still` 坐姿混合）。
  - 两人在场（archive、river）auto：说话者转向另一人、另一人同时转向说话者；再附加手势。
  - 两人在场而玩家手动发问：被问者转向来客锚点，同伴转向说话者；再附加手势（`speak/bow/still`）。
  - 只有一位在场者（gate、wilds）：转向来客锚点；再附加手势。
  - 第 3 幕老聃若在简架前（默然后）被玩家发言：先走回案后（walk），再转向来客，再发言。
- 脚本化动作同步：`_ask_slip` 中老聃先转向来客再答；孔丘侍立 yaw 直接用目标点 `(1.9, −8.2) → 老聃` 计算（-1.924 rad），首次作揖面向老聃，后续颔首前也确保面向老聃。`_choose_saying` 二人走到水边的 yaw 由 `yaw_to(终点, 来客锚点)` 计算（老聃 0.165、孔丘 −0.184），不再用近似常数。`_go_finish` 与 `_finish_journey` 保持 `face 对方 → bow`。
- 唯一有意例外：`_ask_silence`（请老聃默然）时老聃转身背对走到简架（礼有不应）；玩家再次请问/发言/自由对话时会先走回案后并转回面向来客。

### 4. 验证与真实复拍
- `verify_sim.py` 新增第 8 组 `verify_facing()`（全部 PASS）：对弈两席同 x、yaw 差 π、互为 `yaw_to`；入席后落子/发言/作揖/默然不改朝向不离席；第 3/5 幕自动对话双方转向彼此；手动发问者转向来客、同伴转向说话者；作揖前先面向对象；第 2 幕观景回身；默然后走回案后并面向来客。全部 8 组 PASS。
- `capture_journey.mjs`（`JOURNEY_IGNORE_DOTENV=1`，零成本）重跑：23 张 + 0 页面错误、1 次预期 503，账本 8/6/4=18；`act4_go_seated.png`、`act4_go_moves.png`、`act4_go_finished.png` 已换为东席视角新画面。
- 真实 Key 复拍（端口 8013，3 次调用）：`act4_go_seated.png` 与 `ui_go_philosophy_real.png`、`ui_go_auto_dialogue_real.png` 更新；seated rigs 实测 `laozi yaw 0.000, confucius yaw −3.142, sit 1`，手动 reply 与两轮自动对话后 rig 朝向与坐姿均未变，仍隔枰正对。新答话：老聃“水行于地，遇石则绕，非不能争，争则浊而失其清。此局四子未接，吾守其雌，留余以待；争在气外，不在子间。”；自动两轮老聃“君言‘游于艺’，艺者，迹也……水绕石而行，终归大海。”→ 孔丘“先生言水绕石，善矣。然水不争而能穿石，其势在积……势成则争，争亦揖让，如射者升阶而饮，非为胜人，为反己也。”
- 最终真实调用累计 **40 次 / 120,971 tokens / $0.018640**（第一轮 11 次 $0.004972；后续 29 次 $0.013668；对弈幕 14 次；`speak` 32、`walk` 6、`remain_silent` 1；越界拦截 0、屏蔽史料 0）；其后浏览器端实际使用自动对话/自由演算再产生 20 次（66,389 tokens，$0.010309），**最终累计 60 次 / 187,360 tokens / $0.028949**。
- 文档同步：README、design_doc、generation_log、questions、code/README 均已加入“面对面”规则与新坐标/新计数。

---

## 2026-12-27（续）— 人物走动、坐下对弈、自动对话与“弈中论道”

### 1. 用户追加要求
- 第一次：Key 已输入，如何启用 → 发现用户把 Key 填进了 `.env.example` 而服务器只读 `.env`，遂把 Key 移到 `five-scenes-sim\.env`、还原 `.env.example` 为空白模板、重启服务器并在界面确认“DeepSeek 已配置”。
- 第二次：“再修改一下，使人物可以走动、坐下对弈，并可以自动生成对话，参照 week-08 的项目。”
- 第三次：“对弈的过程中可以交谈围棋的哲理（根据他们本人的思想）。”

### 2. 舞台调度（`journey.py`）
- 新增 `STAGE_INIT`（五幕各角色初值 `{pos, yaw, pose}`）、`GO_SEATS`（老聃北席 [4.6,0.06,-1.15] yaw 0；孔丘东席 [6.35,0.06,0.7] yaw −π/2）、`AUTO_WALK_TARGETS`（城门/野地/守藏室/河边各 3–6 个安全落点；对弈幕为空，入席不可走）、`self.stage` 状态与 `snapshot().stage`。
- 舞台命令构造器：`_stage_walk`（直线段 path、终点 yaw、`pose_after`、speed）、`_stage_face`、`_stage_gesture`（bow/speak/nod/place/inspect/still）、`_stage_stand_up`、`_yaw_to`。
- 各动作附带 `stage` 命令：
  - `_pack`：车→竖子走到 (−3.0,9.8) 面向车马探看；马→走到 (−2.5,6.9)；竖子→竖子回 (−1.3,10.6) 作揖、孔丘走到 (0.9,9.3) 颔首。
  - `_visit_stop`：孔丘走到社树/乡校/野渡观景点，`pose_after="inspecting"`。
  - `_ask_slip`：首次问礼孔丘走到案侧 (1.9,−8.2) 作揖；老聃若在简架前先走回案后；老聃发言手势。`_ask_silence`：老聃转身走到简架前 (0,−9.85) yaw π，默然手势；孔丘颔首。
  - `on_scene_shown(4)` 幂等：未入席者走到蒲席并 `pose_after="sitting"`；重复调用不重播。
  - `_go_move`：老聃 `place`（带落点 idx）、孔丘首手/提子 `speak` 否则 `nod`；两人保持坐姿。
  - `_go_finish`：两人 `stand → face 对方 → bow`。
  - `_choose_saying`：老聃走到 (−1.0,6.0) yaw 0.25、孔丘走到 (1.1,6.1) yaw −0.15，各自发言。`_finish_journey`：二人转向彼此作揖。
- 发现并修复：入席起点初版把孔丘放 (6.35,2.5) 离相机太近挡画面 → 改从东南 (7.45,3.6) 斜向入场；`obj_go_board` 铭牌原在枰心 y=1.55，老聃坐下后正好挡脸 → 下移到枰南沿 [4.6,0.95,1.6]；人物铭牌改为每帧跟随 rig；守藏室孔丘侍立点由 (1.25,−8.05) 右移到 (1.9,−8.2) 不再遮老聃。还发现 `updateRigs` 一度在行走中也用 baseY 覆写根节点 y、抵消路径 y 插值，改为仅非行走时应用。

### 3. 前端骨架与坐姿（`web/app.js`）
- 复用 Week 8 的关节驱动方式：`setupCharacterRigs()` 取 `char_<id>` 与其 `_legs/_torso/_head/_arm_L/_arm_R`；`charRigs` 保存队列 `queue`、`walking`、`turn`、`sitBlend/sitTarget`、`gesture`、`persistentPose`、`baseY`。
- `applyStageSnapshot(key)`：加载场景后按 `state.stage[key]` 瞬时复原（清队列、设位置/朝向/坐姿融合）。
- `applyStage(commands)`：逐人入队；`updateRigs(dt,time)` 串行执行：walk（起步前若坐着先站起）、sit、stand、face（最短角转身 0.48 s）、gesture；行走到达后设置 `baseY`、`sitTarget` 或 `persistentPose`。
- 姿态：行走摆臂（sin(phase)×0.55）与躯干摆动、跽坐融合（根下降 0.38×f、legs.scale.y=1−0.58f、躯干 +0.09 rad、双臂收拢）、作揖（torso 0.62/臂 −0.95/臂 Z ∓0.32，正弦包络）、发言（躯干/头/手臂小幅摆动）、颔首、探看、默然、**探袖落子**（坐姿右臂 −0.38→−1.26 rad、躯干前倾 0.24、头微低）、坐姿发言/颔首/作揖单独混合。
- 修复：`renderTalkTab` 末尾未调用 `updateAutoModeUI`，暂停时状态栏空白 → 补上；消息标签里 `walk` 与 `自动·走动` 重复 → 去掉重复角标；对弈棋盘锚点、`overrides` 清空（由舞台接管）。

### 4. 自动对话（`agents.py` + `journey.py` + `app.js`）
- `call_scene_dialogue` 增参 `allowed_actions / walk_targets`；auto 提示词动态列可选动作与 `walk_to` 地点编号，返回 `walk_to` 并校验合法性；`journey.say(mode="auto")` 把选择翻译为舞台命令并记入对话（`auto:true, walk_target`）与日志；入席对弈时允许动作只有 `speak|bow|remain_silent`。
- 前端 `autoMode` 循环参照 Week 8 `freeMode`：4.2 s 间隔，按在场者列表轮流 `/api/dialogue/auto`；`#btn-auto-mode`（自由对话页）、`#btn-go-auto`（对弈页“自动论道”）、`#btn-world-auto`（礼院纪事页）；状态栏显示进行中/已自动 N 步/下一位/倒计时；无 Key 只提示并停止；重置时停止。`JOURNEY_IGNORE_DOTENV=1` 钩子让自动走查可零成本验证无 Key 路径。
- 真实观察：第 1 幕自动对话先后两次选择 `walk` → `gate_by_carriage`（“车马既备，吾当亲视舆轮，而后启程”），前端孔丘走到车马旁；第 5 幕与第 3 幕曾自主 `remain_silent`。

### 5. 对弈论道（“围棋的哲理，根据他们本人的思想”）
- `_dialogue_context` 对弈幕重写：手数、黑白子、双方提子、最近 6 手坐标、最近 3 条弈语（**去掉书名后缀**，避免提示词带出《论语》《道德经》导致越界）、坐席与思想提示（孔：其争也君子/游于艺/博弈犹贤；老：不争/上善若水/柔弱胜刚强/知雄守雌/守中）；`present` 明确“南宫敬叔（第一人称·执黑）”“老聃（北席·执白）”“孔丘（东席·坐观）”。
- `call_scene_dialogue` 在 act_id=go 时追加“对弈论道”system 规则；禁用词表新增 围棋、棋经、棋谱、十诀、烂柯、九品、当湖、施襄夏、范西屏、黄龙士、吴清源、本因坊；提示词要求称“弈”。
- 前端对弈页新增“弈中论道”区：4 个话题按钮（`data-ask-agent` + `data-prompt`，点击切到自由对话并预填）+ 自动论道按钮。
- 真实输出（4 手后问老聃/孔丘）：老聃“子见白子四手，皆落于下，不触不逼，非不能争也。水善利万物而不争，处众人之所恶。弈中不争者，留余气、守其雌，使黑子自争耳。”；孔丘“弈亦有争，如射有鹄。争其当争，让其所当让；落子有节，胜而不骄，败而不怨，斯为君子之争。”；自动两轮：老聃“四手皆散，未成势。水不争先，故能成其深；子之黑子贴我，我且退一步，看它自聚。”→ 孔丘“先生退一步而气自厚，此水之德也。然弈有争，争而揖让，犹射之升饮，其争也君子。敬叔贴子，亦须自反。”检索稳定命中 PAS-29/31/21/32。

### 6. 资产、渲染与验证
- `build_five_scenes.py` 给 `go_board` 增加东席蒲席 `go_mat_east`，重导 GLB（`luoyi_five_scenes.glb` 170 KB）并重跑 Blender（首次因并行终端偶发“命令无法识别”，以变量传路径重跑成功，10 图 + 5 `.blend` 更新）。
- `verify_sim.py` 扩为 7 组：新增舞台/自动对话/对弈论道/缺 Key 诚实性检查；安全组改为检查 `.gitignore` 忽略 `.env`、`.env.example` 的 KEY 行为空（因为本机现在有 `.env`）。
- `capture_journey.mjs` 改为按 `llm.configured` 分支：无 Key 时仍验证 503 与自动对话无 Key 提示；配置时跳过付费探测。自动走查在 `JOURNEY_IGNORE_DOTENV=1` 下通过：23 张截图、账本 8/6/4=18、0 页面错误、1 次预期 503。
- 真实 Key 测试共 **33 次调用 / 99,061 tokens / $0.015458**（第一轮 11 次 $0.004972；第二轮 22 次 $0.010486，其中对弈幕 11 次；动作：speak 26、walk 5、remain_silent 1；越界拦截 0、屏蔽史料 0）。真机截图 5 张：`ui_talk_real_llm_gate/river.png`、`ui_auto_dialogue_real_gate.png`、`ui_go_philosophy_real.png`、`ui_go_auto_dialogue_real.png`。
- 自动走查并发教训：一次与 Blender 渲染同时跑 Playwright（SwiftShader），帧率低使 `dt` 被钳制、角色还没走完就截图（孔丘只露半身）；Blender 结束后单独重跑即正常，README 已注明。

---

## 2026-12-27 — 五幕 3D 扩展（Week 8 × Week 9 → 五幕行旅 3D 历史模拟）

### 0. 任务与边界
- 用户要求：按 `projects/week-09` 的计划，把 `projects/week-08` 的“洛邑礼院 3D 自主 Agent 模拟”扩展为**五幕历史模拟**（鲁城门装车 → 宋郑之野观风 → 周守藏室问礼 → 庭院礼弈 → 洛邑河边赠言），**不要动原文件夹**，依旧用 **Blender + Blockbench**；随后补充“**其余三幕也要有自由对话**”，并把新项目放在桌面 `项目` 文件夹。
- 只读核对：week-08 已实现洛邑礼院 3D（9 `.bbmodel` → 131 KB GLB，37 节点；21 要素/28 史料/19 来源）、`world.py` 世界裁判、`agents.py`（DeepSeek）、Blender 4 图；week-09 只有离线 HTML 原型 + 投影片，其设计文档把“五幕接入 3D/Agent 管线与 3D 新场景”列为后续工作；`Final project` 里的 `journey3d.html` 是另一套 64×64 贴图的旧试点且工作区有未提交改动，不能碰。
- 决定：新建自包含项目 `C:\Users\37391\Desktop\项目\five-scenes-sim`，整体复制 week-08（排除 `.env` 与运行日志、`artifacts/logs`），补入 week-09 的 6 个新增原文与 `five_scenes_data.json`；week-08 / week-09 / Final project 全程只读。

### 1. 史料合并与数据库
- 编写 `code/build_journey_data.py`：在 week-08 manifest 上追加 6 条来源（`SRC-LY-09 论语·子罕`、`SRC-LY-17 论语·阳货`、`SRC-ZZ-ZHAO 左传·昭公`、`SRC-ZZ-XIANG25 左传·襄公二十五年`、`SRC-ZZ-ZHAO-17 昭十七节录`、`SRC-HS-030 汉书·艺文志`，含 sha256），新增 PAS-29…PAS-36 八段史料，新增 18 条五幕账本要素（id 与 `five_scenes_data.json` 一致，带 `is_ledger/act/tier_zh/ledger_label/detail/scene_node` 及礼案 `quote/gloss/source_label`、赠言 `sayings` 与犹龙引文）。
- 时代标记：PAS-35《汉书·艺文志》“礼失而求诸野”与 PAS-36《论语·子罕》“逝者如斯”标 `era_accessible_to_agents=0`（与既有 PAS-11《庄子·天运》同列），全库 36 段中 33 段可检索、3 段屏蔽。
- 修改 `code/build_db.py` 读 `journey_data.json`、写 `web/five_scenes.db`：**25 来源 / 36 史料 / 39 要素（据 19 · 推 12 · 设 8）** = week-08 的 21 项（据 11 · 推 6 · 设 4）+ 五幕 18 项（据 8 · 推 6 · 设 4）。

### 2. 规则与后端
- 先写 `code/go_engine.py` 并单测：17×17（289 点）、占点/越界拒绝、角上提子、禁自杀、单子提且己方仅一气时产生 `ko_point`、`choose_laozi_move` 以“重气 +2.2/气、提子 −4.0/子、接触 −1.3/邻、处下 −0.02×距中心、静着奖励 +0.35”确定性评分。空盘首手为天元 144。
- 再写 `code/journey.py`：
  - `Journey` 包装 week-08 `WorldSim`；五幕 `gate / wilds / archive / go / river`；账本 `_ledger_add` 查 `ELEMENTS` 并记 `tier/tier_zh/label/source/act`。
  - 第 1 幕：`pack_item`（三必选 carriage/horses/servant，三可选 slips/xiu/rain），首次装车即入 `gate-kit`（体验清单本身为设），任一必选入 `gate-carriage`，启程时入 `gate-place`；缺必选不可启程。
  - 第 2 幕：`visit_stop` song/zheng/ford；野渡返回 `later_echo=True` 与 `card.later_echo`；离开需三处全停。
  - 第 3 幕：入幕自动入 `archive-place`；`ask_slip` 取原文并自动入 `archive-shelf`（取简即见案架）；四案各自入 `archive-<key>`；`ask_silence` 记录“老聃默然”；至少问一则才能离开。离开时重置 WorldSim 并把 nangong/confucius/laozi 放在 `courtyard`，同时入棋枰三目。
  - 第 4 幕：`go_move` 黑先、服务端裁决、老聃自动应手并记录 `moves` 与 `commentary`（孔老弈语原文出处）；`go_finish` 要求至少一手；`leave_court` 需已收官，进入第 5 幕并入 `river-bank`。
  - 第 5 幕：`choose_saying` 只允许一次（pride/hidden/words），入 `river-words` 与 `river-rite`，返回 `ripple=True` 与“犹龙”引文；`finish_journey` 需已选赠言，置 `complete` 并返回 `summary`。
  - 账本口径实测：最少流程 15 = 据 5 · 推 6 · 设 4；四案全问 18 = 据 8 · 推 6 · 设 4。
  - 初始校验失败一次：我误写“离开宋郑时账本应为 6 条”，实际 `_leave_wilds → on_scene_shown(3)` 已入 `archive-place` 应为 7 条；同时发现旧口径下最少路径只有 13 条（go-style/go-board 依赖点棋枰），遂把 `gate-kit` 改为首次装车即入、`archive-shelf` 取简即入、`go-game/go-style/go-board` 入庭即入、`river-bank` 入河边即入，使 15 条口径与 week-09 计划吻合且可由两条独立路径复现。
- 重写 `code/server.py`：`/api/journey/state`、`/api/journey/action`、`/api/journey/reset`、`/api/dialogue/say`、`/api/dialogue/auto`；保留 `/api/evidence`、`/api/logs`、`/api/agent_step`、`/api/player_action`；静态服务 `/assets/3d/*.glb` 与节点 JSON、`/vendor/*`。默认端口 8010。
- 小坑：`agents.read_call_logs()` 在还没有日志文件时提前返回的字典缺少 `log_file` 键，服务器 `llm_payload()` 取键报 500；补上键后正常。另为避免 PowerShell 后台多次启动遗留旧进程抢占 8010（曾出现旧进程先绑端口导致新服务请求失败），统一按命令行筛选后只留单实例。

### 3. 五幕自由对话（其余三幕也要有）
- 在 `code/agents.py` 新增 `call_scene_dialogue`：与 `call_agent_api` 共用 `provider_status/load_dotenv/retrieve_relevant_memories/estimate_cost_usd/extract_json_object/append_call_log` 与成本口径；按幕构造局部感知（幕、地点、环境、在场者、机制状态、最近对话/事件）；`mode=reply` 回玩家话，`mode=auto` 由模型选择 `speak|bow|remain_silent`；输出 JSON；system prompt 明令不得后世书名/朝代/现代元语言/后世凝练语（如“逝者如斯”“礼失而求诸野”）；答话返回后再经 `_sanitize_scene_reply` 检查，命中则整条拒收并记 `era_guard.rejected=true`。
- 关键验证（真实 DeepSeek，经 Week 8 的 `.env` 以进程环境变量注入 8011 测试服务器，**Key 未复制进本项目**）：
  - 第 1 幕（孔丘，reply）：“一车两马，足矣。车以载道，马以行远，不在多也。竖子善守，吾与子同乘，可矣。” 852 ms，2642 tokens，$0.0004732，检索 PAS-01/27/25/29。
  - 第 2 幕（孔丘，reply + auto）：引“文献不足，故不足征”；自主一言“此社树荫下残碑，或存殷人旧制……虽不足征，亦足资考”，检索 PAS-30。第 3 幕（老聃，reply）答日食止柩“惧以人事夺天时耳”，检索含 PAS-05。第 3 幕 `agent_step`：孔丘在世界裁判下对老聃 `speak` 请益“迁主必跸”，accepted，$0.0005958。第 5 幕（老聃 reply）：“多言数穷，不如守中。道不在多，一句足矣，在汝能行。” 孔丘 auto 选择 `remain_silent`（“水善下而不争，言贵少而能行……”），检索 PAS-21/22。
  - 合计 **11 次真实调用、30,519 tokens、$0.004972**，0 次越界拦截、0 段屏蔽史料被检索；日志在 `artifacts/logs/api_calls.jsonl`。另用 Playwright 实拍 `ui_talk_real_llm_gate.png`、`ui_talk_real_llm_river.png` 两张带真实答话与计费元信息的界面截图。
- 无 Key 路径单独验证：`/api/dialogue/say` 返回 503 与中文提示，前端 toast/状态框如实显示“未检测到 DeepSeek API Key……不会伪造模型答话”，不产生假回复。

### 4. Blockbench 资产
- 编写 `code/build_five_scenes.py`（`import build_blockbench as B`，复用图集、BBCube/BBGroup、`make_character_group`、`export_compound_to_glb`；不修改原 `build_blockbench.py` 与 9 个原模型、原 GLB）。
- 新 7 个 `.bbmodel`：`gate_scene`（8 顶层组，城门/城楼/旗/路/树 + `obj_lu_carriage` + 行囊三件 `obj_pack_*` + 孔丘/竖子）、`wilds_scene`（6 组：地面与阶梯远山、社树 `place_wilds_song`、乡校 `place_wilds_zheng`、野渡与桥水 `place_wilds_ford`、泥中残简 `obj_wilds_ford_slips`、同行孔丘）、`luoyi_five_scenes`（week-08 16 组 + `obj_go_board` 十七道棋枰/棋罐/蒲席 + 四枚 `obj_slip_*`）、`river_scene`（7 组：南岸与渡船芦苇垂柳 `place_river_bank`、`scene_river_water`、对岸城墙双阙 `scene_river_far`、`obj_river_sayings` 赠言三简、老聃/孔丘/竖子），以及独立道具 `go_board`、`ritual_slips`、`travel_items`。合计 16 个原生 `.bbmodel`。
- 导出 4 个新 GLB：`gate_scene.glb` 103 KB（8 节点）、`wilds_scene.glb` 102 KB（6）、`luoyi_five_scenes.glb` 169 KB（21）、`river_scene.glb` 146 KB（7），各带 `*_nodes.json` 与 `scene_nodes_five.json`。
- 发现并修复：
  - 竹简悬空 6.7 cm（按 `0.75+9.62/16+0.06=1.411 m` 放，实际案面 `1.34375 m`）且被书卷遮挡、四枚铭牌叠在一起 → 改为贴案面 `1.34375+0.008`、前移到 `z=-7.70`、竹简加宽加长，铭牌文字缩短并在高度上错开，重导 GLB 后在浏览器截图确认四枚清晰分离。
  - 同行孔丘初版放在路中近处遮挡视野、远山是一排高墙 → 相机西移到 `(-0.5, 17.8)`、孔丘移 `(2.6, 11.6)` 并去掉近景树、远山改三层阶梯（3.2–4.2 m）。

### 5. Blender 5.4 渲染
- 编写 `code/blender_five_scenes.py`，无头调用桌面 `blender.exe`；五幕各设世界/灯光（城门晨光太阳 3.4 + 暖色日光、野地阴云大角软太阳 2.3、守藏室低环境光 + 420 W 暖点光 + 冷补光、庭院暮色暖阳 2.9 + 棋枰 260 W 灯、河边月光 2.2 + 天光补光 + 赠言石案 300 W 灯）；每幕 2 机位，Cycles CPU 24 samples + denoise，1280×720，AgX。
- 产出 10 张 `blender_five_*.png`（每张约 1 MB）与 5 个 `five_scenes_<act>.blend`，全程 103.8 s；acts 3/4 通过 `move_root` 用 Blender 坐标重排孔丘、老聃，与网页 `overrides` 一致。web 端曾把守藏室/棋枰点光开到 42/30 导致人物与墙面过曝，按物理光照量级降到 9.5 与 9/5，并同步压低 hemi/sun。

### 6. 前端
- 新写 `web/index.html + styles.css + app.js`（旧单幕页面保留为 `web/week08_luoyi_original.html`）：三栏布局（顶栏五幕步进 + 账本计数；3D 视口 + 悬浮铭牌 + 幕标题 + 视角预设 + 证据卡 + toast；右侧四页签）。
- Three.js：每幕加载对应 GLB、按幕设天空/雾/半球光/太阳/点光；第一人称拖拽环顾 + WASD（Shift 疾行）+ 边界与地面高度（第 3 幕进守藏室沿台阶段从 0 升到 0.75 m）；射线点选（过滤隐藏/不可见节点）+ 悬浮铭牌点击；GLB 材质设 NearestFilter 保像素锐利；`char_nangong` 隐藏；acts 3/4 以 `overrides` 重排孔丘/老聃；河边幕加 4 圈扩散涟漪与水波微动。
- 侧栏“这一幕”按幕渲染操作（装车清单 / 三停与 0 条计数 / 四案按钮与答语框 / 17×17 棋盘按钮与孔老弈语 / 三赠言卡与结局）；“自由对话”含在场者切换、建议问句、消息流（含模型/耗时/tokens/成本元行）、输入框与自主一言按钮；“行旅账本”按幕分组并可点回证据卡；“礼院纪事”展示 world 事件流与 `/api/agent_step` 按钮；顶栏“史料库”弹窗列出 25 来源与 36 史料（标注 3 段后世屏蔽）。
- 自动走查中发现并处理：无 Key 探测会产生一条浏览器级 503 资源 console error；`capture_journey.mjs` 将这一类预期内的 503 单独计数，其余必须为 0（真实 Key 下为 0）。

### 7. 验证
- `python -X utf8 code/verify_sim.py`：6 组全部 PASS（DB 计数与屏蔽；洛邑世界引擎；Go 规则、不争评分、占点/越界/提子/禁自杀；五幕流程 15 与 18、五幕对话上下文、答话越界词；资产 16 `.bbmodel` / 4 新 GLB / 10+4 Blender 图 / 5 `.blend`；前端文件与无 `.env`）。
- `node code/capture_journey.mjs`（msedge headless，SwiftShader）：欢迎页→五幕全流程→账本/自由对话无 Key/史料库共 20 张截图（另有真实 Key 对话实拍 2 张，共 22 张）；`FINAL TALLY {"evidenced":8,"inferred":6,"invented":4,"total":18}`、礼弈 6 手、`CONSOLE/PAGE ERRORS: 0`、`EXPECTED NO-KEY 503 RESPONSES: 1`。
- 原文件夹只读核对：`week-08`、`week-09` 在 git 中保持干净；`Final project` 维持任务开始前的未提交改动，本项目未写入其中。

### 8. 后续
- 投影片若需更新：用本项目 `research/outputs/screenshots/act*.png` 与 `blender_five_*.png` 替换 week-09 投影片的对应插图即可；本次未改 week-09 投影片。
- 老聃“不争”评分权重、自由对话质量与学习效果仍需教学场景检验（见 `questions.md`）。

---

## 2026-12-26 — 项目构建全记录

### 1. 需求确认与方案定型
- 读取 `要求.txt` 与 Week 3–5（SQLite 知识库 + Skill + DeepSeek Web 服务）、Week 7（Three.js + Blender 5.4）既有代码模式。
- 与用户确认采用 **Blockbench 原生 `.bbmodel` + Three.js 3D 漫游 + Blender 5.4 Cycles 渲染**，不用 Unity；玩家扮演随行鲁大夫**南宫敬叔**观察孔子与老聃两个自主 Agent；模型 API 采用 **DeepSeek**。
- 检查本机环境：桌面已安装 `Blockbench 5.2.2`（`D:\Program Files\Blockbench\Blockbench.exe`）与 `Blender 5.4.0 Alpha`；Python 3.14.8 已装 `requests / Pillow / numpy / trimesh / playwright`；系统未安装 Unity/Godot；最初未配置 `DEEPSEEK_API_KEY`（随后用户在本地 `.env` 配置）。

### 2. 史料固化与三态证据数据库
- 运行 `python -X utf8 code/fetch_sources.py`：从维基文库抓取《史记·孔子世家》《史记·老子韩非列传》《礼记·曾子问》《孔子家语·卷三（观周）》《荀子·宥坐篇》《庄子·天运》共 6 篇原文；从 Wikimedia Commons 下载东汉“孔子见老子”画像石（CC BY-SA 4.0）、洛阳东周王城车马坑（CC0）、《孔子观欹器》明版插图（Public Domain），共 9 条记录写入 `sources/raw/manifest.json`。
- 编写 `sources/processed/ask_rites_data.json` 与 `code/build_db.py`，生成 `web/ask_rites.db`：21 个模拟要素（`evidenced=11, inferred=6, invented=4`）、11 段史料原文（其中《庄子·天运》标 `era_accessible_to_agents=0` 屏蔽）。

### 3. 双 Agent Skill 与世界引擎
- 编写 `skills/confucius/SKILL.md`、`skills/laozi/SKILL.md`，划定前 518 年历史认知边界。
- 编写 `code/world.py`：5 个命名空间节点（院门车马处 ↔ 中庭 ↔ 守藏室/后稷庙阶/明堂廊）、局部视听感知过滤、动作提议与裁决（`move_to` / `inspect` / `pour_water` / `bow` / `speak` / `remain_silent`）、防时代错置词拦截、欹器三态物理（empty +26° → half 0° → full 倾覆泻水复斜欹）。
- 编写 `code/agents.py`：DeepSeek API 调用、SQLite 时代安全记忆检索、JSON 动作解析与逐笔 `artifacts/logs/api_calls.jsonl` 计费留痕。

### 4. Blockbench → Three.js → Blender 3D 管线
- 编写 `code/build_blockbench.py`：生成 256×256 像素图集（固定种子 518）和 9 个原生 Blockbench `.bbmodel` 文件（4 人物含 `ritual_bow` 揖礼动画、一乘车两马、三缄其口金人、宥坐欹器含可旋转 `yiqi_pivoting_body`、竹简木架/漆案、完整东周院落总场景），并直接从 `.bbmodel` 层级导出 `research/outputs/3d/luoyi_scene.glb`（111 KB，16 个交互命名节点）。
- 运行桌面 Blender 5.4 无头脚本 `code/blender_scene.py`：设置 `Closest` 像素纹理、东周秋阳与守藏室暖光、4 机位 Cycles 28 采样（1280×720），输出 `research/outputs/3d/blender/confucius_laozi_luoyi.blend`（83 KB）与 4 张高清渲染图。
- 首轮 Blender 渲染发现庭院十字石径/围墙转角/殿墙转角存在共面重叠黑斑（Cycles 自阴影），修改 `build_blockbench.py` 拆分非重叠立方体后重新导出与渲染，4 张渲染全部干净锐利。

### 5. Three.js Web 界面与联调验证
- 从 Week 7 拷贝本地 vendored Three.js 模块至 `web/vendor/`；编写 `code/server.py` 与单页 `web/index.html`（3D 动画、点击射线查询证据、证据着色滤镜、欹器注水动画、双 Agent 感知/成本面板）。
- 首次 Playwright 截图发现 vendored `GLTFLoader.js` 使用裸模块名 `'three'` 导致导入失败（2 条控制台报错）；在 `web/index.html` 加入 `<script type="importmap">` 映射 `"three": "/vendor/three.module.js"` 并让服务器对 `/favicon.ico` 返回 204 后，控制台报错降为 **0**。
- 运行 `code/verify_sim.py`：数据库完整性、世界裁判、欹器三态、时代越界拦截、RAG 屏蔽后世层累、成本计算、9 个 `.bbmodel` 结构与 GLB/Blender 文件全部 **PASSED**。
- 本地 HTTP 联调：`/api/meta`、`/api/evidence`、`/api/player_action`（非法跨节点移动被拒、合法移动与注水通过）、`/api/agent_step` 无 Key 返回 `503 missing_api_key`（诚实不造假）、`/api/reset` 均正常。

### 6. 验收后 Bug 修复（网页实测反馈）
- **Bug 1：「场景里看不到孔子」**
  - 诊断：放大截图确认并非模型缺失，而是御车竖子初始长台词气泡（三行深色 HTML 浮层）在 DOM 层级上盖住了孔子与南宫敬叔；且三人初始站位过近、孔子深蓝衣服在门楼阴影下不易辨识。
  - 修复：① 悬浮标签默认只显示紧凑短名牌，台词气泡仅显示最新一条发言并 6.5 秒自动淡出，且在同屏标签间做屏幕空间碰撞避让（自动上移错开）；② 院门三人站位拉开为孔子 `(-0.2, 0, 9.6)`、南宫敬叔 `(1.9, 0, 10.3)`、竖子 `(-2.9, 0, 12.6)`，朝向按礼相见方向微调；③ 孔子深衣提亮为靛青色并配金边；④ 顶部相机栏新增「定位孔子 / 定位老聃 / 定位南宫敬叔」按钮（飞行镜头 + 脚下金色脉动光环 + 右侧角色位置清单）。
- **Bug 2：「老子是悬空的」**
  - 诊断：守藏室夯土台面实际高 `0.75 m`、主位蒲席表面 `0.79375 m`，但 `web/index.html` 把守藏室角色基准 y 误设为 `1.2 m`、老聃专属站位误设为 `1.18 m`，导致网页中悬空约 0.4 m（GLB 原始高度正确）。
  - 修复：校正为 `archive_hall` 基准 `0.75 m`、老聃主位蒲席 `0.79375 m`（同步 Blockbench/GLB 中老聃 y 偏移为 `0.79375*S` 保持一致）。
- **顺带修复**：
  - 守藏室预设机位与「定位人物」按地点使用专属相机偏移，避免被殿顶屋檐遮挡；
  - 明堂廊与庙阶的角色朝向修正为分别面向墉画（西）与金人/欹器（东）；
  - 重新生成 9 个 `.bbmodel`、GLB 与 Blender 4 张 Cycles 渲染图，重跑 `verify_sim.py` 全 PASS，Playwright 无头截图控制台 0 报错；截图更新至 `research/outputs/screenshots/`（含 `web_05_locate_confucius.png`、`web_06_locate_laozi_grounded.png`、`web_07_archive_camera_preset.png`）。
- **真实 API 验证**：用户已在本地 `.env` 配置 DeepSeek Key。实测 7 次真实调用（`deepseek-flash`）共 12,869 tokens、累计 $0.002734，孔子主动叮嘱竖子守车马后走入中庭、老聃先细观漆案再移步中庭，世界裁决全部通过并自动写入 `artifacts/logs/api_calls.jsonl`。

### 7. 体验升级（第一人称 + 时代服饰 + 关节化走动动画）
- **第一人称南宫敬叔视角**：
  - 加载 GLB 后在 `setupCharacterRigs()` 中将 `char_nangong` 整棵子树设为 `visible=false` 并禁用射线检测，同时从悬浮名牌 `FLOATING_DEFS` 移除南宫敬叔；
  - 移除 OrbitControls，改为自定义第一人称控制：相机 `eye = 脚底位置 + 1.58 m` + 行走头部起伏；按住鼠标左键拖动环顾（yaw/pitch，限位 ±1.05 rad），单击仍可射线选中物体查证据；
  - `W/A/S/D` 或方向键（`Shift` 疾行）在各自地点可行走边界内自由走动；走到出口阈值（如院门北口、中庭四面通道、守藏室南口、庙阶西口、明堂廊东口）自动调用 `/api/player_action move_to` 交由世界引擎裁决进入相邻地点；按钮移动保留并带平滑步行镜头过渡；
  - 顶部改为「回到初始视角 / 朝孔子看去 / 朝老聃看去 / 证据着色」；NPC 不在当前地点时提示其所在位置。
- **春秋服饰重制（交领右衽深衣）**：
  - `build_blockbench.py` 像素图集新增第 2 行 12 块贴图：`front_*` 四套交领右衽胸襟（左襟压右襟、领缘斜交）、`hem_*` 外扩下摆褶裥与宽缘边、`trim_*` 织纹领缘/袖缘；
  - 人物几何升级：外扩深衣下摆两层、垂绅（大带垂端）、颈部领缘、对比色宽袖缘（广袖）、带横簪的章甫冠；`make_character_group` 支持四套配色（孔子靛青配金褐缘、老聃素灰配牙白缘、南宫敬叔青绿配米白缘、竖子粗麻配浅麻缘）。
- **可走动关节人物**：
  - 导出 GLB 改为真正的层级结构（37 节点）：`char_<id>` → `legs` / `torso` → `head` + `arm_L` + `arm_R`，各肢体以自身枢轴（腰/肩/颈）为局部原点；Blender 5.4 导入并隐藏 `char_nangong` 后重渲 4 张 Cycles 图（`blender_02` 可见孔子新交领右衽与竖子，无玩家角色）；
  - `web/index.html` 增加 `animateCharacterRigs()`：行走时左右臂反相摆动 ±0.55 rad、躯干微扭、下裳/垂绅微摆、躯干上下起伏；作揖（躯干前倾 0.62 + 双臂前合）、凝视器物、注水、默思各有独立姿态；NPC 地点切换 lerp 速度放慢至 `dt*1.85` 以便看清步行过程。
- **联调验证**：
  - Playwright 实测：开局 `nangongVisible=false`、子节点全隐藏；按住 `W` 1.6 秒从院门自动跨出口进入中庭（turn 0→1，FP 位置重置为 `[0,0,1.5]`）；按钮依次进入守藏室（面向老聃）与后稷庙阶并注水至中而正；返回院门后触发真实 `deepseek-flash` 调用，孔子在第 8、9 步分别对南宫敬叔说话与细观鲁君所赐车马（`armLX=-0.25` 等姿态值生效）；
  - 通过调试句柄验证行走连杆：将孔子目标切至中庭后，中段 `armLX=-0.32, armRX=+0.32, torsoX=0.07, legsX=-0.03`，到位后恢复待机；控制台 0 报错；
  - 最新账本累计 **19 次真实调用**（`deepseek-flash`）、36,826 tokens、**$0.007399**；`verify_sim.py` 全 PASS；新截图 8 张存入 `research/outputs/screenshots/`。

### 8. Bug 修复：孔子倒着走（行走朝向与行进方向相反）
- **诊断**：人物正面为 +Z，但人物朝向此前仅按“当前所在地点”静态给 yaw（如中庭 `yaw=0` 即面向南 +Z）。当孔子接受 `move_to courtyard` 从院门向北走时，其 `place_id` 已变为 `courtyard`，静态 yaw 立刻变为 0（面向南），导致他**面朝镜头却向北倒退**；从院门到中庭、从守藏室到中庭等向北/向南跨地点都会出现倒着走。
- **修复**：
  - 在 `applyWorldToScene` 中把地点默认朝向改存为 `node.userData.stationYaw`，仅在开局/重置（`instant=true`）时应用并清空 `lastMoveYaw`；
  - 在 `animate` 的 NPC 移动循环中计算到目标点位移 `(dx, dz)`：当距离 > 0.07 m 时按正面 +Z 约定取 `desiredYaw = atan2(dx, dz)` 面向行进方向平滑转身，并记录 `lastMoveYaw`；到达后保持面向刚行进的方向驻足；朝向平滑系数提高到 `dt*5.5`。
- **验证**：将孔子目标由院门 `(-0.2, 9.6)` 切至中庭 `(0, 1.5)`，预期行进朝向 `atan2(0.2, -8.1) ≈ 3.12 rad`；实测中段 `yaw=2.28`（190 ms 正转身向北）、到位后 `yaw=3.12`，同时双臂反相摆动（`armLX=±0.31, armRX=∓0.31`）；截图 `web_07_fp_confucius_walking.png` 可见孔子面向前方走向中庭（背影），控制台 0 报错。

### 9. Bug 修复（走路脚不着地 / 瞬移）与新增自由演算模式
- **脚不着地与瞬移根因**：
  - NPC 此前用 `root.position.lerp(targetPos, dt*1.85)` 直接跨房间斜线插值：从院门 (y=0) 到中庭再到守藏室 (y=0.75) 时高度随斜线提前抬升，导致人物在庭院草地上就“悬空”；且进门会穿墙穿柱；指数 lerp 忽快忽慢像滑步；躯干行走 bob 还会短暂拉开与下裳的衔接。
  - 第一人称跨地点时用 `transition` 在 ~0.8 秒内把镜头从旧地点眼位线性飞到新站点，穿墙/飞跃感明显（类瞬移）。
- **修复：贴地路径点步行系统**：
  - 新增 `NAV` 地标路网：`gate_door (0.2,0,8.15)`、`courtyard_center (0,0,1.5)`、`archive_bottom (0,0,-4.35)`、`archive_step (0,0.38,-4.72)`、`archive_top (0,0.75,-5.08)`、`archive_inside (0,0.75,-5.9)`、`yard_bottom (6.82,0,1.0)`、`yard_top (7.36,0.5,1.0)`、`gallery_bottom (-7.32,0,1.0)`、`gallery_top (-7.86,0.4,1.0)` 及 `NAV_EXIT_CHAIN` / `NAV_ENTER_CHAIN`；
  - `buildWalkPath(from, to, dest, start)` 生成从当前位置经门道/台阶/廊道到目的站的完整折线；NPC 以 `startCharacterWalk()` 建立 `walk={path, seg, speed:2.0}`，`animate()` 中按恒速 `speed*dt` 逐段推进并沿路径插值 `(x,y,z)`，高度完全由地面/台阶路径点决定；到位后清除 walking 并锁定 `y=targetPos.y`；移除躯干行走 bob，避免上下脱节；
  - 第一人称跨地点（按钮或走出出口）同样改为 `STATE.fp.walkPath`：以 2.75 m/s 沿同一套贴地路径点步行、眼高始终为 `路径 y + 1.58 m` + 轻微步行起伏，镜头随路径方向转身，到位转向该地点默认朝向；彻底移除线性飞行过渡；WASD 院内行走仍保持固定地面高度；
  - `animateCharacterRigs` 改为以 `root.userData.walking` 为准，行走过程中始终播放摆臂/裙摆动画。
- **实测验证**：
  - NPC 院门→守藏室路径样本：`y=0` 直至 z≈-3.89，随后 `(z=-5.00,y=0.66)` 台阶过渡，到位 `y=0.75`，`grounded_ok=True`；
  - 玩家「步行至 成周礼院中庭」：fp 从 `(2.5,0,10.9)` 经 `(1.97,0,10.27)→(0.43,0,8.42)→(0.01,0,1.89)→(0,0,1.5)` 平滑步行约 3.7 s；「步行至 周守藏室」：`y=0` 至 z≈-2.6，台阶处升至 0.21→0.75，最终 `fp=(0.85,0.75,-6.35)`、眼高 `camY=2.33`，全程无瞬移。
- **新增自由演算模式（自动对话与行动）**：
  - Play 页顶部新增醒目卡片「自由演算 · 自动对话与行动」与 `#btn-free-mode`（▶ 开启 / ⏸ 暂停）及 `#free-mode-status` 实时状态（已自动行动步数、下一位角色、倒计时/思考中）；
  - `runFreeModeTick()` 每 4.2 秒自动轮流调用 `/api/agent_step`：孔子→老聃→孔子……无需任何点击或输入，角色自主发言、观物、作揖、走动或保持沉默；每步照常写入 `artifacts/logs/api_calls.jsonl` 并更新成本账本；点击暂停/重置或接口失败即停止；
  - Playwright 实测：点击开启后自动完成 2 步真实调用（孔子细观鲁君所赐车马；老聃选择 `remain_silent`：“南宫敬叔方入此堂，步履未定……吾且低首理简，观其色”），状态显示“已自动行动 2 步 · 下一位：孔子”，暂停后 `active=false`；截图 `web_10_free_mode.png`；
  - 账本更新至 **46 次真实调用**、94,063 tokens、**$0.018313**；`verify_sim.py` 全 PASS；新增截图 `web_09_fp_walking_path.png`、`web_10_free_mode.png`，共 10 张。

### 10. 言行逻辑（面向与礼仪）+ 史料思想扩充（符合孔老著作与记载）
- **问题**：① 人物非行走时朝向仅沿用上一段路径行进方向或地点静态朝向，导致孔子入守藏室后走到站位时背/侧对老聃；② 知识库原以“适周问礼”具体事件为主，自由延伸对话时思想语料不够厚。
- **面向逻辑修复**：
  - `world.py`：`CHARACTERS_INIT` 为四角色加 `focus` 字段；`move_to` / `remain_silent` 清空，`inspect` 设为器物 ID，`pour_water` 设为 `yiqi_vessel`，`bow` / 定向 `speak` 设为对象人物 ID；`perceive()` 的 `you` 中体现 `current_focus_target`。
  - `web/index.html`：新增 `OBJECT_POSITIONS` 与 `getNpcDesiredYaw()`，非行走状态按优先级平滑转向：① 显式 `focus`（发言/行礼对象或所观器物/欹器）→ ② 孔子与老聃同室时彼此面对面 → ③ 仅有 NPC 与第一人称来访者同室时面向玩家实际位置 → ④ 独处时使用地点默认朝向（老聃面向案几/入口）；行走时仍朝行进方向。
  - 实测（客户端摆位验证）：孔子 `(-0.75,-6.8)` 与老聃 `(0,-8.75)` 同处守藏室时，孔子 `rotation.y=2.774`（理论 `atan2(0.75,-1.95)=2.774`）、老聃 `rotation.y=-0.367`（理论 `atan2(-0.75,1.95)=-0.367`），**完全正面相对**；令孔子 `focus='nangong'`、来访者位于 `(0.85,-6.35)` 时，孔子转向 `1.298`（理论 `1.297`）。截图 `web_11_facing_each_other.png` 可见二人在漆案两侧相对而立。
- **史料与思想扩充**：
  - `fetch_sources.py` 升级为 `action=raw` + 重定向跟随 + 429 重试，并新增抓取《论语》8 篇（学而、为政、八佾、里仁、述而、颜渊、子路、卫灵公）、《道德经（道藏〈道德真经〉本）》、《礼记·礼运》，来源由 9 条增至 **19 条**（16 篇传世原文 + 3 张参考图）；`build_db.py` 重建 `web/ask_rites.db` 含 **28 段史料**（27 段可检索，PAS-11《庄子·天运》保持屏蔽）；
  - `ask_rites_data.json` 新增 PAS-12～PAS-28：孔子思想（礼和为贵、为政以德、郁郁乎文哉吾从周、入太庙每事问、仁/忠恕、讷言敏行、述而不作信而好古、三人行必有我师、克己复礼、和而不同、君子固穷、有教无类、大同小康、儿时陈俎豆设礼容等）；老聃思想（道法自然、上善若水、处下不争、见素抱朴少私寡欲、致虚守静、为道日损、治大国若烹小鲜、三宝慈俭不敢为天下先、知者不言、大辩若讷、祸福相倚、慎终如始、自知者明、礼者忠信之薄而乱之首、修道德以自隐无名为务等）；
  - `skills/confucius/SKILL.md`、`skills/laozi/SKILL.md` 重写：加入思想底色与语体、言行逻辑硬性守则（先礼后言、言动一致、切题承接、适度沉默、自由延伸但须符合人格与著作、不提前518年不可知的后世书名/弟子名）；
  - `agents.py`：检索命中改为 `2+关键词长度` 加权 + 地点/情境 boost 4 分，默认取最相关的 **4 条**记忆；System Prompt 增加“言行逻辑硬性守则”五条。
- **自由演算 5 步真实推演验证**（新增花费 5 次调用约 $0.003177）：孔子第1步嘱竖子守车马（检索 PAS-01/27/28/03）→ 老聃细观漆案（PAS-05/06/03/07）→ 孔子移步中庭（检索 PAS-27 年少好礼等）→ 老聃因“堂中无人”保持沉默静候来者 → 孔子移步入守藏室（检索 PAS-14 入太庙每事问/吾从周、PAS-25 老聃礼论等），步步承接、合乎情境与人物思想；截图 `web_12_free_dialogue_logic.png`。
- **验证收尾**：`verify_sim.py` 增加 19 来源 / 28 史料 / 27 可检索断言及 `focus` 行为断言，全部 PASS；账本累计至 **68 次真实调用**、148,953 tokens、**$0.029666**；截图共 12 张。

### 11. 移除 OpenRouter，仅保留 DeepSeek
- 按用户要求删除所有 OpenRouter 相关代码与配置：
  - `.env`（本地）与 `.env.example`：删除 `OPENROUTER_API_KEY` / `OPENROUTER_BASE_URL` / `OPENROUTER_MODEL` / `LLM_PROVIDER`，仅保留 `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL`（用户 Key 保留不变）；
  - `code/agents.py`：`provider_status()` 仅检测 DeepSeek；`call_agent_api()` 固定调用 DeepSeek `POST {DEEPSEEK_BASE_URL}/chat/completions`，删除 OpenRouter 分支、OpenRouter 计费模型条目与 `usage.cost` 分支、OpenRouter 重试逻辑；错误信息改为 DeepSeek；
  - `code/server.py`：移除 `preferred_provider` 透传，启动日志打印 DeepSeek 配置与模型；
  - `web/index.html`：删除页面 Provider 下拉（auto/deepseek/openrouter）与 `getSelectedProvider()`，请求体不再发送 `provider`，所有提示文案改为仅提 `DEEPSEEK_API_KEY` / DeepSeek；
  - 文档同步（README、code/README、design_doc、generation_log、references、questions、本日志）；历史调用日志 `artifacts/logs/api_calls.jsonl` 保持原始记录不改。
- **验证**：全项目（除原始作业说明 `要求.txt` 与历史日志外）检索无 OpenRouter 残留；.env 仅含 DeepSeek 三项；服务启动/接口与自由演算均正常（见最终联调）。
