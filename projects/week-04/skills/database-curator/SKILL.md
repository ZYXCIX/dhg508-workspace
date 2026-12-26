---
name: great-wall-database-curator
description: 维护 projects/week-04 的长城史料 SQLite 数据库：新增史料/事实、补人名地名规范化、重建与校验。仅在用户要求增补或修订数据、修复校验失败时使用；普通问答交回 great-wall-archivist。
---

# 长城数据库维护员（Database Curator）

## 什么时候用

用户要求新增史料、追加事实、修订日期/名字、重建数据库或修复 `verify_db.py` 失败时使用。用户只是问长城历史问题 → 不要用本技能，改用 [`skills/SKILL.md`](../SKILL.md)（great-wall-archivist）。

## 必须遵守

1. **原始底本只读**：不改 `sources/raw/`；新增原始文本放 `sources/raw/` 并更新 `manifest.json`（文件、SHA-256、修订号、永久链接、抓取时间）。
2. **事实唯一底稿**：只改 `sources/processed/great_wall_facts.json`；每条事实有永久 `id`（下一个未用 `F###`，不得重编号/删除旧 id）；必填 `date_text`、`date_original`、`date_precision`、`date_rule`、`period`、`summary`、`quote`、`source_id`、`locator`、`names`、`places`、`tags`；`date_precision != 'year'` 或任何不确定处必须写 `notes`。
3. **引文可核对**：`quote` 必须能在对应 `sources/raw/<file>` 中逐字找到（构建自动去除维基标记并核对；不符则构建失败且旧库保持不动）。
4. **名字成对出现**：新的人名/地名必须同步在 `sources/processed/name_normalizations.json` 加一条：`kind`（person/place）、`normalized`、`original_form`（底本原文用字，须出现在 `source_id` 的 `raw_line` 行中）、`normalization_rule`、`source_id`、`raw_line`、`notes`。缺少则构建失败。
5. **不确定就记录**：互见异说并列并写入 `notes`；未决问题追加到 `questions.md`，不得把推测写成定论。
6. **同一套步骤**：在项目根目录运行
   ```powershell
   python -X utf8 code/build_db.py
   python -X utf8 code/verify_db.py
   python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
   ```
   构建是原子的：失败不动旧库；`build_db.py` 拒绝丢弃或重编号旧 id（除非显式 `--allow-drop`）。完整步骤与检查项见 `research/notes/pipeline.md`；技能参考文件在 `research/references/`，测试与评分在 `test/`。
7. **交付边界**：API key、`.env` 与其他大文件不入 Git；`great_wall.db` 已明确放行并纳入 Git，重建后需与新源数据/脚本/文档一并提交；抽样回查与改进记录分别更新 `research/outputs/verification_log.md`、`improvement-log.md`。

完成后简要汇报：新增/修改的 id、名字条目数、构建与校验输出、是否新增未决问题。
