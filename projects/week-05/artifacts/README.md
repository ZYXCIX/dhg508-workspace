# Artifacts

Large generated outputs and local rebuild products go here. **Not committed to Git** (see `.gitignore`).

Current artifact:

- `great_wall.db` — SQLite 3 database, schema v2. Built from `sources/processed/great_wall_facts.json`, `sources/processed/name_normalizations.json`, `sources/raw/*.txt` by `code/build_db.py`. Rebuild with `python -X utf8 code/build_db.py`; verify with `python -X utf8 code/verify_db.py`. `build_db.py` writes a temporary file first and only replaces the live database after all checks pass, so a failed build leaves the previous database intact. The web app (`code/server.py`) opens this database read-only and must not modify it.

Other generated outputs (OCR dumps, indexes, caches, embedding stores) also belong here and should be ignored by Git; document how to rebuild them here.
