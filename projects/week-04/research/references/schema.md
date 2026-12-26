# 数据库结构（schema v2）

数据库文件：`great_wall.db`（由 `code/build_db.py` 从 `sources/processed/` 与 `sources/raw/` 生成；已在 `.gitignore` 中显式放行并纳入 Git，重建后需同步提交）。

## 核心表（行数为当前构建值，以 `db_meta` 为准）

| 表 | 行数 | 主键 | 外键 | 一行代表什么 |
|---|---:|---|---|---|
| `sources` | 16 | `source_id` | — | 一种史料（书名、卷篇、作者、底本文件、永久链接、修订号、SHA-256） |
| `facts` | 95 | `id`（`F001`…，永久不重编号） | `source_id → sources` | 一条史实：日期原词与换算、摘要、原文引文、出处卷篇与底本行号、备注 |
| `people` | 72 | `person_id` | `source_id → sources` | 规范化人名/族名，同时保存 `original_form`、`normalization_rule`、证据页行 |
| `places` | 142 | `place_id` | `source_id → sources` | 规范化地名/关塞名，同时保存 `original_form`、`normalization_rule`、证据页行 |
| `tags` | 66 | `tag_id` | `source_id → sources` | 受控主题词（非史料原词；来源为首见事实所在行） |
| `fact_people` | 137 | (`fact_id`,`person_id`) | → `facts`、`people`、`sources` | 事实—人名关联，带来源与底本行号 |
| `fact_places` | 216 | (`fact_id`,`place_id`) | → `facts`、`places`、`sources` | 事实—地名关联，带来源与底本行号 |
| `fact_tags` | 286 | (`fact_id`,`tag_id`) | → `facts`、`tags`、`sources` | 事实—标签关联，带来源与底本行号 |
| `db_meta` | 10 | `key` | — | 构建元信息（schema 版本、计数、校验状态、构建时间） |

合计业务数据 1030 行（不含 `db_meta`、FTS 内部表）。

## 每条来源怎么读

- **史料（document）**：`facts.source_id` → `sources.citation` / `work` / `chapter` / `raw_file` / `url`。
- **卷/篇（page/chapter）**：`facts.locator`。
- **底本页码（line）**：`facts.raw_line`，即 `sources/raw/<raw_file>` 中从 1 开始的行号。
- **原文**：`facts.quote`，必须能在 `raw_line` 对应行中（去除维基标记后）逐字找到。
- **不确定性**：`facts.notes`。所有 `date_precision != 'year'` 的事实都必有说明；异文、互见异说和推定也在 `notes` 中。`people`/`places` 的 `notes` 记录省称、庙号等特殊情况；`tags.notes` 说明其为受控词。
- **关联表**：`fact_people` / `fact_places` / `fact_tags` 每行也有 `source_id`、`raw_line`，且必须与对应事实一致（`verify_db.py` 检查）。

## `facts` 的关键列

| 列 | 含义 |
|---|---|
| `date_text` | 展示用日期（原词 + 括注换算年份），如 `始皇三十二年（前215）` |
| `date_original` | 去掉编者括注后的原词，如 `始皇三十二年`；无纪年时如 `战国时期` |
| `year_start`, `year_end` | 规范年份，负数=公元前；范围越界不代表精确年份 |
| `date_precision` | `year`（精确到年）、`reign`（在位/叙事范围）、`circa`（约数/推定区间）、`era`（时期/年号定位）、`undated`（原文无纪年） |
| `date_rule` | 该行日期如何从原词换算/定位的说明 |
| `summary` | 现代汉语摘要；不得超出该条原文及同段上下文 |
| `quote` | 原文摘录（繁体底本用字），用于逐字核对 |
| `source_id`, `locator`, `raw_line` | 出处三件套 |
| `notes` | 不确定性、异文、异说；无则为 NULL |

## 名字规范化怎么存

`people` / `places` 每行并列保存：

- `name`：规范名（简体通行名）
- `original_form`：底本原文用字，必须逐字出现在 `source_id` 的 `raw_line` 行中（`verify_db.py` 检查）
- `normalization_rule`：转换方法与理由
- `source_id`, `raw_line`：原始用字的证据行
- `notes`：补充说明（可为空）

例：`完颜襄` ← 原文「襄」（省称补全）；`朱权` ← 原文「權」（省称+繁简）；`宣大边墙` ← 原文「宣、大邊牆」（去顿号合并）；`余子俊` ← 原文「餘子俊」（繁简/异体转规范）。

## 视图与检索

- `v_facts_full`：事实 + 出处 + 顿号连接的人名/地名/标签 + `notes`。
- `v_name_normalizations`：人名/地名规范化对照（`kind`, `normalized_name`, `original_form`, `normalization_rule`, `source_id`, `citation`, `raw_line`, `notes`）。
- `facts_fts`：FTS5 trigram 索引（`fact_id`, `summary`, `quote`, `names`, `places`），可用于长关键词匹配；简单查询直接 `LIKE` 即可。

## 来源文件

- `sources/processed/great_wall_facts.json`：95 条事实（含永久 `id`、`date_original`、`date_rule`、`notes`）+ 来源元信息；唯一事实底稿。
- `sources/processed/name_normalizations.json`：214 条人名/地名规范化对照（72 人 + 142 地）。
- `sources/raw/*.txt` + `sources/raw/manifest.json`：16 种原始底本及修订号/永久链接/SHA-256；只读，不改原件。
