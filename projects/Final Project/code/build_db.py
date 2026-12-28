#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build and verify the SQLite knowledge & evidence database `web/five_scenes.db`
(21 Week 8 elements + 18 Week 9 five-scene ledger elements = 39 elements; 36 passages;
25 sources) from `sources/raw/manifest.json` and `sources/processed/journey_data.json`.

Run from the project root (projects/Final Project):

    python -X utf8 code/build_db.py
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "sources" / "raw" / "manifest.json"
DATA_PATH = ROOT / "sources" / "processed" / "journey_data.json"
DB_PATH = ROOT / "web" / "five_scenes.db"

VALID_STATUS = {"evidenced", "inferred", "invented"}
VALID_CATEGORY = {"place", "person", "object", "rule"}


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE db_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE sources (
    source_id        TEXT PRIMARY KEY,
    kind             TEXT NOT NULL,
    title            TEXT NOT NULL,
    author_or_credit TEXT NOT NULL,
    period_or_licence TEXT NOT NULL,
    local_path       TEXT NOT NULL,
    source_url       TEXT NOT NULL,
    sha256           TEXT NOT NULL,
    used_for         TEXT NOT NULL
);

CREATE TABLE passages (
    passage_id               TEXT PRIMARY KEY,
    source_id                TEXT NOT NULL REFERENCES sources(source_id),
    work                     TEXT NOT NULL,
    topic                    TEXT NOT NULL,
    era_accessible_to_agents INTEGER NOT NULL CHECK (era_accessible_to_agents IN (0, 1)),
    agent_memory_summary     TEXT NOT NULL,
    quote                    TEXT NOT NULL,
    keywords_json            TEXT NOT NULL
);

CREATE TABLE elements (
    element_id    TEXT PRIMARY KEY,
    category      TEXT NOT NULL CHECK (category IN ('place', 'person', 'object', 'rule')),
    name          TEXT NOT NULL,
    english_name  TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('evidenced', 'inferred', 'invented')),
    basis_quote   TEXT NOT NULL,
    reasoning     TEXT NOT NULL,
    extra_json    TEXT NOT NULL
);

CREATE TABLE element_sources (
    element_id TEXT NOT NULL REFERENCES elements(element_id),
    source_id  TEXT NOT NULL REFERENCES sources(source_id),
    PRIMARY KEY (element_id, source_id)
);

CREATE VIEW v_elements_full AS
SELECT
    e.element_id,
    e.category,
    e.name,
    e.english_name,
    e.status,
    e.basis_quote,
    e.reasoning,
    e.extra_json,
    COALESCE(GROUP_CONCAT(es.source_id, ', '), '') AS source_ids
FROM elements e
LEFT JOIN element_sources es ON es.element_id = e.element_id
GROUP BY e.element_id;
"""


def main() -> int:
    if not MANIFEST_PATH.is_file():
        raise SystemExit("Missing sources/raw/manifest.json — run `python -X utf8 code/fetch_sources.py` first.")
    if not DATA_PATH.is_file():
        raise SystemExit("Missing sources/processed/journey_data.json — run `python -X utf8 code/build_journey_data.py` first.")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = DB_PATH.with_suffix(".db.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    conn = sqlite3.connect(tmp_path)
    try:
        conn.executescript(SCHEMA_SQL)

        source_ids_known: set[str] = set()
        for s in manifest["sources"]:
            sid = s["id"]
            source_ids_known.add(sid)
            title = s.get("work") or s.get("subject") or sid
            credit = s.get("author") or s.get("author_or_credit") or "Unknown"
            period_or_lic = s.get("period_written") or s.get("licence") or ""
            conn.execute(
                """
                INSERT INTO sources (
                    source_id, kind, title, author_or_credit,
                    period_or_licence, local_path, source_url, sha256, used_for
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sid,
                    s["kind"],
                    title,
                    credit,
                    period_or_lic,
                    s["local_path"],
                    s["source_url"],
                    s["sha256"],
                    s["used_for"],
                ),
            )

        for p in data["historical_passages"]:
            if p["source_id"] not in source_ids_known:
                raise ValueError(f"Passage {p['passage_id']} references unknown source {p['source_id']}")
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, work, topic,
                    era_accessible_to_agents, agent_memory_summary, quote, keywords_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["passage_id"],
                    p["source_id"],
                    p["work"],
                    p["topic"],
                    1 if p["era_accessible_to_agents"] else 0,
                    p["agent_memory_summary"],
                    p["quote"],
                    json.dumps(p["keywords"], ensure_ascii=False),
                ),
            )

        counts_by_status = {"evidenced": 0, "inferred": 0, "invented": 0}
        for el in data["elements"]:
            cat = el["category"]
            st = el["status"]
            if cat not in VALID_CATEGORY:
                raise ValueError(f"Invalid category {cat} on {el['element_id']}")
            if st not in VALID_STATUS:
                raise ValueError(f"Invalid status {st} on {el['element_id']}")
            if st == "evidenced" and not el.get("source_ids"):
                raise ValueError(f"Evidenced element {el['element_id']} must cite at least one source_id")

            extra = {
                k: v
                for k, v in el.items()
                if k
                not in {
                    "element_id",
                    "category",
                    "name",
                    "english_name",
                    "status",
                    "source_ids",
                    "basis_quote",
                    "reasoning",
                }
            }
            conn.execute(
                """
                INSERT INTO elements (
                    element_id, category, name, english_name,
                    status, basis_quote, reasoning, extra_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    el["element_id"],
                    cat,
                    el["name"],
                    el["english_name"],
                    st,
                    el.get("basis_quote", ""),
                    el["reasoning"],
                    json.dumps(extra, ensure_ascii=False),
                ),
            )
            for sid in el.get("source_ids", []):
                if sid not in source_ids_known:
                    raise ValueError(f"Element {el['element_id']} references unknown source {sid}")
                conn.execute(
                    "INSERT INTO element_sources (element_id, source_id) VALUES (?, ?)",
                    (el["element_id"], sid),
                )
            counts_by_status[st] += 1

        meta_items = {
            "project": data["project"],
            "schema_version": "1.0",
            "built_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "simulated_year_note": data["simulated_year_note"],
            "core_statement_zh": data["core_statement"]["zh"],
            "core_statement_en": data["core_statement"]["en"],
            "source_count": str(len(manifest["sources"])),
            "passage_count": str(len(data["historical_passages"])),
            "element_count": str(len(data["elements"])),
            "evidenced_count": str(counts_by_status["evidenced"]),
            "inferred_count": str(counts_by_status["inferred"]),
            "invented_count": str(counts_by_status["invented"]),
        }
        for k, v in meta_items.items():
            conn.execute("INSERT INTO db_meta (key, value) VALUES (?, ?)", (k, v))

        conn.commit()
    finally:
        conn.close()

    if DB_PATH.exists():
        DB_PATH.unlink()
    tmp_path.replace(DB_PATH)

    print(
        f"Built {DB_PATH.relative_to(ROOT)}: "
        f"{len(manifest['sources'])} sources, "
        f"{len(data['historical_passages'])} passages, "
        f"{len(data['elements'])} simulation elements "
        f"(evidenced={counts_by_status['evidenced']}, "
        f"inferred={counts_by_status['inferred']}, "
        f"invented={counts_by_status['invented']})."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
