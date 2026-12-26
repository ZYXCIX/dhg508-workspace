# 查询示例

在项目根目录 `projects/week-05` 运行。所有查询只用 Python 标准库 `sqlite3`；默认只读数据库，不执行 `INSERT/UPDATE/DELETE`。答题步骤见 [`../../skills/what-it-does.md`](../../skills/what-it-does.md)，规则见 [`../../skills/principles.md`](../../skills/principles.md)。完整用法：

```python
import sqlite3
conn = sqlite3.connect("artifacts/great_wall.db")
conn.row_factory = sqlite3.Row
rows = conn.execute("SELECT id, date_text, summary, citation FROM v_facts_full WHERE period = ? ORDER BY year_start", ("明",)).fetchall()
for r in rows:
    print(r["id"], r["date_text"], r["summary"], r["citation"])
```

`artifacts/great_wall.db` 不存在时先运行 `python -X utf8 code/build_db.py`。

## 1. 概览与计数

```sql
SELECT period, COUNT(*) AS n FROM facts GROUP BY period ORDER BY n DESC;
SELECT COUNT(*) AS facts, COUNT(DISTINCT source_id) AS sources FROM facts;
SELECT COUNT(*) AS name_normalization_rows FROM v_name_normalizations;
```

## 2. 关键词（摘要、原文、人名、地名、标签）

```sql
SELECT id, date_text, period, summary, citation, raw_line
FROM v_facts_full
WHERE summary LIKE ? OR quote LIKE ?
   OR COALESCE(names,'') LIKE ? OR COALESCE(places,'') LIKE ?
   OR COALESCE(tags,'') LIKE ?
ORDER BY id LIMIT 5;
```

参数均为 `%关键词%`。需要全部结果时去掉 `LIMIT`，并说明命中数。

## 3. 按时期 / 人物 / 地点 / 标签 / 年份

```sql
-- 时期
SELECT id, date_text, summary, citation, raw_line
FROM v_facts_full WHERE period = '明' ORDER BY year_start;

-- 人名（规范名，简体）
SELECT f.id, f.date_text, f.summary, f.citation, f.raw_line
FROM v_facts_full f
JOIN fact_people fp ON fp.fact_id = f.id
JOIN people p ON p.person_id = fp.person_id
WHERE p.name LIKE '%蒙恬%' ORDER BY f.id;

-- 地名
SELECT f.id, f.date_text, f.summary, f.citation, f.raw_line
FROM v_facts_full f
JOIN fact_places fp ON fp.fact_id = f.id
JOIN places pl ON pl.place_id = fp.place_id
WHERE pl.name LIKE '%居庸关%' ORDER BY f.id;

-- 标签
SELECT f.id, f.date_text, f.summary, f.citation
FROM v_facts_full f
JOIN fact_tags ft ON ft.fact_id = f.id
JOIN tags t ON t.tag_id = ft.tag_id
WHERE t.tag = '延绥边墙' ORDER BY f.id;

-- 年份区间相交（如明代 1368–1644）
SELECT id, date_text, period, summary, citation
FROM v_facts_full
WHERE year_end >= 1368 AND year_start <= 1644
ORDER BY year_start, id;
```

注意：`year_start` / `year_end` 为 NULL 的条目（`era` / `undated`）不会出现在年份查询中；需要时另按 `period` 查。

## 4. 按 id 取完整记录（含原文、底本文件与链接）

```sql
SELECT f.id, f.date_text, f.date_original, f.year_start, f.year_end,
       f.date_precision, f.date_rule, f.period, f.summary, f.quote,
       f.source_id, s.citation, f.locator, s.raw_file, f.raw_line,
       s.url, f.notes
FROM facts f JOIN sources s ON s.source_id = f.source_id
WHERE f.id = 'F008';
```

追问出处时至少输出：`id`、`citation`、`locator`、`raw_file:raw_line`、`quote`。

## 5. 时间线（有年份在前）

```sql
SELECT id, date_text, summary, citation, raw_line
FROM v_facts_full
ORDER BY CASE WHEN year_start IS NULL THEN 1 ELSE 0 END, year_start, id
LIMIT 10;
```

## 6. 检查不确定性 / 异说 / 冲突

```sql
-- 所有带备注（不确定、异文、异说）的事实
SELECT id, date_text, date_precision, summary, notes
FROM facts WHERE notes IS NOT NULL ORDER BY id;

-- 非精确纪年的事实
SELECT id, date_text, date_precision, date_original, year_start, year_end, date_rule
FROM facts WHERE date_precision != 'year' ORDER BY id;

-- 同一事件的不同记载（例：余子俊修边，跨《兵志三》与《余子俊传》）
SELECT id, date_text, summary, citation, notes
FROM v_facts_full
WHERE summary LIKE '%余子俊%' OR id IN ('F073','F081','F083')
ORDER BY id;
```

## 7. 名字规范化对照（原文用字 → 规范名）

```sql
SELECT * FROM v_name_normalizations
WHERE normalized_name IN ('完颜襄','朱权','宣大边墙','余子俊','蒙恬');

-- 或按原文用字反查规范名
SELECT * FROM v_name_normalizations WHERE original_form = '襄';
```

## 8. 全文索引（可选）

```sql
SELECT fact_id, summary FROM facts_fts
WHERE facts_fts MATCH '居庸關' LIMIT 5;
```

FTS 使用 trigram 分词，适合较长关键词；短词或跨字段组合仍建议 `LIKE`。

## 检索动作写法（回答开头一行）

如：`检索：v_facts_full LIKE '%蒙恬%'，命中 9 条，取前 3 条。` 只写实际执行的查询、条件和命中数；无命中时写 0 条并据此回答“数据库中暂未收录相关记载”。
