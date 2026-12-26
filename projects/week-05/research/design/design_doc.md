# Project Design Document（week-04）

## Project Title

长城历史小型数据库 v2：可核对、可增长、可评测的史料问答库（Great Wall Historical Mini Database, schema v2）

## Project Files

- [Research Journal](../journal/research_journal.md)
- [数据增补与重建步骤](../notes/pipeline.md)
- [20 条抽样回查记录](../outputs/verification_log.md)
- [技能索引](../../skills/SKILL.md) / [如何回答](../../skills/what-it-does.md) / [如何增补](../../skills/how-to-maintain.md) / [原则](../../skills/principles.md)
- [测试评分表与测试结果](../../test/test_results.md)
- [改进日志](../../improvement-log.md)
- [未决问题](../../questions.md)

## Background and Context

week-03 已建成 95 条事实、16 种史料的小型 SQLite 库，引文可回查底本。week-04 要求把它升级为“真正的数据库”：至少 3 表、2 个外键、总行数 ≥200；每行有来源（文献+页/行）与不确定备注；日期/名字规范化保留原词并记录转换方式；增加材料可重复步骤且不破坏旧行；完成 20 条随机回查、渐进式技能（`skills/SKILL.md` + `research/references/` 按需参考文件 + 维护交接技能，week-06 重构为短索引 + 三类文档）、评分表与至少 10 道测试题，并记录至少 3 条改进。

## Research Questions

1. 如何在关系模型中同时保存“规范化后的可查询值”和“史料原文用字”，并保证每条都可回到文献的卷/篇与底本行？
2. 如何在反复重建时保证事实 id 稳定、旧行不被重编号或删除，失败构建不破坏现有库？
3. 仅依据该库的问答技能，哪些问题它能答、哪些必须拒答/说明未收录，如何用 rubric 量化？
4. 随机回查会暴露哪些系统性质量缺口（日期备注、摘要越界、引文截断、名字规范化缺失）？

## Scope

- 收录：战国秦/赵/燕、秦、西汉/新、东汉、北魏、北齐、隋、金（界壕/边堡）、明、清康熙三十年；95 条事实。
- 主题：长城/边墙/塞垣/塞围/界壕的修筑、修缮、停罢、役夫、驻守、烽堠、敌台、关隘、九边、和亲边界、互市与史料评价。
- 不收：齐/楚/中山等早期长城、唐代长城、现代实测长度与保护数据、UNESCO 等（需另补来源，见 `questions.md`）。
- 原始底本取自维基文库点校本，只读保存在 `sources/raw/`；不联网检索作为问答依据。

## Methodology / Schema v2

- **表**：`sources`(16)、`facts`(95)、`people`(72)、`places`(142)、`tags`(66)、`fact_people`(137)、`fact_places`(216)、`fact_tags`(286)、`db_meta`(10)；业务数据 1030 行，外键 14 个，满足 ≥3 表 / ≥2 外键 / ≥200 行。
- **来源与页**：`facts.source_id`→`sources`（书名/卷篇/底本文件/永久链接/SHA-256）；`facts.locator`（卷篇）+ `facts.raw_line`（底本页行）；`quote` 必须逐字出现在该行（构建时去除维基标记核对）。人名/地名/标签/关联表每行也带 `source_id`+`raw_line` 或事实来源。
- **日期**：并列 `date_text`（展示）、`date_original`（原文词，去编者括注）、`year_start`/`year_end`（负数=公元前）、`date_precision`（year/reign/circa/era/undated）、`date_rule`（换算/定位方法）、`notes`（非精确纪年必填）。
- **名字**：`people`/`places` 并列 `name`（规范简体）、`original_form`（底本原文用字，须出现在该行）、`normalization_rule`、证据 `source_id`+`raw_line`、`notes`；完整对照另存 `sources/processed/name_normalizations.json`（214 条）。
- **增长机制**：事实 JSON 内保存永久 `id`（F001–F095）；`build_db.py` 从 JSON 重建但拒绝丢弃/重编号旧 id（除非 `--allow-drop`）；先建临时库、通过 `PRAGMA foreign_key_check`/`integrity_check` 与引文验证后原子替换；校验失败旧库保持不动。增补步骤见 `research/notes/pipeline.md`。
- **校验**：`verify_db.py` 检查结构、行数、外键、`quote` 与 `raw_line`、非精确日期备注、`original_form` 在证据行逐字出现、标签来源与备注、关联表来源与事实一致；可输出固定种子 20 条随机样本。
- **技能分层**：week-06 将技能重构为短索引 `skills/SKILL.md` + 三类文档：`skills/what-it-does.md`（如何用数据库回答）、`skills/how-to-maintain.md`（如何增补/修订）、`skills/principles.md`（始终成立的原则）；表结构、SQL 与日期/名字规则仍在 `research/references/` 按需查阅。
- **评测**：`test/rubric.md` 六维 0–2 分；`test/test_questions.md` 13 道题包含离题、库内无答案、错误前提、要求联网、要求编造引文、日期陷阱、名字/身份陷阱、术语口径、统计、出处追问等；`test/test_results.md` 逐题给分并记录改进前后。
- **改进记录**：根 `improvement-log.md` 记录因回答不佳而改技能/数据的条目（问题与原答、错因、改动、改后答与分数）。

## Sources

16 种点校本：`shiji_006_qinshihuang`、`shiji_088_mengtian`、`shiji_110_xiongnu`、`hanshu_094a_xiongnu`、`hanshu_094b_xiongnu`、`houhanshu_090_wuhuan`、`weishu_003_taizong`、`weishu_004b_shizu`、`beishi_007_qi`、`suishu_001_gaozu`、`suishu_003_yangdi`、`jinshi_094_xiang`、`mingshi_091_bingzhi`、`mingshi_178_yuzijun`、`mingshi_212_qijiguang`、`qingshilu_shengzu_150`。元信息（URL、revid、SHA-256、抓取时间）见 `sources/raw/manifest.json`。

## Expected Outputs

- `artifacts/great_wall.db`（schema v2，本地生成，Git 忽略）
- `sources/processed/great_wall_facts.json`、`sources/processed/name_normalizations.json`
- `code/build_db.py`、`code/verify_db.py`
- `skills/SKILL.md` + `skills/what-it-does.md` + `skills/how-to-maintain.md` + `skills/principles.md` + `research/references/*`
- week-06 Web 应用：`code/server.py` + `code/web/index.html` + `artifacts/great_wall.db`（只读）+ 真实 DeepSeek Chat Completions 调用（key 仅存服务器端环境 / 被忽略的 `.env`）
- `research/notes/pipeline.md`、`research/outputs/verification_log.md`、`research/outputs/sample_check_auto.txt`
- `test/rubric.md`、`test/test_questions.md`、`test/test_results.md`
- `improvement-log.md`、更新后的 `questions.md`、`README.md`

## Working Hypotheses

- 只要把“原文用字 + 规范化规则 + 证据页行”做成表结构硬约束并由校验脚本检查，名字规范化就不会退化为不可核对的隐式知识。
- 稳定 id + 旧 id 保留检查 + 原子替换可以让“重跑同一步骤增补”不破坏旧数据。
- 把无答案、错误前提、引文编造等边界写进短 `skills/SKILL.md` 并在 `test/` 中计分，能明显减少越界回答。

## Risks and Open Questions

- 纪年换算未逐条核对历表闰月（`questions.md` 第 7 条）；`reign`/`circa` 范围只作定位。
- 余子俊延绥边墙年份/里程、《金史》承安初系年、九边设置年代等异说未决（`questions.md` 第 1–4 条）。
- 金界壕/壕堑是否计入严格意义长城统计尚无统一口径（第 5、8 条）。
- 底本为维基文库点校本，异体字与正式点校本可能有差异（第 9 条）。
- 测试题为自测，非独立标注员盲评；评分者与维护者同一人，存在主观性。

## Action Items

- [x] schema v2 重建（≥3 表、≥2 外键、≥200 行、逐行来源）
- [x] 日期原词/规范化/规则/备注齐全；名字原词/规范名/规则/证据行齐全（214 条）
- [x] 原子构建 + 旧 id 保留 + `verify_db.py` 全量校验
- [x] 20 条随机回查与 4 类错误修复记录
- [x] 渐进式 `skills/SKILL.md` + 3 个 `research/references/` 文件 + 维护技能
- [x] 评分表、13 道测试题、逐题评分
- [x] improvement-log.md（≥3 条）
- [x] `.gitignore` 排除数据库/密钥/大文件；questions.md 更新
