# 长城历史小型数据库（Great Wall Historical Mini Database）

## 数据库概览

- **数据库**：`artifacts/great_wall.db`（SQLite 3，本地生成，已被 `.gitignore` 忽略）
- **规模**：95 条事实、16 种史料、72 个人名/族名、142 个地名、66 个标签
- **时间跨度**：战国（秦、赵、燕）→ 秦 → 西汉/新 → 东汉 → 北魏 → 北齐 → 隋 → 金 → 明 → 清（康熙三十年）
- **主题**：历代长城/边墙/塞围/界壕的修筑、修缮与停罢；役夫、费用、驻守、烽堠、敌台、关隘、九边制度；和亲、边界、互市与罢塞争议；史臣与帝王评价
- **事实源**：`sources/processed/great_wall_facts.json`
- **原始史料**：`sources/raw/*.txt` 与 `sources/raw/manifest.json`
- **构建脚本**：`code/build_db.py`
- **Agent 规范**：`skill.md`；未决问题：`questions.md`

## 结构

```text
projects/week-03/
├── README.md                              # 本文件
├── skill.md                               # agent 行为规范
├── questions.md                           # 未决问题
├── artifacts/
│   ├── README.md
│   └── great_wall.db                      # SQLite 数据库（gitignored）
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

## 方法

1. **收集史料**：从中文维基文库点校本抓取原始文本，存入 `sources/raw/`；`manifest.json` 记录修订号、永久链接、抓取时间与 SHA-256。
2. **抽取事实**：逐条整理为 `sources/processed/great_wall_facts.json`，每条含日期、摘要、原文引文、人名/地名、出处与主题标签。
3. **建库校验**：运行 `code/build_db.py`；脚本逐条核对 `quote` 是否能在原始底本中逐字找到（自动忽略维基标记与夹注），不匹配则构建失败。
4. **重建命令**：

```powershell
python -X utf8 code/build_db.py
```

脚本会重建 `artifacts/great_wall.db` 并生成 `artifacts/db_build_report.json`（校验摘要，gitignored）。新增事实只需编辑 `great_wall_facts.json` 后重跑该命令。

## 怎么用

用 Python 内置 `sqlite3` 直接查询（在项目根目录运行）：

```python
import sqlite3

conn = sqlite3.connect("artifacts/great_wall.db")
conn.row_factory = sqlite3.Row

## 大文件与 Git

- `.gitignore` 忽略 `artifacts/**`、`*.db`、`*.sqlite` 等生成产物；`great_wall.db` 与 `db_build_report.json` 不提交 Git。
- `sources/raw/*.txt` 与 `sources/processed/great_wall_facts.json` 体积小，作为研究记录保留入库。
- 不写入任何 API key 或敏感信息。
