"""Build the Great Wall historical SQLite database.

Reads:
  sources/processed/great_wall_facts.json   curated facts + source metadata
  sources/raw/manifest.json                 local source file manifest
  sources/raw/*.txt                         original source texts

Writes:
  artifacts/great_wall.db                   the live database (gitignored)
  artifacts/db_build_report.json            build + verification summary (gitignored)

Run from the project root:
    python -X utf8 code/build_db.py
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTS_PATH = ROOT / "sources" / "processed" / "great_wall_facts.json"
MANIFEST_PATH = ROOT / "sources" / "raw" / "manifest.json"
RAW_DIR = ROOT / "sources" / "raw"
ARTIFACTS = ROOT / "artifacts"
DB_PATH = ARTIFACTS / "great_wall.db"
REPORT_PATH = ARTIFACTS / "db_build_report.json"

REF_RE = re.compile(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", re.S)


def normalize_for_match(text: str) -> str:
    """Strip wiki markup characters that break substring matching.

    Our curated quotes are plain text copied from the source, so after
    removing braces/brackets/refs a quote must be an exact substring of the
    normalized raw source.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = REF_RE.sub("", text)
    # -{築}- style language-conversion markup -> 築
    text = re.sub(r"-\{", "", text)
    text = re.sub(r"\}-", "", text)
    # {{YL|洪武六年}} / {{YL|孝文後二年|前162年}} -> 洪武六年 / 孝文後二年
    text = re.sub(r"\{\{YL\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    # {{*|...}} editorial notes are removed so they do not interrupt quotes
    text = re.sub(r"\{\{\*\|[^{}]*\}\}", "", text)
    text = re.sub(r"[{}\[\]]", "", text)
    return text


def find_line_and_check(raw_text: str, quote: str) -> tuple[bool, int | None]:
    norm_raw = normalize_for_match(raw_text)
    norm_quote = normalize_for_match(quote)
    ok = norm_quote in norm_raw
    line_no = None
    if ok:
        for i, line in enumerate(raw_text.splitlines(), start=1):
            if norm_quote in normalize_for_match(line):
                line_no = i
                break
    return ok, line_no


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE sources (
    source_id      TEXT PRIMARY KEY,
    citation       TEXT NOT NULL,
    work           TEXT NOT NULL,
    chapter        TEXT NOT NULL,
    author         TEXT,
    period         TEXT,
    language       TEXT NOT NULL DEFAULT 'zh',
    site           TEXT,
    url            TEXT,
    revid          INTEGER,
    retrieved_utc  TEXT,
    raw_file       TEXT NOT NULL,
    sha256         TEXT,
    license_note   TEXT
);

CREATE TABLE facts (
    id             TEXT PRIMARY KEY,
    date_text      TEXT NOT NULL,
    year_start     INTEGER,
    year_end       INTEGER,
    date_precision TEXT NOT NULL CHECK (date_precision IN
                       ('year','reign','circa','era','undated')),
    period         TEXT NOT NULL,
    summary        TEXT NOT NULL,
    quote          TEXT NOT NULL,
    source_id      TEXT NOT NULL REFERENCES sources(source_id),
    locator        TEXT NOT NULL,
    raw_line       INTEGER,
    notes          TEXT
);

CREATE TABLE people (
    person_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT UNIQUE NOT NULL
);

CREATE TABLE places (
    place_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT UNIQUE NOT NULL
);

CREATE TABLE tags (
    tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag    TEXT UNIQUE NOT NULL
);

CREATE TABLE fact_people (
    fact_id   TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    person_id INTEGER NOT NULL REFERENCES people(person_id),
    PRIMARY KEY (fact_id, person_id)
);

CREATE TABLE fact_places (
    fact_id  TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    place_id INTEGER NOT NULL REFERENCES places(place_id),
    PRIMARY KEY (fact_id, place_id)
);

CREATE TABLE fact_tags (
    fact_id TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(tag_id),
    PRIMARY KEY (fact_id, tag_id)
);

CREATE INDEX idx_facts_year ON facts(year_start, year_end);
CREATE INDEX idx_facts_period ON facts(period);
CREATE INDEX idx_facts_source ON facts(source_id);
CREATE INDEX idx_fact_people_person ON fact_people(person_id);
CREATE INDEX idx_fact_places_place ON fact_places(place_id);

CREATE VIRTUAL TABLE facts_fts USING fts5(
    fact_id UNINDEXED,
    summary,
    quote,
    names,
    places,
    tokenize = 'trigram'
);

CREATE VIEW v_facts_full AS
SELECT
    f.id,
    f.date_text,
    f.year_start,
    f.year_end,
    f.date_precision,
    f.period,
    f.summary,
    f.quote,
    f.source_id,
    s.citation,
    f.locator,
    f.raw_line,
    (SELECT GROUP_CONCAT(p.name, '、')
       FROM fact_people fp JOIN people p ON p.person_id = fp.person_id
      WHERE fp.fact_id = f.id) AS names,
    (SELECT GROUP_CONCAT(pl.name, '、')
       FROM fact_places fp JOIN places pl ON pl.place_id = fp.place_id
      WHERE fp.fact_id = f.id) AS places,
    (SELECT GROUP_CONCAT(t.tag, '、')
       FROM fact_tags ft JOIN tags t ON t.tag_id = ft.tag_id
      WHERE ft.fact_id = f.id) AS tags
FROM facts f
JOIN sources s ON s.source_id = f.source_id;

CREATE TABLE db_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def main() -> None:
    data = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    source_meta = data["sources"]
    facts = data["facts"]

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.execute("PRAGMA foreign_keys = ON")

    # --- sources ---------------------------------------------------------
    missing_manifest = []
    for sid, meta in source_meta.items():
        m = manifest.get(sid)
        if not m:
            missing_manifest.append(sid)
            continue
        conn.execute(
            """INSERT INTO sources
               (source_id, citation, work, chapter, author, period, language,
                site, url, revid, retrieved_utc, raw_file, sha256, license_note)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                sid,
                meta["citation"],
                meta["work"],
                meta["chapter"],
                meta.get("author"),
                meta.get("period"),
                meta.get("language", "zh"),
                m.get("site"),
                m.get("permalink"),
                m.get("revid"),
                m.get("retrieved_utc"),
                m.get("file"),
                m.get("sha256"),
                meta.get("license_note"),
            ),
        )
    if missing_manifest:
        raise SystemExit(f"Sources missing from manifest: {missing_manifest}")

    # --- facts + verification -------------------------------------------
    failures = []
    details = []
    people_cache: dict[str, int] = {}
    places_cache: dict[str, int] = {}
    tags_cache: dict[str, int] = {}

    def get_id(cache: dict[str, int], table: str, key_col: str, value: str) -> int:
        if value not in cache:
            cur = conn.execute(f"INSERT INTO {table} ({key_col}) VALUES (?)", (value,))
            cache[value] = cur.lastrowid
        return cache[value]

    raw_cache = {
        sid: (RAW_DIR / m["file"]).read_text(encoding="utf-8")
        for sid, m in manifest.items()
        if (RAW_DIR / m["file"]).exists()
    }

    for idx, f in enumerate(facts, start=1):
        fid = f"F{idx:03d}"
        sid = f["source_id"]
        if sid not in raw_cache:
            failures.append(f"{fid}: no raw source file for {sid}")
            continue
        ok, line_no = find_line_and_check(raw_cache[sid], f["quote"])
        if not ok:
            failures.append(f"{fid} [{sid}]: quote not found in raw source: {f['quote'][:60]}...")
        conn.execute(
            """INSERT INTO facts
               (id, date_text, year_start, year_end, date_precision, period,
                summary, quote, source_id, locator, raw_line, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                fid,
                f["date_text"],
                f.get("year_start"),
                f.get("year_end"),
                f["date_precision"],
                f["period"],
                f["summary"],
                f["quote"],
                sid,
                f["locator"],
                line_no,
                f.get("notes"),
            ),
        )
        for name in f.get("names", []):
            pid = get_id(people_cache, "people", "name", name)
            conn.execute(
                "INSERT OR IGNORE INTO fact_people (fact_id, person_id) VALUES (?,?)",
                (fid, pid),
            )
        for place in f.get("places", []):
            plid = get_id(places_cache, "places", "name", place)
            conn.execute(
                "INSERT OR IGNORE INTO fact_places (fact_id, place_id) VALUES (?,?)",
                (fid, plid),
            )
        for tag in f.get("tags", []):
            tid = get_id(tags_cache, "tags", "tag", tag)
            conn.execute(
                "INSERT OR IGNORE INTO fact_tags (fact_id, tag_id) VALUES (?,?)",
                (fid, tid),
            )
        details.append({"id": fid, "source_id": sid, "raw_line": line_no, "quote_ok": ok})

    if failures:
        for msg in failures:
            print("[VERIFY FAIL]", msg)
        raise SystemExit(f"{len(failures)} quote(s) failed raw-source verification")

    # --- FTS index -------------------------------------------------------
    rows = conn.execute(
        """SELECT f.id, f.summary, f.quote,
                  COALESCE(v.names, ''), COALESCE(v.places, '')
             FROM facts f JOIN v_facts_full v ON v.id = f.id"""
    ).fetchall()
    conn.executemany(
        "INSERT INTO facts_fts (fact_id, summary, quote, names, places) VALUES (?,?,?,?,?)",
        rows,
    )

    # --- meta ------------------------------------------------------------
    built_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    n_facts = conn.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
    n_sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
    n_people = conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]
    n_places = conn.execute("SELECT COUNT(*) FROM places").fetchone()[0]
    n_tags = conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0]
    meta = {
        "schema_version": "1",
        "built_at_utc": built_at,
        "fact_count": str(n_facts),
        "source_count": str(n_sources),
        "quote_verification": "all quotes matched raw source text",
        "project": "DHG508 week-03 Great Wall mini database",
    }
    conn.executemany("INSERT INTO db_meta (key, value) VALUES (?,?)", meta.items())

    conn.commit()
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()

    report = {
        "built_at_utc": built_at,
        "db_path": str(DB_PATH.relative_to(ROOT)),
        "db_bytes": DB_PATH.stat().st_size,
        "integrity_check": integrity,
        "foreign_key_errors": len(fk_errors),
        "counts": {
            "facts": n_facts,
            "sources": n_sources,
            "people": n_people,
            "places": n_places,
            "tags": n_tags,
        },
        "quote_verification": {
            "checked": len(details),
            "passed": sum(1 for d in details if d["quote_ok"]),
            "failed": 0,
            "details": details,
        },
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"Built {DB_PATH} ({DB_PATH.stat().st_size:,} bytes): "
        f"{n_facts} facts, {n_sources} sources, {n_people} people, "
        f"{n_places} places, {n_tags} tags"
    )
    print(f"Integrity: {integrity}; foreign-key errors: {len(fk_errors)}")
    print(f"Quote verification: {len(details)}/{len(details)} matched raw source text")


if __name__ == "__main__":
    main()
