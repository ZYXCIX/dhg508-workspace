# 长城历史小型数据库（Great Wall Historical Mini Database）

## 数据库概览

- **数据库**：`great_wall.db`（SQLite 3，位于项目根目录，已允许提交进 Git）
- **规模**：95 条事实、16 种史料、72 个人名/族名、142 个地名、66 个标签
- **时间跨度**：战国（秦、赵、燕）→ 秦 → 西汉/新 → 东汉 → 北魏 → 北齐 → 隋 → 金 → 明 → 清（康熙三十年）
- **主题**：历代长城/边墙/塞围/界壕的修筑、修缮与停罢；役夫、费用、驻守、烽堠、敌台、关隘、九边制度；和亲、边界、互市与罢塞争议；史臣与帝王评价
- **事实源**：`sources/processed/great_wall_facts.json`
- **原始史料**：`sources/raw/*.txt` 与 `sources/raw/manifest.json`
- **构建脚本**：`code/build_db.py`
- **Agent 规范**：`SKILL.md`；未决问题：`questions.md`

## 结构

```text
projects/week-03/
├── README.md                              # 本文件
├── SKILL.md                               # agent 行为规范
├── questions.md                           # 未决问题
├── great_wall.db                          # SQLite 数据库（已纳入 Git 跟踪）
├── artifacts/
│   └── README.md                          # artifacts 说明（其余生成产物被忽略）
├── code/
│   ├── README.md
│   └── build_db.py                        # 建库 + 引文校验
├── research/
│   ├── design/design_doc.md
│   ├── journal/research_journal.md
│   ├── drafts/ · notes/ · references/
│   └── outputs/verification_log.txt       # 既有抽样回查记录
├── sources/
│   ├── raw/                               # 16 种原始史料 + manifest.json
│   └── processed/great_wall_facts.json    # 95 条结构化事实
```

**数据库结构**

- `facts`：主表，字段包括 `id`、`date_text`、`year_start/year_end`、`date_precision`、`period`、`summary`、`quote`、`source_id`、`locator`、`raw_line`
- `sources`：史料元数据（书名、卷次、作者、URL、修订号、原始文件、SHA-256）
- `people` / `places` / `tags` 及 `fact_people` / `fact_places` / `fact_tags`：实体与关联表
- `v_facts_full`：事实 + 出处 + 人名 + 地名 + 标签的合并视图
- `facts_fts`：FTS5 trigram 全文索引；`db_meta`：构建信息

**已收录史料（16 种）**

- 《史记》：《匈奴列传》《秦始皇本纪》《蒙恬列传》
- 《汉书》：《匈奴传上》《匈奴传下》
- 《后汉书》：《乌桓鲜卑列传》
- 《魏书》：《太宗纪》《世祖纪下》
- 《北史》：《齐本纪中》
- 《隋书》：《高祖纪上》《炀帝纪上》
- 《金史》：《内族襄传》
- 《明史》：《兵志三·边防》《余子俊传》《戚继光传》
- 《清圣祖实录》卷一五〇（康熙三十年四月）

## 方法

1. **收集史料**：从中文维基文库点校本抓取原始文本，存入 `sources/raw/`；`manifest.json` 记录修订号、永久链接、抓取时间与 SHA-256。
2. **抽取事实**：逐条整理为 `sources/processed/great_wall_facts.json`，每条含日期、摘要、原文引文、人名/地名、出处与主题标签。
3. **建库校验**：运行 `code/build_db.py`；脚本逐条核对 `quote` 是否能在原始底本中逐字找到（自动忽略维基标记与夹注），不匹配则构建失败。
4. **重建命令**：

```powershell
python -X utf8 code/build_db.py
```

脚本会重建项目根目录的 `great_wall.db`，并在构建时逐条校验引文。新增事实只需编辑 `great_wall_facts.json` 后重跑该命令。

## 怎么用

用 Python 内置 `sqlite3` 直接查询（在项目根目录运行）：

```python
import sqlite3

conn = sqlite3.connect("great_wall.db")
conn.row_factory = sqlite3.Row

# 关键词检索
q = "%蒙恬%"
rows = conn.execute(
    """SELECT id, date_text, summary, citation, raw_line
       FROM v_facts_full
       WHERE summary LIKE ? OR quote LIKE ?
          OR COALESCE(names,'') LIKE ? OR COALESCE(places,'') LIKE ?
          OR COALESCE(tags,'') LIKE ?
       ORDER BY id LIMIT 5""",
    (q, q, q, q, q),
).fetchall()
for r in rows:
    print(r["id"], r["date_text"], r["summary"], "—", r["citation"], f"L{r['raw_line']}")
```

常用 SQL：

```sql
-- 按时期
SELECT id, date_text, summary, citation, raw_line
FROM v_facts_full WHERE period = '明' ORDER BY year_start;

-- 按地名 / 人名 / 标签
SELECT id, summary, citation, raw_line FROM v_facts_full WHERE places LIKE '%居庸关%';
SELECT id, summary, citation, raw_line FROM v_facts_full WHERE names LIKE '%戚继光%';
SELECT id, summary, citation, raw_line FROM v_facts_full WHERE tags LIKE '%徭役%';

-- 单条完整记录（含出处底本与链接）
SELECT f.*, s.citation, s.raw_file, s.url
FROM facts f JOIN sources s ON s.source_id = f.source_id
WHERE f.id = 'F008';
```

也可用 DB Browser for SQLite、VS Code SQLite Viewer 直接打开项目根目录的 `great_wall.db`。将 `SKILL.md` 作为系统提示词交给 agent 时，agent 会按“先查库、逐条引用、附原文定位”的规则回答。

## 大文件与 Git

- `.gitignore` 一般忽略 `artifacts/**`、`*.db`、`*.sqlite` 等生成产物，但通过 `!great_wall.db` 明确允许根目录的 `great_wall.db` 进入 Git 跟踪。
- `sources/raw/*.txt` 与 `sources/processed/great_wall_facts.json` 体积小，作为研究记录保留入库。
- 不写入任何 API key 或敏感信息。
