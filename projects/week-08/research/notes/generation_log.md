# 生成与 API 提示词/成本日志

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
- `artifacts/logs/api_calls.jsonl` 已记录 **304 次真实 DeepSeek API 调用**（响应模型 `deepseek-flash`），累计 1,092,969 tokens，累计成本 **$0.198086**（单次约 $0.00030–$0.00056；截至 2026-12-29，该文件约 4.1 MB，已由 `.gitignore` 忽略）。真实输出示例：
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
