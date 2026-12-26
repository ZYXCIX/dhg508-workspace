# 如何维护：新增或修订材料

触发：用户要求新增史料/事实、修订日期或名字、重建数据库、修复 `verify_db.py` 失败。始终先守 [`principles.md`](principles.md)；完整字段说明、修订办法与检查清单见 [`../research/notes/pipeline.md`](../research/notes/pipeline.md)。

## 新增一条事实（按顺序）

1. **放底本**：把新原始文本放入 `sources/raw/<new_file>.txt`（旧文件只读，不改）；在 `sources/raw/manifest.json` 登记 `file`、`sha256`、`source`、`revid`、`permalink`、`retrieved_utc`。若为新书，在 `sources/processed/great_wall_facts.json` 的 `sources` 加来源元信息。
2. **追加事实**：在 `sources/processed/great_wall_facts.json` 的 `facts` 数组**末尾**追加一条；`id` 取下一个未用号（当前 `F095`，下一条 `F096`），不重排、不改旧 id。补齐 `date_text`、`date_original`、`year_start`、`year_end`、`date_precision`、`date_rule`、`period`、`summary`、`quote`（逐字来自对应底本行）、`source_id`、`locator`、`names`、`places`、`tags`、`notes`。`date_precision != 'year'` 或有异文/异说/推定必须在 `notes` 写明。
3. **登记名字**：新出现的人名/地名在 `sources/processed/name_normalizations.json` 的 `entries` 追加：`kind`（`person`/`place`）、`normalized`、`original_form`（底本原文用字，须逐字出现在证据行）、`normalization_rule`、`source_id`、`raw_line`、`notes`。缺条目时构建会列出缺少的名字并失败。
4. **重建**：在项目根目录运行 `python -X utf8 code/build_db.py`。构建是原子的，任何校验失败都不会改动旧库。
5. **校验**：运行 `python -X utf8 code/verify_db.py`，必须零错误；较大增补后再运行
   ```powershell
   python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
   ```
   人工回查 20 条（引文、行号、摘要、日期、名字、备注），结果写入 `research/outputs/verification_log.md`。
6. **收尾**：新未决问题追加到 [`../questions.md`](../questions.md)；因回答不好而改规则或数据时，在 [`../test/test_results.md`](../test/test_results.md) 记录改进前后对照；同步受影响的计数、文档与测试（`README.md`、`research/references/*.md`、`test/`）。

## 修订已有事实

保留原 `id`，只改有问题的字段，然后按上述第 4–6 步重建、校验并记录。
