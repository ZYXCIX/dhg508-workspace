# 研究日志（Research Journal）

- [设计文档](../design/design_doc.md)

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

### 12. 原始文献清洗与细节校正（2026-12-29）
- 清洗 `sources/raw/texts/` 全部 16 篇原文：升级 `fetch_sources.py` 的 `clean_wikitext()` 与 `_replace_variant_blocks()`，去除维基模板、HTML 标签、`<ref>`、`{{另2|…}}`、`-{…}-` 变体/朗读框、外部链接与「校勘記」附录；重新抓取并清洗《论语》8 篇（修复清洗中 `里仁第四` 等可能被截断的问题，校验篇目节数完整），其余文献本地清洗。原始文本中维基标记残留已为 **0**，`manifest.json` 19 条记录 SHA-256 全部与文件一致。
- 校正 UI 标签为「证据透视 (21 要素 · 28 史料)」；补充 `scene_nodes.json` 的 `gltf_node_count: 37` 与 `build_blockbench.py` 节点统计；`verify_sim.py` 文档字符串与 `source_extracts.md` 的 manifest 描述更新为 SHA-256/URL/许可；重截 `web_08_agents_telemetry.png` 对应当前账本累计（304 次调用 / 1,092,969 tokens / $0.198086）；README 与 `generation_log.md`、`artifacts/README.md` 数字同步。`verify_sim.py` 全 PASS、页面控制台 0 报错。
- 重建 `web/ask_rites.db`（`python -X utf8 code/build_db.py`），把 `sources.sha256` 同步为清洗后的 16 条新哈希（旧库仍存清洗前哈希）；`verify_sim.py` 复核全 PASS。
