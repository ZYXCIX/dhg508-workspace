# Code

Minimal project scripts (Python standard library only):

- `build_db.py` — rebuild `great_wall.db` at the project root (schema v2) from `sources/processed/` + `sources/raw/`. Validates stable ids (refuses to drop/renumber old ids unless `--allow-drop`), checks every quote against its raw source line, requires `date_original`/`date_rule` and uncertainty notes for non-exact dates, and writes atomically only after integrity/foreign-key checks pass.
- `verify_db.py` — full database checks (≥3 tables, ≥2 FKs, ≥200 rows, provenance on every row, quote-on-line, original name forms on evidence line, tag notes, junction provenance) plus deterministic random sample (`--sample 20 --seed 20261226 --out ...`).

Run from the project root:

```powershell
python -X utf8 code/build_db.py
python -X utf8 code/verify_db.py
python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
```

`great_wall.db` is tracked by Git (explicitly allowed in `.gitignore`); commit it together with any source/script/document changes after a rebuild. Adding new material: follow `research/notes/pipeline.md`; do not edit `sources/raw/` in place.
