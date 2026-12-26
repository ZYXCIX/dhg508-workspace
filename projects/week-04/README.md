# 长城历史小型数据库 v2（Great Wall Historical Database）

## 数据库概览

- **数据库**：`great_wall.db`（项目根目录，SQLite 3，schema v2；由源数据本地重建，**已纳入 Git 跟踪**）
- **规模**：95 条事实、16 种史料、72 个人名/族名、142 个地名、66 个标签；业务表合计 **1030 行**；**14 个外键**（≥3 表、≥2 外键、≥200 行）
- **时间跨度**：战国（秦、赵、燕）→ 秦 → 西汉/新 → 东汉 → 北魏 → 北齐 → 隋 → 金 → 明 → 清（康熙三十年）
- **主题**：历代长城/边墙/塞围/界壕的修筑、修缮与停罢；役夫、费用、驻守、烽堠、敌台、关隘、九边制度；和亲、边界、互市与罢塞争议；史臣与帝王评价
- **事实底稿**：`sources/processed/great_wall_facts.json`（95 条，F001–F095 永久 id）
- **名字规范化**：`sources/processed/name_normalizations.json`（214 条：原文用字 + 规范名 + 转换规则 + 证据行）
- **原始史料**：`sources/raw/*.txt` 与 `sources/raw/manifest.json`（只读）
- **脚本**：`code/build_db.py`（原子建库与引文校验）、`code/verify_db.py`（全量校验 + 20 条随机抽样）
- **Agent 技能**：`skills/SKILL.md`（问答短入口）+ `research/references/`（按需阅读）+ `skills/database-curator/SKILL.md`（维护交接）
- **过程文档**：`research/notes/pipeline.md`（增补步骤）、`research/outputs/verification_log.md`（20 条回查）、`test/`（rubric 与测试）、`improvement-log.md`、`questions.md`

## 结构

```text
projects/week-04/
├── README.md
├── improvement-log.md                        # 因回答不好而改技能/数据的 7 条记录
├── questions.md                              # 未决问题
├── great_wall.db                             # SQLite 数据库（已纳入 Git 跟踪）
├── .gitignore                                # 忽略密钥/缓存/artifacts 产物（显式放行 great_wall.db）
├── skills/
│   ├── SKILL.md                              # 问答短入口：是什么/何时用/引用/无答案/按需文件指针
│   └── database-curator/SKILL.md             # 新增/修订数据技能（交回 great-wall-archivist）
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
│   └── README.md                             # 其他生成产物目录（默认被 Git 忽略）
├── code/
│   ├── README.md
│   ├── build_db.py                           # 稳定 id + 原子重建 + 引文校验
│   └── verify_db.py                          # 结构/来源/原字/备注校验 + 抽样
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

- `build_db.py` 先核对全部引文、日期规则、非精确纪年备注、id 唯一性与旧 id 保留，然后在临时库建表并通过完整性与外键检查后原子替换根目录 `great_wall.db`；失败不会破坏旧库。
- 新增事实：编辑 `great_wall_facts.json`（下一个 id 为 `F096`，不得重编号旧行）→ 新名字同步 `name_normalizations.json` → 重跑上述命令。完整步骤见 [`research/notes/pipeline.md`](research/notes/pipeline.md)。
- 当前构建结果：95/95 引文匹配底本行；214/214 原文用字匹配证据行；`integrity_check=ok`；外键错误 0；业务行 1030。
- 若重建了数据库，请把更新后的根目录 `great_wall.db` 一并提交，避免仓库版本与源数据/脚本不一致。

## 怎么用（问答）

按 [`skills/SKILL.md`](skills/SKILL.md) 流程，用 Python 标准库直接查询：

```python
import sqlite3

conn = sqlite3.connect("great_wall.db")
conn.row_factory = sqlite3.Row
for r in conn.execute(
    """SELECT id, date_text, summary, citation, raw_line
       FROM v_facts_full
       WHERE summary LIKE ? OR quote LIKE ?
          OR COALESCE(names,'') LIKE ? OR COALESCE(places,'') LIKE ?
       ORDER BY id LIMIT 5""",
    ("%蒙恬%",) * 4,
):
    print(r["id"], r["date_text"], r["summary"], r["citation"], r["raw_line"])
```

常用表/列与 SQL 见 `research/references/schema.md`、`research/references/queries.md`；日期与名字规则见 `research/references/date-name-rules.md`。

## 引用格式

每条陈述附 `[F### · 《书名》卷次《篇名》]`；追问出处时给出 `id`、`citation`、`locator`、`raw_file:raw_line`、`quote`（直接引用只能逐字使用数据库 `quote` 字段）。库内无答案时回答“数据库中暂未收录相关记载”，不编造、不联网硬答、不把未决问题当定论。
