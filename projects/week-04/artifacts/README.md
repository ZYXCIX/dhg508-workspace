# Artifacts

Large generated outputs and local rebuild products go here. This directory is ignored by Git except for this README.

The curated Great Wall database now lives at the **project root**: `great_wall.db` (tracked by Git; explicitly allowed in `.gitignore`). Rebuild it with `python -X utf8 code/build_db.py` from `sources/processed/` + `sources/raw/`.

Other generated outputs (OCR page-level JSON dumps, search indexes/embeddings, caches, bulk converted assets) belong here and stay ignored by Git; document what each artifact is, where it came from, and how to rebuild it.
