# Research Journal

- [Design Document](../design/design_doc.md)
- [数据增补与重建步骤](../notes/pipeline.md)

## 2026-12-26

- 在 week-03 基础上将数据库升级为 schema v2：`facts` 保留永久 `id`、`date_original`、`date_rule`；`people`/`places` 增加 `original_form`、`normalization_rule`、证据页行；全部表/关联表补 `source_id`+`raw_line` 来源，标签加受控词备注。
- 编写一次性整理脚本生成 `sources/processed/name_normalizations.json`（72 人 + 142 地 = 214 条；用 zhconv 定位底本原字，对省称/庙号/合称等 13 条改用人工规则）。所有 `original_form` 均能在证据行逐字找到（214/214）。
- 重写 `code/build_db.py`：稳定 id 校验、拒绝丢弃旧 id、原子写临时库、全文引文核对、非精确日期备注强制检查、schema v2 建库（1030 业务行、14 外键）。
- 新增 `code/verify_db.py`：结构/行数/外键/引文/备注/名字原字/标签/关联来源检查 + 固定种子抽样输出。
- 固定种子 `20261226` 抽 20 条回查，发现并修复 4 类问题：F052 引文截断且缺《北史》“二旬”异文备注；F056 摘要多出“北阻珝”；29 条非精确纪年事实缺备注（补后 30/30 有备注）；人名/地名表缺原词与转换规则。记录写入 `research/outputs/verification_log.md`。
- 将问答技能压缩为渐进式入口 `skills/SKILL.md`（是什么/何时用/引用与无答案规则/按需文件指针），细节拆到 `research/references/schema.md`、`research/references/queries.md`、`research/references/date-name-rules.md`；维护流程拆到 `skills/database-curator/SKILL.md`，并指向 `research/notes/pipeline.md`。
- 建立评分表 `test/rubric.md`（六维 0–2 分）与 13 道测试题 `test/test_questions.md`（含离题、无答案、错误前提、要求联网、编造引文、日期/名字陷阱）；完成初版与改进后两轮评分（`test/test_results.md`，含逐题改进前后对照）。
- 按最终目录结构同步全部文档路径与相对链接：问答入口 `skills/SKILL.md`，参考文件 `research/references/`，pipeline `research/notes/pipeline.md`，测试 `test/`。
- 更新 `.gitignore`：缓存、密钥/环境文件不入 Git，`artifacts/great_wall.db` 随项目提交到 Git；重建命令与产物说明写入 README/artifacts/README/code/README；同步 `questions.md` 中已过时的交付说明。
- 复现命令：`python -X utf8 code/build_db.py` → `python -X utf8 code/verify_db.py`（0 错误）。

## week-05 更新（2026-12-26）

- 重构技能：`skills/SKILL.md` 改为短索引；新增 `skills/what-it-does.md`（答题流程）、`skills/how-to-maintain.md`（增补步骤）、`skills/principles.md`（硬规则）；删除重复的 `skills/database-curator/SKILL.md`，各文档互相指向而非重复。
- 新增 Web 应用：`code/server.py`（标准库 HTTP 服务器、只读 SQLite 检索、真实 DeepSeek Chat Completions 调用、缺少 key 时明确 503 不造假）与 `web/index.html`（单页“问档案 / 浏览数据库”）。
- 查阅官方 DeepSeek API 文档（2026-12-26）：`https://api-docs.deepseek.com/`、`/api/create-chat-completion/`、`/guides/thinking_mode/`、`/quick_start/error_codes/`；请求采用 `deepseek-flash` + `thinking: disabled`，key 从环境变量或 `.env` 读取。
- 本地验证：HTTP 页面与 `/api/meta`、`/api/search`、`/api/facts/F008`、缺 key `/api/ask` 503、非法请求 400/404、检索排序与前端 JS 语法；用本地桩服务器验证 DeepSeek 请求形状与错误路径。本机无 `DEEPSEEK_API_KEY`，线上真实调用待补测，记入 `questions.md` 第 15 条。
