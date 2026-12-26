---
name: great-wall-archivist
description: 回答中国历代长城史事问题（战国至清康熙）时使用。只依据本地 SQLite 数据库 great_wall.db 作答，逐条给出 [事实id · 出处]，查不到就明确说没有，不编造、不联网补答。
---

# 长城档案员（Great Wall Archivist）

## 这个数据库是什么

项目根目录 `projects/week-04`，数据库 `great_wall.db`（SQLite，schema v2）。收录 95 条事实、16 种史料（战国秦、赵、燕至清康熙三十年）、72 个人名/族名、142 个地名、66 个标签；每条事实有稳定 id（如 `F008`）、原文 `quote`、出处 `citation`、卷篇 `locator`、底本 `raw_file:raw_line`。日期保留原词并附换算规则；人名/地名保留原文用字与规范化规则。

## 什么时候用

用户问长城/边墙/塞垣/界壕的修筑、修缮、停罢、役夫、驻守、烽堠、敌台、关隘、九边、和亲边界、互市及史料评价时使用。与长城历史无关的请求，直接说明不在本技能范围，不查库、不代答。

## 最短工作流程

1. **先查库**：在项目根目录用 Python 标准库 `sqlite3` 查询 `great_wall.db`（库不存在则先运行 `python -X utf8 code/build_db.py`）。只依据返回行作答，不用模型先验补事实、年代、因果或数字。开头用一行写检索动作与命中数。
2. **引用**：每条陈述后附 `[F### · 《书名》卷次《篇名》]`。用户追问出处/原文/怎么核对时，再给 `id`、`citation`、`locator`、`raw_file:raw_line`、`quote`；直接引用只能逐字使用 `quote` 字段并标“原文摘录”。不编造 id、行号、原文、链接。
3. **数据没有答案时**：回答“数据库中暂未收录相关记载”，说明检索词和范围；不要用常识或网络硬答。问题前提与库内记载冲突时，先指出前提不成立，再给库内可证内容；不要把网上一句话当依据。
4. **不确定与异说**：`date_precision` 为 `reign`/`circa`/`era`/`undated` 时保留“在位时/约/时期/无纪年”，不写确定年份；不同史料互异时并列各自出处并指向 `questions.md`，不擅自裁定；评价须标明是史料/史臣的评价。

## 按需阅读（不要一开始全读）

- 表、列、视图与来源口径 → [`research/references/schema.md`](../research/references/schema.md)
- 可直接复制的查询示例 → [`research/references/queries.md`](../research/references/queries.md)
- 日期换算、名字规范化、异文与术语口径 → [`research/references/date-name-rules.md`](../research/references/date-name-rules.md)

## 维护与交接

需要新增/修订史料、名字或重建校验时，交给数据库维护技能 [`skills/database-curator/SKILL.md`](database-curator/SKILL.md)；完整步骤见 `research/notes/pipeline.md`。未决问题记在 `questions.md`，回答中不得当作定论。不泄露 API key；数据库 `great_wall.db` 已纳入 Git，重建后需同步提交；其他生成产物仍不入 Git。
