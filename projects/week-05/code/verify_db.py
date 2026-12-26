"""Verify the Great Wall historical SQLite database.

Checks schema size, foreign keys, provenance on every row, original wording
for normalized names, quote-to-raw-source matching, and uncertainty notes.
Optionally prints a deterministic random sample of facts for manual checking.

Run from the project root:
    python -X utf8 code/verify_db.py
    python -X utf8 code/verify_db.py --sample 20 --seed 20261226 --out research/outputs/sample_check_auto.txt
"""
from __future__ import annotations

import argparse
import json
import random
import sqlite3
from pathlib import Path

from build_db import DB_PATH, MANIFEST_PATH, RAW_DIR, normalize_for_match

REQUIRED_MAIN_TABLES = [
    "sources", "facts", "people", "places", "tags",
    "fact_people", "fact_places", "fact_tags",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--seed", type=int, default=20261226)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    errors: list[str] = []
    lines: list[str] = []
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}; run code/build_db.py first")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    raw_lines = {
        sid: (RAW_DIR / m["file"]).read_text(encoding="utf-8").splitlines()
        for sid, m in manifest.items()
        if (RAW_DIR / m["file"]).exists()
    }

    # --- structural checks ------------------------------------------------
    tables = {
        r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'facts_fts%'"
        )
    }
    for t in REQUIRED_MAIN_TABLES:
        if t not in tables:
            errors.append(f"missing table {t}")
    fk_count = sum(
        1 for r in conn.execute("PRAGMA foreign_key_list(facts)")
    ) + sum(
        1 for t in REQUIRED_MAIN_TABLES
        for r in conn.execute(f"PRAGMA foreign_key_list({t})")
    )
    if fk_count < 2:
        errors.append(f"expected at least 2 foreign keys, found {fk_count}")

    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in REQUIRED_MAIN_TABLES}
    total_rows = sum(counts.values())
    if total_rows < 200:
        errors.append(f"expected at least 200 rows, found {total_rows}")
    if len(counts) < 3:
        errors.append("expected at least 3 tables")

    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        errors.append(f"integrity_check: {integrity}")
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_errors:
        errors.append(f"foreign_key_check failures: {len(fk_errors)}")

    # --- facts: quote, page, date, note ----------------------------------
    fact_rows = conn.execute(
        """SELECT f.*, s.raw_file FROM facts f JOIN sources s ON s.source_id = f.source_id"""
    ).fetchall()
    for f in fact_rows:
        sid = f["source_id"]
        if sid not in raw_lines:
            errors.append(f"{f['id']}: source {sid} has no raw file")
            continue
        lines_src = raw_lines[sid]
        ln = f["raw_line"]
        if not isinstance(ln, int) or not (1 <= ln <= len(lines_src)):
            errors.append(f"{f['id']}: raw_line {ln} out of range for {sid}")
            continue
        if normalize_for_match(f["quote"]) not in normalize_for_match(lines_src[ln - 1]):
            errors.append(f"{f['id']}: quote not found on stored raw_line {ln}")
        if not f["date_original"] or not f["date_rule"]:
            errors.append(f"{f['id']}: date_original/date_rule empty")
        if f["date_precision"] != "year" and not f["notes"]:
            errors.append(f"{f['id']}: non-exact date has no uncertainty note")

    # --- names: original wording sits beside normalized name on its page --
    for r in conn.execute(
        """SELECT 'person' AS kind, p.* FROM people p
           UNION ALL
           SELECT 'place' AS kind, pl.* FROM places pl"""
    ):
        sid, ln = r["source_id"], r["raw_line"]
        if sid not in raw_lines:
            errors.append(f"{r['kind']} {r['name']}: missing source {sid}")
            continue
        if not isinstance(ln, int) or not (1 <= ln <= len(raw_lines[sid])):
            errors.append(f"{r['kind']} {r['name']}: raw_line {ln} out of range")
            continue
        if r["original_form"] not in raw_lines[sid][ln - 1]:
            errors.append(
                f"{r['kind']} {r['name']}: original_form {r['original_form']!r} "
                f"not on {sid}:{ln}"
            )
        if not r["normalization_rule"]:
            errors.append(f"{r['kind']} {r['name']}: empty normalization_rule")

    # --- tags: provenance and note ---------------------------------------
    for t in conn.execute("SELECT * FROM tags"):
        sid, ln = t["source_id"], t["raw_line"]
        if sid not in raw_lines or not (1 <= ln <= len(raw_lines[sid])):
            errors.append(f"tag {t['tag']}: bad provenance {sid}:{ln}")
        if not t["notes"]:
            errors.append(f"tag {t['tag']}: empty notes")

    # --- junction rows inherit the fact's source + page -------------------
    for table in ("fact_people", "fact_places", "fact_tags"):
        bad = conn.execute(
            f"""SELECT COUNT(*) FROM {table} x JOIN facts f ON f.id = x.fact_id
                WHERE x.source_id != f.source_id OR x.raw_line != f.raw_line"""
        ).fetchone()[0]
        if bad:
            errors.append(f"{table}: {bad} rows with provenance different from their fact")
        orphan = conn.execute(
            f"SELECT COUNT(*) FROM {table} x LEFT JOIN facts f ON f.id = x.fact_id WHERE f.id IS NULL"
        ).fetchone()[0]
        if orphan:
            errors.append(f"{table}: {orphan} rows without a fact")

    lines.append("Great Wall database verification")
    schema_version = conn.execute(
        "SELECT value FROM db_meta WHERE key='schema_version'"
    ).fetchone()[0]
    lines.append(f"schema_version: {schema_version}")
    lines.append(f"tables: {', '.join(sorted(tables))}")
    lines.append(f"foreign keys: {fk_count}")
    lines.append("row counts: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    lines.append(f"total data rows: {total_rows}")
    lines.append(f"integrity: {integrity}; foreign_key_check errors: {len(fk_errors)}")
    lines.append("")

    # --- optional deterministic sample -----------------------------------
    if args.sample:
        all_ids = [f["id"] for f in conn.execute("SELECT id FROM facts ORDER BY id")]
        k = min(args.sample, len(all_ids))
        picked = sorted(random.Random(args.seed).sample(all_ids, k))
        lines.append(f"Random sample: {k} facts, seed={args.seed}")
        lines.append("ids: " + ", ".join(picked))
        lines.append("")
        for fid in picked:
            f = conn.execute(
                """SELECT v.*, s.raw_file FROM v_facts_full v
                   JOIN sources s ON s.source_id = v.source_id WHERE v.id = ?""",
                (fid,),
            ).fetchone()
            src_lines = raw_lines[f["source_id"]]
            raw_line = src_lines[f["raw_line"] - 1] if 1 <= f["raw_line"] <= len(src_lines) else ""
            ok = normalize_for_match(f["quote"]) in normalize_for_match(raw_line)
            lines.append(f"===== {fid} =====")
            lines.append(f"date_text: {f['date_text']}")
            lines.append(f"date_original: {f['date_original']} | years: {f['year_start']}..{f['year_end']} | precision: {f['date_precision']}")
            lines.append(f"date_rule: {f['date_rule']}")
            lines.append(f"period: {f['period']} | source_id: {f['source_id']} | citation: {f['citation']}")
            lines.append(f"locator: {f['locator']} | raw_file:line: {f['raw_file']}:{f['raw_line']}")
            lines.append(f"summary: {f['summary']}")
            lines.append(f"quote: {f['quote']}")
            lines.append(f"names: {f['names']} | places: {f['places']} | tags: {f['tags']}")
            lines.append(f"notes: {f['notes']}")
            lines.append(f"auto_check_quote_on_line: {'OK' if ok else 'FAIL'}")
            lines.append(f"raw_line: {raw_line}")
            lines.append("")

    lines.append(f"ERRORS: {len(errors)}")
    for e in errors:
        lines.append(f"  - {e}")
    report = "\n".join(lines) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(report)

    conn.close()
    if errors:
        raise SystemExit(f"{len(errors)} verification error(s)")


if __name__ == "__main__":
    main()
