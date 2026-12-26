---
name: great-wall-archivist
description: 回答中国历代长城史事问题（战国至清康熙）时使用。先读本索引，按任务只打开对应文档；只依据本地 SQLite 数据库 artifacts/great_wall.db 作答。
---

# 长城档案员 · 索引

项目根目录：`projects/week-05`。数据库：`artifacts/great_wall.db`（SQLite，本地按需重建，已提交到 Git）。

## 按任务读文件

| 你要做什么 | 读这个 |
|---|---|
| 回答一个长城史事问题 | [`what-it-does.md`](what-it-does.md) |
| 新增史料/事实、修订数据、重建与校验 | [`how-to-maintain.md`](how-to-maintain.md) |
| 任何时候都必须守的规则 | [`principles.md`](principles.md) |
| 表、列、视图与来源口径 | [`../research/references/schema.md`](../research/references/schema.md) |
| 可直接复制的 SQL 与检索写法 | [`../research/references/queries.md`](../research/references/queries.md) |
| 日期换算、名字规范化、术语口径 | [`../research/references/date-name-rules.md`](../research/references/date-name-rules.md) |
| 未决问题（回答时不得当作定论） | [`../questions.md`](../questions.md) |
| 完整增补步骤与检查清单 | [`../research/notes/pipeline.md`](../research/notes/pipeline.md) |
| 测试题、评分表与结果 | [`../test/`](../test/) |
| Web 应用运行说明 | [`../README.md`](../README.md) |

不要一次全读：先打开与当前任务对应的那一份，再按其中的指针继续。
