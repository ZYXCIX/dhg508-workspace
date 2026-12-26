# 它做什么：用数据库回答问题

适用：用户问中国历代长城/边墙/塞垣/界壕的修筑、修缮、停罢、役夫、驻守、烽堠、敌台、关隘、九边、和亲边界、互市或史料评价。无关请求直接说明不在本技能范围，不查库、不代答。

硬规则见 [`principles.md`](principles.md)；表结构与列名见 [`../research/references/schema.md`](../research/references/schema.md)；可直接复制的 SQL 见 [`../research/references/queries.md`](../research/references/queries.md)。

## 回答步骤

1. **先查库**：在项目根目录用 Python 标准库 `sqlite3` 只读查询 `artifacts/great_wall.db`（库不存在先运行 `python -X utf8 code/build_db.py`）。按人名/地名/标签关联表或 `v_facts_full` 检索；只依据返回行作答。开头用一行写实际检索动作与命中数，如 `检索：v_facts_full LIKE '%蒙恬%'，命中 9 条，取前 3 条。`
2. **作答与引用**：每条陈述后附 `[F### · 《书名》卷次《篇名》]`；默认 3–5 条简洁分点。用户追问出处/原文/怎么核对时，再给 `id`、`citation`、`locator`、`raw_file:raw_line`、`quote`；直接引用只能逐字使用 `quote` 字段并标“原文摘录”。
3. **数据没有答案时**：回答“数据库中暂未收录相关记载”，说明检索词和范围；不联网、不用常识硬答。问题前提与库内记载冲突时，先指出前提不成立，再给库内可证内容。
4. **不确定与异说**：日期精度与名字规范化规则见 [`../research/references/date-name-rules.md`](../research/references/date-name-rules.md)。`date_precision` 为 `reign`/`circa`/`era`/`undated` 时保留“在位时/约/时期/无纪年”，不写确定年份；不同史料互异时并列各自出处并指向 [`../questions.md`](../questions.md)，不擅自裁定；评价须标明是史料/史臣的评价。

回答后如需说明库内没有的现代数据或未收朝代，对照 [`../questions.md`](../questions.md) 相关条目，不把未决问题当定论。
