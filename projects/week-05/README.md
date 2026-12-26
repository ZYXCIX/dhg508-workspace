# 长城历史小型数据库 v2 与档案应用（Great Wall Historical Database）

## 数据库概览

- **数据库**：`artifacts/great_wall.db`（SQLite 3，schema v2；由源数据本地重建，**不入 Git**）
- **规模**：95 条事实、16 种史料、72 个人名/族名、142 个地名、66 个标签；业务表合计 **1030 行**；**14 个外键**（≥3 表、≥2 外键、≥200 行）
- **时间跨度**：战国（秦、赵、燕）→ 秦 → 西汉/新 → 东汉 → 北魏 → 北齐 → 隋 → 金 → 明 → 清（康熙三十年）
- **主题**：历代长城/边墙/塞围/界壕的修筑、修缮与停罢；役夫、费用、驻守、烽堠、敌台、关隘、九边制度；和亲、边界、互市与罢塞争议；史臣与帝王评价
- **事实底稿**：`sources/processed/great_wall_facts.json`（95 条，F001–F095 永久 id）
- **名字规范化**：`sources/processed/name_normalizations.json`（214 条：原文用字 + 规范名 + 转换规则 + 证据行）
- **原始史料**：`sources/raw/*.txt` 与 `sources/raw/manifest.json`（只读）
- **脚本**：`code/build_db.py`（原子建库与引文校验）、`code/verify_db.py`（全量校验 + 20 条随机抽样）、`code/server.py`（Web 服务器 + 真实 DeepSeek 调用）
- **Web 应用**：`code/server.py` + `code/web/index.html`（单页 HTML/CSS/JS），数据库在 SQLite 后面，问答走真实 DeepSeek Chat Completions API
- **Agent 技能**：`skills/SKILL.md`（短索引）→ `skills/what-it-does.md`（如何答题）、`skills/how-to-maintain.md`（如何增补）、`skills/principles.md`（始终成立的原则）；细节参考在 `research/references/`
- **过程文档**：`research/notes/pipeline.md`（增补步骤）、`research/outputs/verification_log.md`（20 条回查）、`test/`（rubric 与测试）、`improvement-log.md`、`questions.md`

## 结构

```text
projects/week-06/
├── README.md
├── improvement-log.md                        # 因回答不好而改技能/数据的 7 条记录
├── questions.md                              # 未决问题（含 week-06 应用未决项）
├── .gitignore                                # 忽略数据库/密钥/缓存/大文件
├── skills/
│   ├── SKILL.md                              # 短索引：哪个任务读哪份文件
│   ├── what-it-does.md                       # 如何用数据库回答问题
│   ├── how-to-maintain.md                    # 新增/修订材料的步骤
│   └── principles.md                         # 始终成立的少数规则
├── research/
│   ├── notes/pipeline.md                     # 增补与重建步骤
│   ├── references/
│   │   ├── schema.md                         # 表、列、视图、来源口径
│   │   ├── queries.md                        # 示例 SQL
│   │   └── date-name-rules.md                # 日期换算、名字规范化、异文/术语口径
│   ├── design/design_doc.md
│   ├── journal/research_journal.md
│   └── outputs/
│       ├── verification_log.md               # 20 条随机回查：错误、原因、修复
│       └── sample_check_auto.txt             # 20 条样本自动输出（seed=20261226）
├── test/
│   ├── rubric.md                             # 六维评分表
│   ├── test_questions.md                     # 13 道测试题
│   └── test_results.md                       # 逐题评分与改进前后对照
├── artifacts/
│   ├── README.md
│   └── great_wall.db                         # 生成数据库（.gitignore 忽略）
├── code/
│   ├── README.md
│   ├── build_db.py                           # 稳定 id + 原子重建 + 引文校验
│   ├── verify_db.py                          # 结构/来源/原字/备注校验 + 抽样
│   ├── server.py                             # Python 服务器 + 检索 + DeepSeek 调用
│   └── web/index.html                        # 单页应用（问档案 + 浏览数据库）
└── sources/
    ├── raw/                                  # 16 种原始史料 + manifest.json
    └── processed/{great_wall_facts.json,name_normalizations.json}
```

## 重建与校验

在项目根目录运行：

```powershell
python -X utf8 code/build_db.py
python -X utf8 code/verify_db.py
python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
```

- `build_db.py` 先核对全部引文、日期规则、非精确纪年备注、id 唯一性与旧 id 保留，然后在临时库建表并通过完整性与外键检查后原子替换 `artifacts/great_wall.db`；失败不会破坏旧库。
- 新增事实：编辑 `great_wall_facts.json`（下一个 id 为 `F096`，不得重编号旧行）→ 新名字同步 `name_normalizations.json` → 重跑上述命令。完整步骤见 [`skills/how-to-maintain.md`](skills/how-to-maintain.md) 与 [`research/notes/pipeline.md`](research/notes/pipeline.md)。
- 当前构建结果：95/95 引文匹配底本行；214/214 原文用字匹配证据行；`integrity_check=ok`；外键错误 0；业务行 1030。

## 小型应用（Web）

应用由 **Python 服务器** `code/server.py`（标准库 `http.server` + `sqlite3`，数据库只读打开）和 **一个网页** `code/web/index.html`（纯 HTML/CSS/JS，无外部依赖）组成。

功能：

- **问档案**：服务器先从 SQLite 检索相关史实（人名/地名/时期/标签/关键词/名字规范化别名；可选 `zhconv` 做繁简匹配，缺失时自动降级），把命中条目和 `questions.md` 作为上下文，再调用真实 DeepSeek API 生成回答；页面显示实际检索动作与命中数、回答、引用核对、用量，以及可展开核对原文/出处/底本行号的档案卡片。
- **浏览数据库**：按关键词或时期检索全部 95 条事实；点击「原文与规范化」查看引文、出处、底本行号、备注，以及人名/地名的规范名与原文用字对照。
- **HTTP API**：
  - `GET /api/meta` — 计数、时期分布、DeepSeek 是否已配置
  - `GET /api/search?q=&period=&limit=` — 只读检索
  - `GET /api/facts/<id>` — 单条事实全文 + 名字规范化
  - `POST /api/ask` — `{"question": "..."}`；检索 SQLite → 真实 DeepSeek Chat Completions 调用

### 启动

在项目根目录：

```powershell
# 1) 若数据库尚未生成
python -X utf8 code/build_db.py

# 2) 配置 DeepSeek API key（二选一；不要提交到 Git）
$env:DEEPSEEK_API_KEY = "sk-..."
# 或在项目根目录新建 .env（已被 .gitignore 忽略）：
# DEEPSEEK_API_KEY=sk-...

# 3) 启动服务器（默认只监听本机 127.0.0.1:8000）
python -X utf8 code/server.py
```

浏览器打开 <http://127.0.0.1:8000>。可选环境变量：`DEEPSEEK_MODEL`（默认 `deepseek-flash`）、`DEEPSEEK_THINKING`（默认 `disabled`，可设 `enabled`）、`DEEPSEEK_REASONING_EFFORT`（`low`/`high`/`max`）、`DEEPSEEK_BASE_URL`（默认 `https://api.deepseek.com`）。

未配置 `DEEPSEEK_API_KEY` 时，**浏览数据库仍可用**；`/api/ask` 会返回 `503 missing_api_key` 并在页面提示配置方法，**不会用假响应/夹具冒充真实调用**。

### 真实 DeepSeek 调用

按官方文档（2026-12-26 查阅）实现：

- 官方入口：<https://api-docs.deepseek.com/>；Chat Completions 参考：<https://api-docs.deepseek.com/api/create-chat-completion/>；思考模式：<https://api-docs.deepseek.com/guides/thinking_mode/>；错误码：<https://api-docs.deepseek.com/quick_start/error_codes/>
- 请求：`POST https://api.deepseek.com/chat/completions`，`Authorization: Bearer $DEEPSEEK_API_KEY`，`Content-Type: application/json`
- 请求体：`model: "deepseek-flash"`、`messages`（`system` 为档案员规则，`user` 为用户问题 + 数据库检索结果 + 未决问题）、`thinking: {"type": "disabled"}`、`temperature: 0.2`、`max_tokens: 2048`、`stream: false`
- API key 仅在服务器端读取环境变量 / `.env`，不会写入网页或仓库；上游错误按状态码给出中文提示，不泄露 key。
- 检索上下文只来自本地 SQLite；模型回答仍可能出现偏差，页面通过档案卡片与未知引用提示提醒核对原文。未配置 key 时的真实验证与检索局限见 [`questions.md`](questions.md) 第 15 条。

## 怎么用（问答技能）

技能已重构为“短索引 + 三类文档”：

1. [`skills/SKILL.md`](skills/SKILL.md)：短索引，只告诉你“哪个任务读哪份文件”。
2. [`skills/what-it-does.md`](skills/what-it-does.md)：如何查库、引用、处理无答案/错误前提/不确定与异说。
3. [`skills/how-to-maintain.md`](skills/how-to-maintain.md)：新增一条事实的逐步操作与修订流程。
4. [`skills/principles.md`](skills/principles.md)：只依据本地库、可核对引用、保留不确定、id 稳定、交付卫生等始终成立的规则。

细节按需查阅 [`research/references/schema.md`](research/references/schema.md)、[`queries.md`](research/references/queries.md)、[`date-name-rules.md`](research/references/date-name-rules.md)，未决问题见 [`questions.md`](questions.md)。

## 引用格式

每条陈述附 `[F### · 《书名》卷次《篇名》]`；追问出处时给出 `id`、`citation`、`locator`、`raw_file:raw_line`、`quote`（直接引用只能逐字使用数据库 `quote` 字段）。库内无答案时回答“数据库中暂未收录相关记载”，不编造、不联网硬答、不把未决问题当定论。
