# 数据增补与重建步骤（Pipeline）

本文档说明如何向长城数据库追加新史料/事实，同时不改动旧 id、不破坏旧行。所有命令在项目根目录 `projects/week-05` 运行。短步骤与规则见 [`skills/how-to-maintain.md`](../../skills/how-to-maintain.md) 和 [`skills/principles.md`](../../skills/principles.md)，本文档保留完整字段说明与检查清单。

## 目录与唯一底稿

| 路径 | 作用 | 是否手改 |
|---|---|---|
| `sources/raw/*.txt`、`sources/raw/manifest.json` | 原始底本与清单（URL、修订号、SHA-256）；原始文本只读 | 新增文件/追加清单，不改旧文件 |
| `sources/processed/great_wall_facts.json` | 唯一事实底稿（含固定 `id`、日期原词、换算规则、`notes`） | 是 |
| `sources/processed/name_normalizations.json` | 人名/地名原文用字、规范名、转换规则、证据行 | 是（新名字必须加） |
| `code/build_db.py` | 原子重建 `artifacts/great_wall.db`（写临时库→校验→替换） | 否（除非改结构） |
| `code/verify_db.py` | 结构/外键/来源/原文用字/引文/备注检查 + 抽样输出 | 否 |
| `artifacts/great_wall.db` | 生成数据库（`.gitignore` 忽略，不入 Git） | 否（重建生成） |
| `web/index.html` | 单页 Web 应用（问档案 + 浏览数据库），由 `code/server.py` 提供 | 否（除非改前端） |
| `skills/SKILL.md`（索引）、`what-it-does.md`、`how-to-maintain.md`、`principles.md` 与 `research/references/*.md` | 问答/参考/维护技能 | 结构或计数变化时同步 |
| `test/`、`research/outputs/` | 评测题/评分/结果与抽样回查记录 | 每次评测或抽检后更新 |

## 新增一条事实（标准 6 步）

1. **备料**：把新原始文本放入 `sources/raw/<new_file>.txt`；在 `sources/raw/manifest.json` 记账（`file`、`sha256`、`source`、`revid`、`permalink`、`retrieved_utc`）。若为新书，在 `great_wall_facts.json` 的 `sources` 加 `source_id`（该书引用格式、work、chapter、author、period、license_note）。
2. **追加事实**：在 `great_wall_facts.json` 的 `facts` 数组**末尾**追加对象：
   - `id`：取当前最大 id + 1（当前最后一个为 `F095`，下一条为 `F096`）。**已有 id 永不改动、不重排、不删除**。
   - `date_text`（原词+括注）、`date_original`（去括注原词）、`year_start`/`year_end`（负数=公元前，未知填 `null`）、`date_precision`（`year`/`reign`/`circa`/`era`/`undated`）、`date_rule`（如何换算/定位）、`period`、`summary`（不超出原文及同段上下文）。
   - `quote`：从该 `raw_file` 逐字复制的原文片段（不含维基标记；繁体底本保留原字）。
   - `source_id`、`locator`（卷次篇名）。
   - `names`/`places`（规范简体名列表）、`tags`（受控主题词）。
   - `notes`：凡 `date_precision != 'year'`、有异文/异说/推定/上下文补足，必须写明；无则 `null`。
3. **补名字规范化**：对事实里每个首次出现的人名/地名，在 `name_normalizations.json` 的 `entries` 追加一条：
   - `kind`: `"person"` 或 `"place"`
   - `normalized`: 与事实中名字完全一致
   - `original_form`: 底本该名字的原文用字（必须逐字出现在 `source_id` 的 `raw_line` 行中）
   - `normalization_rule`: 转换方法（如 `繁体/异体转规范简体（zhconv zh-cn）：...`、省称补全、庙号规范化、去标点合并）
   - `source_id`, `raw_line`（证据行，从 1 起）、`notes`（可为 `null`）
   缺条目时构建会列出缺少的名字并失败。
4. **重建**：
   ```powershell
   python -X utf8 code/build_db.py
   ```
   脚本会先验证全部引文、日期规则、非精确纪年备注、id 唯一性、旧 id 是否全部保留，然后在 `artifacts/great_wall.db.tmp` 建库并检查完整性与外键，全部通过才替换正式库；任何失败旧库保持不变，不会出现半成品。
5. **校验**：
   ```powershell
   python -X utf8 code/verify_db.py
   ```
   检查：核心表 ≥8、外键数 ≥2、总行数 ≥200、`integrity_check`/`foreign_key_check`、每条 fact 的 quote 是否在 `raw_line` 行、非精确日期是否有 `notes`、每个人名/地名的 `original_form` 是否逐字出现在其证据行、每个 tag 是否有来源+说明、关联表来源是否与事实一致。
6. **抽样回查（每次较大增补后）**：
   ```powershell
   python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
   ```
   将 20 条随机结果与原底本人工核对（引文、行号、摘要、日期、名字、备注）；发现错误按下一节记录并修复。

## 修订已有事实

- 只改有问题的字段（如摘要、引文、日期规则、备注），保留 `id` 不变。
- 任何“因回答/核对发现的错误”都要在 `research/outputs/verification_log.md`（数据错误）或 `test/test_results.md`（回答质量改进前后对照）追加记录：问题/原答案、错在哪、改了什么、改后答案/校验结果。
- 新出现的未决问题追加到 `questions.md`，回答中不得当作定论。

## 增补检查清单

- [ ] 原始底本在 `sources/raw/` 只读保留并登记 `manifest.json`
- [ ] 新事实 id 递增且唯一，旧 id 未变
- [ ] `quote` 能在底本行逐字找到；`date_original` 与 `date_rule` 齐全
- [ ] 非精确日期、异文、异说均已写 `notes`
- [ ] 新人物/地名均有 `original_form` + `normalization_rule` + 证据行
- [ ] `python -X utf8 code/build_db.py` 成功
- [ ] `python -X utf8 code/verify_db.py` 零错误
- [ ] 抽样 20 条回查并记录
- [ ] `skills/` 索引与三类文档、`research/references/` 的计数与说明如受影响已同步
- [ ] `test/` 中的题目、评分与改进前后对照如受影响已更新
- [ ] 数据库、API key 等未加入 Git

## 当前构建快照

- 2026-12-26：schema v2，`F001`–`F095`（95 条事实），16 种史料，72 人，142 地，66 标签；业务表 1030 行；外键 14；引文 95/95 通过底本核对。
