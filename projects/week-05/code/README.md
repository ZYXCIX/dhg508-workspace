# Code

Project scripts (Python standard library for database build/verify/server; `zhconv` is an optional search helper for simplified/traditional matching):

- `build_db.py` — rebuild `artifacts/great_wall.db` (schema v2) from `sources/processed/` + `sources/raw/`. Validates stable ids (refuses to drop/renumber old ids unless `--allow-drop`), checks every quote against its raw source line, requires `date_original`/`date_rule` and uncertainty notes for non-exact dates, and writes atomically only after integrity/foreign-key checks pass.
- `verify_db.py` — full database checks (≥3 tables, ≥2 FKs, ≥200 rows, provenance on every row, quote-on-line, original name forms on evidence line, tag notes, junction provenance) plus deterministic random sample (`--sample 20 --seed 20261226 --out ...`).
- `server.py` — Python web server for the app: serves the single page, exposes read-only SQLite search/detail APIs, and makes the real DeepSeek Chat Completions call for `POST /api/ask`. Reads `DEEPSEEK_API_KEY` from the environment or a local `.env` (ignored by Git); never exposes the key to the page.
- `web/index.html` — the single web page (plain HTML/CSS/JS): "问档案" Q&A tab and "浏览数据库" browser/detail tab.

Run from the project root:

```powershell
python -X utf8 code/build_db.py
python -X utf8 code/verify_db.py
python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt

# Web app (set DEEPSEEK_API_KEY first, or put it in ignored .env)
python -X utf8 code/server.py
# open http://127.0.0.1:8000
```

Adding new material: follow `skills/how-to-maintain.md`; do not edit `sources/raw/` in place.
