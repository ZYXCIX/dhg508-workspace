# Artifacts

Large generated outputs and local rebuild products go here.

Examples:

- OCR page-level JSON dumps
- search indexes and embeddings
- cache directories
- live SQLite, DuckDB, or other database files
- bulk converted assets

This directory is ignored by git except for this README and
`great_wall.db` (explicitly unignored in `.gitignore`). Record what each
artifact is, where it came from, and how to rebuild it.

## Current artifacts (week-03 Great Wall database)

- `great_wall.db` — SQLite 3 database built from
  `sources/processed/great_wall_facts.json` and `sources/raw/*.txt`
  (95 facts, 16 primary sources). Tracked in git.

Rebuild from the project root:

```powershell
python -X utf8 code/build_db.py
```

The build script validates every quote against the raw source texts. Query with
Python's built-in `sqlite3` module (see `README.md`); agent rules are in
`skill.md`.
