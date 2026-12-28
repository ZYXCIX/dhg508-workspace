# 生成与 API 提示词/成本日志

> 注（2026-12-29）：本文为历史生成/调用记录，其中 `call_agent_api`、`/api/agent_step`、“自由演算”界面、服务器端 `.env` Key 调用与旧计费/调用统计均已被后续修订取代；当前口径（玩家自带 Key、删除礼院纪事与 `/api/agent_step`、`call_agent_api` 已删除、最新统计）以根目录 `README.md` 与 `questions.md` 为准。

## 1. 自主 Agent API 提示词模板与逐次留痕机制

运行时每一次对孔子（`confucius`）或老聃（`laozi`）的模型调用均由 `code/agents.py` 执行，并自动把完整记录追加到 `artifacts/logs/api_calls.jsonl`（每行一个 JSON，含 `messages_sent`、`parsed_proposal`、`usage`、`cost_usd`、`latency_ms`、`world_outcome`）。

### System 提示词组成
1. 对应 Agent 的 Skill 人格、思想底色（《论语》/《道德经》/《礼记·礼运》等义理化，不提书名）、时代认知边界与言行逻辑守则：`skills/confucius/SKILL.md` 或 `skills/laozi/SKILL.md`（去除 frontmatter）。
2. **言行逻辑硬性守则（`agents.py` 追加）**：只对同处一地的人/物行动发言；初见前辈或同室未揖礼先 `bow`；言动一致（说入内就 `move_to`、观物须在该处、注水只在庙阶）；不原地重复空谈、承接情境推进论题；自由延伸须符合历史人格与著作思想，禁止后世书名/弟子名/朝代名。
3. 硬性输出要求：只输出一个合法 JSON 对象，且只能从 `perception.available_actions` 列出的目标中提议一个动作（`move_to` / `inspect` / `pour_water` / `bow` / `speak` / `remain_silent`）。

### 知识库检索（`retrieve_relevant_memories`）
- 知识库现含 **19 条来源、28 段史料**（新增《论语》8 篇、《道德经（道藏〈道德真经〉本）》、《礼记·礼运》）；仅检索 `era_accessible_to_agents=1` 的 27 段（屏蔽《庄子·天运》）。
- 打分：`context_blob`（当前地点器物+最近事件）命中关键词得 `2 + min(len(kw), 7)` 分，命中该地点 boost 词表再 +4 分；取最相关的 **4 条**摘要注入 `historical_memories_recalled`。检索实测：守藏室问礼返回 PAS-20/21/03/05；庙阶金人欹器返回 PAS-10/09/21/15；明堂墉画返回 PAS-08/26/07/06。

### User 消息（仅含该角色此刻所能感知的增量信息，控制 token 成本）
```json
{
  "historical_memories_recalled": [
    {"passage_id": "PAS-03", "topic": "守藏室之史与去骄气多欲", "memory": "..."}
  ],
  "perception": {
    "turn": 1,
    "you": {"id": "confucius", "current_place_id": "gate_carriage", "current_place_name": "洛邑院门车马处", "...": "..."},
    "surroundings": {
      "ambient_description": "...",
      "adjacent_places_you_can_walk_to": [{"id": "courtyard", "name": "成周礼院中庭"}],
      "people_here_with_you": [{"id": "nangong", "...": "..."}, {"id": "servant", "...": "..."}],
      "objects_visible_here": [{"id": "lu_carriage", "name": "鲁君所赐一乘车两马", "already_inspected_by_you": false, "...": "..."}]
    },
    "recent_audible_or_visible_events_here": ["仅本节点可听见/看见的最近6条事件"],
    "your_short_term_memory": ["最近6条"],
    "available_actions": {"move_to_targets": [...], "inspect_targets": [...], "co_present_people": [...], "can_pour_yiqi": false, "can_remain_silent": true}
  }
}
```

### 请求参数（仅 DeepSeek）
- `POST https://api.deepseek.com/chat/completions`（`DEEPSEEK_BASE_URL` 可覆盖），默认模型 `deepseek-chat`（可通过 `DEEPSEEK_MODEL` 覆盖）；旧 OpenRouter 选项与 `OPENROUTER_*` / `LLM_PROVIDER` 配置已全部移除。
- `temperature: 0.55`, `max_tokens: 260`, `response_format: {"type": "json_object"}`, `stream: false`

### 计费口径（USD / 1M tokens，DeepSeek）
- `deepseek-chat`：cache-miss 输入 $0.27 / cache-hit 输入 $0.07 / 输出 $1.10；`deepseek-flash`：$0.15 / $0.04 / $0.60；`deepseek-reasoner`：$0.55 / $0.14 / $2.19；其它模型回退到透明估算档位（default：$0.30 / $0.10 / $1.20）。
- 单次调用只发送当前局部感知与本步命中的 4 条 SQLite 史料摘要，实测约 2000–2600 tokens；每步单角色成本约 $0.0003–$0.0006。

## 2. 本次构建环境实测状态（如实记录）

- 随后用户在项目根目录配置了本地 `.env`（含 DeepSeek Key，已被 `.gitignore` 忽略，绝不入库）。
- `artifacts/logs/api_calls.jsonl` 已记录 **248 次真实 DeepSeek API 调用**（响应模型 `deepseek-flash`），累计 864,170 tokens，累计成本 **$0.156744**（单次约 $0.00030–$0.00056；该文件约 3.2 MB，已由 `.gitignore` 忽略）。真实输出示例：
  - 孔子第 1 步对御车竖子言：“善。车马符节，谨付于汝。吾与敬叔入内谒老聃先生，观先王遗制，汝善守之。” → 世界通过；
  - 孔子回南宫敬叔（第一人称）：“敬叔，鲁君所赐车马，当先省视其辔勒舆轮，然后入见老聃。” → 世界通过；
  - 孔子 `inspect lu_carriage` → 世界通过并返回车马细节；
  - 老聃引《礼记·曾子问》：“天子崩，国君薨，则祝取群庙之主而藏诸祖庙……主出庙入庙必跸” → 世界通过；
  - 自由演算模式下老聃自主选择 `remain_silent`：“南宫敬叔方入此堂，步履未定，未闻其问……吾且低首理简，观其色。” → 世界通过并记录为默然不语；
  - 扩充知识库后的自由演算 5 步：孔子先嘱竖子“车马符节，谨付于尔；吾与敬叔入内，谒守藏室老聃先生，考先王礼乐之遗制”（检索 PAS-01/27/28/03），再渐步入中庭并移步守藏室；老聃先观漆案（PAS-05/06/03/07），见“案上墨简未干，主宾两席虚设。来者未至，且理旧典；言多则败，静以待之”而保持沉默 → 世界全部通过。每步调用约 2000–2600 tokens。
- 当未配置密钥时，`POST /api/agent_step` 仍会返回 `503 missing_api_key`，页面明确提示，**不会用假响应冒充真实模型调用**；离线世界裁判、3D 漫游、欹器注水、证据透视均完整可用。
- 已通过 `code/verify_sim.py` 与本地 HTTP 联调验证：缺密钥 503 诚实响应、世界裁判动作接受/拒绝、局部感知隔离、欹器三态物理、防时代错置拦截均通过。

## 3. Blockbench / Three.js / Blender 本地生成参数

| 资产/渲染 | 工具 | 参数与结果 | 成本 |
|---|---|---|---|
| 像素贴图集 `artifacts/3d/luoyi_pixel_atlas.png` | Python Pillow + numpy（`code/build_blockbench.py`） | 256×256 RGBA，16×16 网格像素块，固定随机种子 518 | $0 |
| 原生 Blockbench 模型（9 个 `.bbmodel`） | `code/build_blockbench.py` | 格式 `4.10` free 模型，内嵌 Base64 像素贴图；新增第 2 行贴图：4 套**交领右衽**胸襟、外扩下摆缘边与织纹领缘/袖缘；人物含 `ritual_bow` 揖礼与 `walk_cycle` 行走两个关键帧动画 | $0 |
| 场景导出 `research/outputs/3d/luoyi_scene.glb` | 直接由 `.bbmodel` 层级导出 | 131 KB，37 个 glTF 节点：4 个人物均为关节层级（root → legs / torso → head + arm_L + arm_R），支持摆臂行走、作揖、观物与注水动画；`yiqi_pivoting_body` 独立枢轴节点 | $0 |
| Blender 场景与渲染 | 桌面 Blender 5.4.0 Alpha (`--background`) | Cycles CPU, 28 samples, denoise, 1280×720, `Closest` 像素保真插值；生成 `.blend` (83 KB) + 4 张 PNG | $0 |
| Web 截图 | 本机 Microsoft Edge + Playwright（headless） | 1440×860，3 张交互流程截图，控制台 0 报错 | $0 |

## 4. 真实运行日志位置

- 逐次 API 全量 JSONL：`artifacts/logs/api_calls.jsonl`（运行时自动生成，已由 `.gitignore` 忽略）
- 界面内账本：网页右侧「Agent 感知与成本」标签实时读取并展示调用次数、tokens、美元成本、完整 messages 与感知 JSON。

---

## 5. 五幕行旅扩展（2026-12-27）

### 5.1 五幕自由对话提示词（`agents.call_scene_dialogue`）

- **System** = 对应 `skills/confucius/SKILL.md` / `skills/laozi/SKILL.md`（去 frontmatter）+「五幕行旅 · 场景对话规则」：
  1. 你此刻身处「{幕名}」—「{地点名}」，只可谈当前场景可感的人与物；
  2. 对话可超出史书记载自由延伸，但须符合历史人格与著作思想（孔丘：祖述周礼、克己复礼、忠恕、好学敏求、入太庙每事问、和而不同、讷言敏行、知其不可而为之；老聃：道法自然、上善若水、处下不争、见素抱朴、致虚守静、知者不言、慈俭不敢为天下先）；
  3. 禁止后世书名/人物/朝代/秦汉以后词汇（《论语》《道德经》《史记》《礼记》《汉书》等），也不引用后世凝练的“逝者如斯”“礼失而求诸野”；
  4. 80 字以内、先秦人物口吻，不谈“模拟/游戏/玩家/AI/系统/证据等级”；
  5. 输出格式：`reply` 模式 `{"reply","mood","action":"speak|bow|remain_silent"}`；`auto` 模式 `{"action","reply","mood","thought"}`，只输出一个 JSON 对象。
- **User**（JSON，紧凑分隔符）：`historical_memories_recalled`（≤4 条，SQLite `era_accessible_to_agents=1` 检索，地点 boost 新增 `lucheng_gate / wilds_song / wilds_zheng / wilds_ford / go_court / river_bank`）、`act_name`、`place`、`present`、`ambient`、`recent_events`（最近 ≤6 条对话/世界事件）、`scene_state`、`player_says`。
- **请求参数**：`model=deepseek-chat`（可由 `.env` 的 `DEEPSEEK_MODEL` 覆盖）、`temperature=0.6`、`max_tokens=240`、`response_format={"type":"json_object"}`、`stream=false`。
- **答话越界过滤**（`_sanitize_scene_reply`）：命中 `论语/道德经/史记/礼记/庄子/荀子/孔子家语/曾子问/汉书/艺文志/东汉/汉朝/大汉/道教/佛教/儒家/道家/西汉/战国/秦朝/秦始皇/逝者如斯/礼失而求诸野/五千言/函谷关` 任一即整条拒收，并在 JSONL 记 `era_guard: {rejected: true, bad_terms: [...]}`；API 返回 502 与中文提示，不把命中内容展示给玩家。
- **日志字段**：在 Week 8 记录字段基础上增加 `scene`（`gate/wilds/archive/go/river/luoyi`）、`mode`（`reply/auto/world_step`）、`era_guard`；`parsed_proposal` 为模型原始 JSON。

### 5.2 五幕真实调用汇总（第一轮，2026-12-27，11 次；后续轮次见 5.5）

| # | 幕 | 模式 | 角色 | 耗时 ms | tokens | 美元 | 动作 | 检索史料 |
|---|---|---|---|---|---|---|---|---|
| 1 | gate | reply | confucius | 852.2 | 2642 | 0.0004732 | speak | PAS-01, 27, 25, 29 |
| 2 | wilds | reply | confucius | 972.8 | 2616 | 0.0004720 | speak | PAS-01, 30, 27, 29 |
| 3 | wilds | auto | confucius | 824.2 | 2673 | 0.0004553 | speak | PAS-30, 01, 27, 29 |
| 4 | archive | reply | laozi | 852.4 | 2841 | 0.0005386 | speak | PAS-01, 03, 30, 22 |
| 5 | luoyi | world_step | confucius | 978.5 | 3303 | 0.0005958 | speak | PAS-05, 06, 03, 07 |
| 6 | river | reply | laozi | 765.2 | 2832 | 0.0004981 | speak | PAS-03, 05, 21, 01 |
| 7 | river | auto | confucius | 885.2 | 2800 | 0.0005383 | remain_silent | PAS-03, 05, 21, 22 |
| 8 | gate | reply | confucius | 886.3 | 2658 | 0.0002860 | speak | PAS-01, 27, 25, 29 |
| 9 | river | reply | confucius | 1158.8 | 2733 | 0.0004433 | speak | PAS-01, 03, 21, 22 |
| 10 | gate | reply | confucius | 844.7 | 2650 | 0.0002772 | speak | PAS-01, 27, 25, 29 |
| 11 | river | reply | laozi | 791.1 | 2771 | 0.0003941 | speak | PAS-01, 03, 21, 22 |
| | **合计** | | | | **30,519** | **0.004972** | | 屏蔽史料 0 次；越界拦截 0 次 |

> 调用 #8–#11 为用真实 Key 的测试服务器复拍 UI 截图时的两次问答（每次：提问 → 应答；共两轮）。模型响应中的 `model` 字段为 `deepseek-flash`，成本按返回模型名对应费率计算（输入 $0.15/M、缓存命中 $0.04/M、输出 $0.60/M）。

### 5.3 五幕 3D 资产生成参数

| 资产 | 工具/脚本 | 参数与结果 | 成本 |
|---|---|---|---|
| 新 `.bbmodel` ×7 | Pillow/numpy + `code/build_five_scenes.py`（复用 Week 8 图集与 `BBCube/BBGroup/save_bbmodel`） | `gate_scene` 242 KB / `wilds_scene` 235 KB / `luoyi_five_scenes` 430 KB / `river_scene` 363 KB / `go_board` 96 KB / `ritual_slips` 45 KB / `travel_items` 38 KB；格式 `4.10` free，内嵌 256×256 图集（不新增 tile）；总 16 个 `.bbmodel` | $0 |
| 新 GLB ×4 | `export_compound_to_glb`（trimesh） | `gate_scene.glb` 103 KB / 8 节点；`wilds_scene.glb` 102 KB / 6；`luoyi_five_scenes.glb` 169 KB / 21；`river_scene.glb` 146 KB / 7；附 `*_nodes.json`、`scene_nodes_five.json` | $0 |
| Blender 10 图 + 5 `.blend` | 桌面 Blender 5.4.0 Alpha `--background --python code/blender_five_scenes.py` | Cycles CPU，24 samples，denoise，1280×720，AgX，`Closest` 像素纹理；每幕 2 机位；五幕独立世界与灯光；总耗时 103.8 s；PNG 约 1 MB/张 | $0 |
| Web 截图 ×22 | Microsoft Edge + playwright-core 1.57（`code/capture_journey.mjs`，headless，SwiftShader） | 1440×900；自动走查 20 张（欢迎页 1 + 五幕流程 15 + 账本/无 Key 对话/史料库 4）；另 2 张真实 DeepSeek 对话截图（`ui_talk_real_llm_gate/river.png`，见 5.2 的 #8–#11 调用） | $0 |

### 5.4 五幕运行日志位置

- `artifacts/logs/api_calls.jsonl`：本项目本地真实调用记录（week-08 的旧日志未被复制；第 3 幕 `agent_step` 的 `luoyi` 记录与五幕自由对话、自动对话、对弈论道的 `gate/wilds/archive/go/river` 记录同文件，含 `scene/mode/era_guard`）。截至最终验证共 **33 条**。
- `artifacts/server.log`、`artifacts/blender_five.log`：本地运行日志（gitignore）。
- 页面「自由对话」页实时读取 `/api/journey/state` 与每次 `/api/dialogue/*` 返回的 `logs_summary` 与单条 `telemetry`。

### 5.5 人物走动 / 坐下对弈 / 自动对话 / 弈中论道（2026-12-27 续）

**自动对话（`mode=auto`）提示词变化**

- `call_scene_dialogue` 新增参数 `allowed_actions`、`walk_targets`；auto 模式输出 JSON 变为：
  `{"action": "speak|walk|bow|remain_silent", "reply": "...", "mood": "...", "thought": "...", "walk_to": "地点编号（仅 action=walk 时填）"}`。
- system prompt 的 auto 角色规则动态写入允许动作、每个动作的含义（`walk=起身走到别处`）与可选地点编号+提示（如 `gate_by_carriage=车马旁（细看车舆）`）；user payload 增加 `allowed_auto_actions` 与 `walk_targets:[{id,hint}]`。
- 入席对弈（act 4）时 `allowed_actions=["speak","bow","remain_silent"]`（`AUTO_WALK_TARGETS["go"]` 为空），并特别指示“若正与人对弈/观弈（已入席），以交谈、作揖或默然为主，不可离席”。
- 地点表：gate 3 个（gate_center / gate_by_carriage / gate_step）；wilds 6 个；archive 老聃 3 个（案后/简架前/堂东）、孔丘 3 个（案侧/堂中/堂东）；river 各 3 个；go 为空。
- 返回后 `journey.say` 校验 `walk_to`，翻译为 `walk` 命令（speed 1.6）或 `bow/still/speak` 手势；对话记录写 `auto: true, walk_target`；日志字段 `mode="auto"`。

**对弈论道提示词（`act_id == "go"` 时追加）**

- 新增规则“【对弈论道】你此刻正与对方在十七道棋枰上对弈/观弈……扣住当前棋局（手数、黑白子数、提子数、最近落点与最近评语）来谈‘弈之道’，只从你本人的思想出发”：
  - 孔丘：君子无所争，必也射乎！揖让而升，下而饮，其争也君子；志于道，据于德，依于仁，游于艺；饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已——争须有节、有礼、可游可习；重揖让、重自反。
  - 老聃：上善若水，水善利万物而不争；夫唯不争，故无尤；柔弱胜刚强；知其雄，守其雌；为道日损；多言数穷，不如守中——不必争先，处下、守柔、留余、不轻启争；重不言之教。
  - 允许二人互相应答、引棋局为喻、温和驳难；不把对方写成后世道家/儒家教主；称“弈”，不谈后世棋经/棋品/国手。
- `_dialogue_context` act 4 的 `scene_state` 注入（示例，4 手后）：已下 4 手（黑先），黑 2 子、白 2 子；黑提白 0、白提黑 0；最近落子：第1手黑（13,9）、第2手白（9,9）……；最近弈语（去掉书名后缀）：孔子观弈曰：志於道，据於德，依於仁，游於艺；老聃应手：柔弱胜刚强；……；以及坐席与两种思想提示。**不注入**任何书名。
- `SCENE_DIALOGUE_FORBIDDEN` 追加：围棋、棋经、棋谱、十诀、烂柯、九品、当湖、施襄夏、范西屏、黄龙士、吴清源、本因坊。

**最终真实调用统计（`artifacts/logs/api_calls.jsonl`，截至最后核对共 60 条）**

| 轮次 | 调用数 | tokens | 美元 | 说明 |
|---|---|---|---|---|
| 第一轮（5.2 表） | 11 | 30,519 | 0.004972 | 五幕自由发言/自主/agent_step 基线；1 次 `remain_silent` |
| 后续开发验证（走动/坐弈/自动/论道/面对面复拍） | 29 | 90,452 | 0.013668 | 其中对弈幕 14 次（含“面对面”修订后复拍 3 次）；累计 32 次 `speak`、6 次 `walk`、1 次 `remain_silent` |
| 浏览器端实际使用（12:58–12:59 UTC） | 20 | 66,389 | 0.010309 | 用户在页面开启自动对话/自由演算：go auto 11、archive auto 3、wilds auto 2、river auto 2、luoyi world_step 2 |
| **合计** | **60** | **187,360** | **0.028949** | 全部动作：`speak` 48、`walk` 8、`remain_silent` 1；越界拦截 0；屏蔽史料（PAS-11/35/36）被检索 0；单次约 $0.000277–$0.000659 |

**“面对面”修订后的对弈复拍（3 次，2026-12-27 再续）**：问老聃“不争”→ “水行于地，遇石则绕，非不能争，争则浊而失其清。此局四子未接，吾守其雌，留余以待；争在气外，不在子间。”；自动第 1 轮老聃“君言‘游于艺’，艺者，迹也。此局四子未接，君已据中；吾守其雌，非避争，争则气浊。水绕石而行，终归大海。”→ 自动第 2 轮孔丘“先生言水绕石，善矣。然水不争而能穿石，其势在积。此局吾四子未接，正欲积势；势成则争，争亦揖让，如射者升阶而饮，非为胜人，为反己也。”两次自动发言时前端 rig 朝向保持老聃 yaw=0.000、孔丘 yaw=−3.142（相隔 π，隔枰正对），全程坐姿未离席。
- 对弈论道提示词新增一句：“你发言时请面向对坐的对方（或来问的南宫敬叔），保持面对面”；`present` 改为“老聃（北席·执白，与孔丘面对面）/ 孔丘（南席·执黑，与老聃面对面）/ 南宫敬叔（东席·观弈问难，替你落黑子）”；`state_note` 改为“孔丘坐南席执黑，二人隔枰对坐、面对面手谈；南宫敬叔在东席观弈，替孔丘落黑子并发问”。
- 此前对弈幕（修订前站位）真实记录：老聃 reply“观此局，黑子三连如川，吾白子散处如谷……弈不争地，而势自成”；孔丘 reply“弈亦有争，如射有鹄。争其当争，让其所当让……斯为君子之争”；自动两轮“四手皆散，未成势……我且退一步，看它自聚”→“先生退一步而气自厚，此水之德也。然弈有争，争而揖让，犹射之升饮，其争也君子”；以及 UI 实拍轮的“子见白子四手，皆落于下……留余气、守其雌，使黑子自争耳”与“四手无提，气自宽，此非不落子，乃不争先也”。检索命中稳定为 PAS-29/31/21/32（部分含 PAS-01）。
- 成本口径：日志中响应模型名为 `deepseek-flash` 时按 `PRICING_PER_1M_USD["deepseek-flash"]`（输入 $0.15/M、命中 $0.04/M、输出 $0.60/M）计；对弈幕上下文较长，单次约 3,300–3,500 tokens、$0.00043–$0.00066。
- 环境变量 `JOURNEY_IGNORE_DOTENV=1`：自动化走查用；设置后 `load_dotenv()` 直接返回，不读 `.env`，用于零成本验证无 Key 诚实路径。

### 5.6 围棋 AI 升级（“不争·精进”，2026-12-27 三续；不产生 LLM 调用）

- `code/go_engine.py`：新增 `_evaluate_move / _worst_reply_penalty / choose_move_strong / choose_move / score_area`；旧公式改名 `choose_move_basic` 并保留为 `level="basic"`；默认 `level="strong"`。`code/bench_go.py` 新增离线基准。
- 基准命令：`python -X utf8 code/bench_go.py`（输出同时存 `artifacts/bench_go.log`，整理见 `research/notes/go_ai_benchmark.md`）。
- 结果：精进 vs 初学 6 局全胜（A1 69:207、A2 10:184、A3 45:218、A4 10:184、B1 184:7、B2 156:39），平均差距约 159 目；用时 22.6–29.1 s/局（约 400 手），精进每手平均 96.3–124.9 ms。
- 战术单测（`verify_sim.py`）：首手星位 (4,4)；救气 107；提子 107；不填己眼 144；逃孤子 124；初学档对照（在救气/提子两局面均不走 107）。
- 接口/界面：`set_go_level` 动作、`state.go.level`、对弈页棋力按钮与说明；`_go_move` 传入档位；对弈论道 `state_note` 标注当前档位。AI 升级本身不产生任何 LLM 调用；日志见 5.5 最终核对共 60 条（187,360 tokens / $0.028949），其中最后 20 条来自浏览器端实际自动对话。


### 5.7–5.8 早期第四幕改版纪要（已由 5.9 / 5.10 取代）

- 第四幕曾经历两轮早期改版：建立固定 43 手进程、19 路棋规与轻量落子手势，随后尝试座位外移与薄星位。后来发现单刚体手臂够不到大棋枰、手没有真正落到点，且 19 路“气/提子”判断有误，于是有了 5.9 的两段手臂 2 骨 IK、真实比例小棋枰、手落到点与亲手提子，以及 5.10 的对弈口径统一。
- 早期阶段的 0 提子、47 子、旧座位、指尖飞行与旧文案等数字/做法均已作废，不再使用；当前实现以 5.9 / 5.10、`README.md` 与 `design_doc.md` 为准。

### 5.9 手真正落到交叉点、亲手提子与 claim 段留空（2026-12-28 六续）

- **用户要求**：“落子的姿势不对，不能‘扔棋子’。棋盘中的提子要拿起。”并删去第四幕原 claim 段。
- **棋规修正**：`go_engine.group_and_liberties(board, start, n=GO_N)`，`try_move` 传 `n` 并返回 `captured_points`；修正 19 路边界气/提子计算后，本谱第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子；终局黑 23、白 23、共 46 子；黑提白 1、白提黑 0；`captured_idx=[78]` 入手记录；`PLACE_GESTURE_DUR=1.45`、`CAPTURE_EXTRA_DUR=1.10`，第 36 手 `dur=2.55`。原 5.7/5.8 的“0 提子 / 白 24 / 47 子”作废。
- **claim 留空**：`ACT_TEXT.go.claim=""`；HUD `#act-claim` 与 `actIntro` 空 claim 不渲染；`build_journey_data.py` `ACT_META_OVERRIDES["go"]["claim"]=""`，重跑 `build_journey_data.py` + `build_db.py`。
- **资产/几何**：`build_blockbench.py` 手臂拆两段（`arm_R → forearm_R`，左同）、袖收窄、`{group}_scroll` 挂 `forearm_R`、递归导出；`build_five_scenes.py` 小棋枰（网格 0.432 m / 格距 0.024 m / 棋心 (4.6,0.7) / 石台 ±0.64×±0.35 / 桌身 ±0.29 / 板 ±0.26 / 板顶 0.60 / 网格顶 0.613 / 星位 0.619 / 蒲席北 z[-0.33,0.31]、南 z[1.09,1.73]、东 x[5.42,6.42] z[0.20,1.20] / 棋罐白 (4.06,0,-0.34)、黑 (5.17,0,1.45)）；重跑 4 GLB（`luoyi_five_scenes.glb` 185 KB / 21 节点、`river_scene.glb` 152 KB、`gate_scene.glb` 109 KB、`wilds_scene.glb` 105 KB）+ 16 `.bbmodel`。`blender_five_scenes.py`：go `overrides` `(4.6,0.06,0.0)/(4.6,0.06,1.4)`、`hide:["char_laozi_scroll"]`、新机位/光照；重渲 108.3 s（10 图 + 5 `.blend`，`blender_five_07/08_go_*.png` 已查看：小棋枰/新座位/无卷轴正常）。
- **座位/节拍**：`GO_SEATS` 老聃 `[4.6,0.06,0.0] yaw 0`、孔丘 `[4.6,0.06,1.4] yaw π`；`STAGE_INIT["go"]` 老聃 `[3.05,0,0] yaw π/2`、孔丘 `[6.2,0,2.75] yaw −2.2`；`REACT_GESTURE_DELAY=0.80`、`REACT_SPEAK_DUR=0.95`、`REACT_NOD_DUR=0.55`；`REPLAY_AUTO_INTERVAL_MS=1600`；`GESTURE_DUR={bow 1.55, speak 1.4, nod 0.7, place 1.45, inspect 1.4, still 1.7}`。
- **前端**：`web/app.js` 删 `launchStone/flights/launchSkip` 等飞石逻辑；新增 `ARM/ARM_R_CFG/ARM_L_CFG/POLE_R/POLE_L/LAP_LEFT_PLACE/REST_POSE/solveTorsoForElbow/solveReachPose/solveArmIKLocal/makePlacePlan/samplePlace/goFxEvent/syncPrisoners/pendingCaptures/pendingPlaceSet({place,hold})/cancelGoPlacements` 等；`REST_SIT` 改由 IK 膝上解反推；`HAND_UNDER=0.090`、`HAND_CONTACT_Y=0.7205`、`HAND_HOVER_Y=0.8905`、`PILE_HAND_Y=0.320`；`GO3D={x0:4.384,z0:0.484,step:0.024,n:19,surfaceY:0.6205,stoneR:0.0115,stoneHalfY:0.010,restY:0.6305,topY:0.6405}`；`PRISONER={white:{x:4.09,z:0.44,dz:0.026},black:{x:5.11,z:0.96,dz:−0.026}}`；相机 `ACT_CONFIGS.go` 东席收近（bounds 6.15–7.05/0.15–1.25、start (6.95,0.7,yaw π/2,pitch −0.40)、四视角与锚点更新）；`goFx.prisoners.{white,black}`；`applyPayload` 收集 stage place 的 `idx/captured/color` 作 `extraSkip/extraPend`；`goFx.events` 调试环；`window.__journey` 暴露 `ARM/ARM_L_CFG/ARM_R_CFG/POLE_L/LAP_LEFT/LAP_LEFT_PLACE/REST_ARM_Q/REST_FORE_R_Q/solveArmIKLocal/solveReachPose/solveTorsoForElbow/makePlacePlan/samplePlace/PRISONER/goFx` 等。
- **关键排错**：① 收手 `upR` 原 z=0.24 使 `forearm_R` 扫进桌沿（−0.23 m）→ 改 z=膝正上方 0.21；② 末 0.22 s 前臂误 slerp 到 `Q_IDENTITY`（旧单段遗留）→ 改到 `REST_FORE_R_Q`；③ 掌心最低点压相邻棋子（−2.7 cm）→ `HAND_UNDER 0.052→0.090`；④ 孔丘左袖探到桌沿下（−8.2 cm）→ 落子时左手改 IK 到 `LAP_LEFT_PLACE=(0.28,0.76,0.14)`；⑤ `syncGoBoard` 曾删掉尚未拿起的提子 → `hold` 集合 + `extraPend`。
- **校验与实测**：`verify_sim.py` 8 组全 PASS（新增/更新：19 路边界不回绕与 `captured_points`；第 36 手 `dur=2.55, captured=[78]`；终局 23/23/46 + 提子 1/0；座位 0.0/1.4；反应 `delay 0.80/dur 0.95/0.55`）。`artifacts/static_clearance.mjs`：43 手静态 0 负间隙、`maxGap 0.00029`、`maxErr 0`。`artifacts/check_go_clearance.mjs` 逐帧：**1296 帧、0 次负间隙**（worstCount 0）、`maxGap 0.00017`、`maxErr 0`；最小间隙 +1.10 cm（孔丘 `forearm_R` 距相邻棋子顶）/ +1.67 cm（老聃 `forearm_R` 距棋子顶）/ +1.87 cm（下裳距蒲席），`forearm_L` ≥ +20.0 cm、头/躯干 ≥ +24 cm。事件计数：`{sync:1, begin:43, release:43, grab:1, deposit:1}`；终态 `board 46 / 3D 46`、提子堆 `{white:0, black:1}`、`captures {black:1, white:0}`、`lastRing 279`。
- **零成本走查**：`capture_journey.mjs`（8012，146.8 s）：23 张截图重拍；`FINAL TALLY {"evidenced":8,"inferred":6,"invented":4,"total":18}`、`complete=true`、`go moves=43`；`FINAL STAGE go` 老聃 `[4.6,0.06,0] yaw 0 sitting` / 孔丘 `[4.6,0.06,1.4] yaw π sitting`；`CONSOLE/PAGE ERRORS: 0`；`EXPECTED NO-KEY 503 RESPONSES: 1`。`act4_go_moves.png` 为第 12 手落子 `t≥0.60`（`updateLabels` 在 place 期间隐藏棋枰标签后重拍）；`act4_go_finished.png` 可见 3D 46 子、提子堆 1、面板黑 23/白 23/黑提白 1/白提黑 0、claim 段为空。最新一轮对弈口径走查的截图以第 5.10 节为准。
- **控制测试**：`artifacts/test_go_controls.mjs`：0 错误；4 连点后盘面 8/3D 4/pending 154 → `go_prev` +0.5 s：盘面 7/3D 7/pending null/lastRing 251 → +3 s 仍 7（无幽灵）→ `go_restart` 4/4/0 → `go_next` +2.2 s 5/5/lastRing 249。提子回退专项 `artifacts/test_capture_prev.mjs`（87.8 s，0 错误）：到第 36 手并等空闲后 `cursor 36 / board 39 / 3D 39 / has78 false / captures black1 / prisoners black1 / lastRing 79`；`go_prev` 到 35 并等空闲后 `cursor 35 / board 39 / 3D 39 / has78 true / has79 false / captures 0/0 / prisoners 0/0 / lastRing 39`；再 `go_next` 回到 36 恢复原状；`go_restart` → `cursor 0 / 4 / 4 / prisoners 0 / lastRing −1`。
- **真实调用**：六续阶段曾复拍 3 次（共 10,964 tokens / $0.001416，累计到 95 次）；随后统一对弈口径的最新复拍与累计见 5.10。
- **诚实边界**：两段刚体手臂（无腕/指、无袖摆物理）；IK 把手/前臂带到点并垂直下放/拿起，不是物理抓握；因棋枰缩小为真实比例且座位收近，才能手到 361 点；防穿模为顶点—高度几何检查；第四幕在模拟中呈现为老聃与孔丘的对弈，不声称史料记载了这盘棋。

### 5.10 第四幕统一为“老聃与孔丘对弈”口径（2026-12-28 最新）

- **界面/提示词**：第四幕副标题“对弈”；按钮「上一手 / 下一手 / 自动落子 / 从头重来」；进度“对弈 n / 43 手”；状态“对弈中 / 对弈已毕”；“观弈盘 · 盘制与来源（推/设）”“自动论道：孔老隔枰边弈边谈”；快速提问改为“这盘棋，先生观来‘弈’中何者为要？”“对弈可当游于艺否？”等；结果文案改为对弈口径。`journey._dialogue_context` 的 act 4 `state_note` 改为“十九道对弈：老聃执白、孔丘执黑……请以这盘棋对局者的身份，扣住当前盘面来谈‘弈之道’”；`agents.py` 改为【对弈论道】，删除旧记录口径与对局外说明，保留禁后世棋经/棋品/国手等词；`updateLabels` 在 place 手势期间隐藏棋枰浮标。
- **数据/证据**：`build_journey_data.py` 重写 `go-style` / `go-board` 元素与账本标签、幕文案（副标题“对弈”、`claim=""`、history/design 对弈口径），重跑 `build_journey_data.py` + `build_db.py`（25/36/39，账本 18 = 8/6/4）。`go-board` 标签为“老聃孔丘对弈一局（19 路 · 43 手）与落子交互”（设），`go-style` 为“汉魏 17 道与隋唐以后 19 道盘制、材质与棋风”（推），`go-game`（弈之存在）为据。`imported_game.json` 的 `provenance_note` 改为“仅含对局数据：盘大小、先手、座子与 43 手着法；不含对局者、年代、书名、评注、胜负等信息”。`verify_sim.py` 断言对弈上下文含“十九道对弈”等词且不含旧口径词汇与书名，8 组 PASS。
- **实测**：逐帧 1296 帧 0 负间隙、静态 43 手 `maxGap 0.00029 / maxErr 0` 不变（落子/提子逻辑与几何未改）。零成本走查 23 张截图重拍：`FINAL TALLY 8/6/4=18`、`go moves 43`、座位 `[4.6,0.06,0]`/`[4.6,0.06,1.4]` 均 sitting、0 页面错误、1 次预期 503；`act4_go_seated.png` 显示“庭院弈棋 · 对弈、对弈 0 / 43 手、自动落子”；`act4_go_finished.png` 显示 3D 46 子、提子堆 1、“对弈 43/43 手、黑 23 子、白 23 子、黑提白 1、白提黑 0、对弈已毕”。
- **真实调用（8013 正常 `.env`，`artifacts/capture_replay_real.mjs`，72.8 s，3 次，0 错误）**：第 20 手问老聃“这盘棋，先生观来‘弈’中何者为要？”（978.3 ms / 3,522 tokens / $0.000675）→“敬叔问弈之要。观此枰上黑白各十二，未提一子，势犹未分。吾以为弈不在争先，在处下留余；水不争而善胜，子不轻提而势自厚。”；自动论道老聃（1,823.6 ms / 3,668 tokens / $0.000670）“君言‘其争也君子’，善。然此枰上二十手，黑白各十二，未提一子。吾落子唯求不迫，如水流于隙；争者未必得，处下者势自厚。” → 孔丘（1,046.0 ms / 3,652 tokens / $0.000730）“先生言水不争而善胜，丘受教。然枰上黑白各十二，势犹未分；丘以为弈如射，揖让而升，争而不失其节，斯为君子之争。”；检索 PAS-29/31/32/21，`era_guard.rejected` 均 false；两轮自动时 rig 老聃 yaw 0.000 / 孔丘 yaw −3.142、`sit=1`。3 次共 10,842 tokens / $0.002074。
- **日志累计**：**162 次 / 549,199 tokens / $0.084270**；其中 95→159 的 64 次 / 233,828 tokens / $0.034476 为期间你在页面开启自动对话/自由演算产生的真实调用（go auto 60、luoyi world_step 4），本轮复拍 3 次为最后 10,842 tokens / $0.002074；全部 162 次越界拦截 0、屏蔽史料检索 0。`ui_go_philosophy_real.png`、`ui_go_auto_dialogue_real.png` 已重拍并查看。
- **诚实边界**：对弈口径是模拟呈现；盘制/材质/棋风为推，具体对局进程与交互为设，不声称史料记载了这盘棋；人物仍为两段刚体手臂，无腕/指与袖摆物理。

### 5.11 下棋时体型匹配：低棋桌 + 人物 0.74 缩放（2026-12-28 最新）

- **要求**：用户指出“下棋时的体型有点不匹配”。诊断：第四幕人物 1.0 缩放、仅根节点降 0.38 m，0.60 m 高棋桌 + 0.432 m 小枰前坐姿含冠约 1.9 m、肩高约 1.05 m；腿组压到 0.42 而躯干/头/手臂为站立尺寸，上下身比例失真。
- **人物缩放**（`web/app.js`）：`GO_RIG_SCALE=0.74`（庭院幕含走入/入席；`setupCharacterRigs / applyStageSnapshot` 设 `rig.root.scale`）；`GO_SIT_DROP=0.39875×0.74−0.002=0.293075`（`sitDropFor(key=currentActKey)`，仅 go 幕；其余幕 0.38；袍摆离席 2 mm）；`applySitTransform / applyStageSnapshot / updateRigs` 用新下降量；铭牌高度 `baseLift×0.74 − GO_SIT_DROP×sitBlend`。`makePlacePlan` 的 `toLocal` 与 `upR` 把世界目标除 `rig.root.scale`；`updateRigs` 把 FK 手心乘回缩放；`solveArmIKLocal` 迭代 5→12。修正过一处 `sitDropFor()` 无参默认返回 0.38 的 bug（导致静态测试里坐姿仍降 0.38 m）。
- **低棋桌/棋枰**（`code/build_five_scenes.py` 与 `web/app.js GO3D`）：石台 0..0.22；红漆托沿 `±0.29` 0.22..0.23；板面 `±0.26` 0.23..0.255；网格 0.255..0.268；九星 0.268..0.274；`GO3D={x0:4.384,z0:0.484,step:0.024,n:19,surfaceY:0.2755,stoneR:0.0115,stoneHalfY:0.010,restY:0.2855,topY:0.2955}`；金环 y 0.2715、脉冲 y 0.2725；`HAND_UNDER=0.068`、`HAND_CONTACT_Y=0.3535`、`HAND_HOVER_Y=0.5235`、`PILE_HAND_Y=0.298`、`prisonerSlot` y=0.23。重跑 `build_five_scenes.py`：4 GLB 109/105/185/152 KB + 16 `.bbmodel`。
- **座位/校验**：`GO_SEATS` 老聃 `[4.6,0.06,0.06] yaw0`、孔丘 `[4.6,0.06,1.34] yawπ`；`STAGE_INIT["go"]["laozi"]` z=0.06；锚点 `char_laozi [4.6,1.55,0.06]`、`char_confucius [4.6,1.59,1.34]`；`verify_sim.py` 座位断言同步，8 组 PASS。
- **Blender**：`blender_five_scenes.py` overrides 支持第 4 项缩放；go 幕 `char_laozi (4.6,0.06,0.06) 0.0 ×0.74`、`char_confucius (4.6,0.06,1.34) π ×0.74`；overview `g2b(8.2,2.25,2.0)→g2b(4.55,0.62,0.7)` 36 mm、closeup `g2b(6.5,1.5,0.72)→g2b(4.6,0.47,0.7)` 44 mm；重渲 **107.9 s**，10 图 + 5 `.blend` 更新；`blender_five_07/08_go_*.png` 已查看：低棋桌与 0.74 缩放站姿人物比例正常。
- **可达与防穿模**：静态 43 手 0 负间隙（最小 +3.18 cm）、`maxErr 0`；逐帧 **1288 帧、0 次负间隙**（`worstCount 0`）、`maxErr 0`；最小间隙 +2 mm（下裳—蒲席）、+6 mm（孔丘 `forearm_R`—相邻棋子顶）、老聃右前臂 +3.32 cm、左臂 +6.11 cm、躯干 +8.71 cm、头 ≥ +15.22 cm；事件 `{sync:1, begin:43, release:43, grab:1, deposit:1}`、终态 46 子/提子堆 1/`lastRing 279`。接触/提子帧 IK 残差 <0.3 mm；提子后收手过渡段 `maxGap 0.0723` 模型单位（约 5 cm，无持子回撤时对线性路点的偏差，不与物体相交）。
- **零成本走查**（`capture_journey.mjs`，8012）：142.8 s、23 图重拍、`FINAL TALLY 8/6/4=18`、`go moves 43`、`FINAL STAGE go` 座位 `[4.6,0.06,0.06]/[4.6,0.06,1.34]`、0 页面错误、1 次预期 503；`act4_go_seated/moves/finished.png` 已查看：人物与低棋桌/小枰比例协调。
- **真实调用**：对弈口径 + 体型匹配后的复拍 3 次见 README 最新累计；本项改动本身不新增调用逻辑。
- **诚实边界**：缩放只改庭院幕人物视觉体型，不改棋盘/场景尺寸；两段刚体手臂无腕/指/袖摆物理；坐姿下降与腿组缩放仍是近似；此前 5.9/5.10 与六续条目中的 0.6205/0.6305/0.6405、HAND_UNDER .090、0.60 m 棋桌、座位 0/1.4 等数值已被本条取代。

