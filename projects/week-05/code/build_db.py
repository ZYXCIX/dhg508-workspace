"""Build the Great Wall historical SQLite database (schema v2).

Reads:
  sources/processed/great_wall_facts.json      curated facts (with stable ids)
  sources/processed/name_normalizations.json   original wording + rules for names
  sources/raw/manifest.json                    local source file manifest
  sources/raw/*.txt                            original source texts

Writes:
  artifacts/great_wall.db                      the live database (ignored by git)

The build is atomic: it writes a temporary database, verifies it, and only
then replaces artifacts/great_wall.db. Existing fact ids are never dropped
or renumbered; a rebuild may add rows but may not remove old ids unless
--allow-drop is passed.

Run from the project root:
    python -X utf8 code/build_db.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTS_PATH = ROOT / "sources" / "processed" / "great_wall_facts.json"
NORMS_PATH = ROOT / "sources" / "processed" / "name_normalizations.json"
MANIFEST_PATH = ROOT / "sources" / "raw" / "manifest.json"
RAW_DIR = ROOT / "sources" / "raw"
ARTIFACTS = ROOT / "artifacts"
DB_PATH = ARTIFACTS / "great_wall.db"
TMP_PATH = ARTIFACTS / "great_wall.db.tmp"

REF_RE = re.compile(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", re.S)
ID_RE = re.compile(r"^F\d{3}$")


def normalize_for_match(text: str) -> str:
    """Strip wiki markup characters that break substring matching.

    Curated quotes are plain text copied from the source, so after removing
    braces/brackets/refs a quote must be an exact substring of the normalized
    raw source.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = REF_RE.sub("", text)
    text = re.sub(r"-\{", "", text)
    text = re.sub(r"\}-", "", text)
    text = re.sub(r"\{\{YL\|([^|}]+)(?:\|[^}]*)?\}\}", r"\1", text)
    text = re.sub(r"\{\{\*\|[^{}]*\}\}", "", text)
    text = re.sub(r"[{}\[\]]", "", text)
    return text


def find_line_and_check(raw_text: str, quote: str) -> tuple[bool, int | None]:
    norm_quote = normalize_for_match(quote)
    for i, line in enumerate(raw_text.splitlines(), start=1):
        if norm_quote in normalize_for_match(line):
            return True, i
    return False, None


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

-- One row per curated fact. Document = sources.source_id (work/chapter/raw_file);
-- page/chapter locator = facts.locator; exact page line = facts.raw_line.
CREATE TABLE facts (
    id             TEXT PRIMARY KEY,
    date_text      TEXT NOT NULL,   -- display wording (original + converted year in parentheses)
    date_original  TEXT NOT NULL,   -- original historical date wording, editorial parentheses removed
    year_start     INTEGER,         -- normalized start year, negative = BCE
    year_end       INTEGER,         -- normalized end year, negative = BCE
    date_precision TEXT NOT NULL CHECK (date_precision IN
                       ('year','reign','circa','era','undated')),
    date_rule      TEXT NOT NULL,   -- how date_original was converted to year_start/year_end
    period         TEXT NOT NULL,
    summary        TEXT NOT NULL,
    quote          TEXT NOT NULL,
    source_id      TEXT NOT NULL REFERENCES sources(source_id),
    locator        TEXT NOT NULL,
    raw_line       INTEGER NOT NULL,
    notes          TEXT,            -- uncertainty / textual variants / conflicts
    CHECK (year_start IS NULL OR year_end IS NULL OR year_start <= year_end)
);

-- Every entity row keeps normalized name and original form side by side,
-- plus the conversion rule and the source page where the original form occurs.
CREATE TABLE people (
    person_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name               TEXT UNIQUE NOT NULL,
    original_form      TEXT NOT NULL,
    normalization_rule TEXT NOT NULL,
    source_id          TEXT NOT NULL REFERENCES sources(source_id),
    raw_line           INTEGER NOT NULL,
    notes              TEXT
);

CREATE TABLE places (
    place_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name               TEXT UNIQUE NOT NULL,
    original_form      TEXT NOT NULL,
    normalization_rule TEXT NOT NULL,
    source_id          TEXT NOT NULL REFERENCES sources(source_id),
    raw_line           INTEGER NOT NULL,
    notes              TEXT
);

CREATE TABLE tags (
    tag_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    tag       TEXT UNIQUE NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    raw_line  INTEGER NOT NULL,
    notes     TEXT NOT NULL
);

-- Link tables carry their own source document + page line (derived from fact).
CREATE TABLE fact_people (
    fact_id   TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    person_id INTEGER NOT NULL REFERENCES people(person_id),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    raw_line  INTEGER NOT NULL,
    PRIMARY KEY (fact_id, person_id)
);

CREATE TABLE fact_places (
    fact_id  TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    place_id INTEGER NOT NULL REFERENCES places(place_id),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    raw_line  INTEGER NOT NULL,
    PRIMARY KEY (fact_id, place_id)
);

CREATE TABLE fact_tags (
    fact_id   TEXT NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    tag_id    INTEGER NOT NULL REFERENCES tags(tag_id),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    raw_line  INTEGER NOT NULL,
    PRIMARY KEY (fact_id, tag_id)
);

CREATE INDEX idx_facts_year ON facts(year_start, year_end);
CREATE INDEX idx_facts_period ON facts(period);
CREATE INDEX idx_facts_source ON facts(source_id);
CREATE INDEX idx_fact_people_person ON fact_people(person_id);
CREATE INDEX idx_fact_places_place ON fact_places(place_id);
CREATE INDEX idx_fact_tags_tag ON fact_tags(tag_id);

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
    f.date_original,
    f.year_start,
    f.year_end,
    f.date_precision,
    f.date_rule,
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
      WHERE ft.fact_id = f.id) AS tags,
    f.notes
FROM facts f
JOIN sources s ON s.source_id = f.source_id;

CREATE VIEW v_name_normalizations AS
SELECT 'person' AS kind, p.person_id AS entity_id, p.name AS normalized_name,
       p.original_form, p.normalization_rule, p.source_id, s.citation,
       p.raw_line, p.notes
  FROM people p JOIN sources s ON s.source_id = p.source_id
UNION ALL
SELECT 'place' AS kind, pl.place_id AS entity_id, pl.name AS normalized_name,
       pl.original_form, pl.normalization_rule, pl.source_id, s.citation,
       pl.raw_line, pl.notes
  FROM places pl JOIN sources s ON s.source_id = pl.source_id;

CREATE TABLE db_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--allow-drop",
        action="store_true",
        help="allow removing fact ids that exist in the previous database",
    )
    args = parser.parse_args()

    data = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
    norm_doc = json.loads(NORMS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    source_meta = data["sources"]
    facts = data["facts"]

    norms: dict[tuple[str, str], dict] = {}
    for entry in norm_doc["entries"]:
        key = (entry["kind"], entry["normalized"])
        if key in norms:
            raise SystemExit(f"Duplicate normalization entry: {key}")
        norms[key] = entry

    # --- stable ids: unique, well-formed, and never renumbered/dropped ----
    new_ids: list[str] = []
    for f in facts:
        fid = f.get("id", "")
        if not ID_RE.match(fid):
            raise SystemExit(f"Fact id missing or malformed: {fid!r} (expected F###)")
        new_ids.append(fid)
    if len(set(new_ids)) != len(new_ids):
        dupes = sorted({x for x in new_ids if new_ids.count(x) > 1})
        raise SystemExit(f"Duplicate fact ids in JSON: {dupes}")
    new_id_set = set(new_ids)

    if DB_PATH.exists() and not args.allow_drop:
        old_conn = sqlite3.connect(DB_PATH)
        try:
            old_ids = {r[0] for r in old_conn.execute("SELECT id FROM facts")}
        except sqlite3.Error:
            old_ids = set()
        finally:
            old_conn.close()
        missing = sorted(old_ids - new_id_set)
        if missing:
            raise SystemExit(
                "Refusing to drop existing fact ids (stable ids must not be "
                f"renumbered or removed): {missing}. Use --allow-drop only for "
                "a deliberate removal."
            )

    # --- raw texts and quote check before touching the old database ------
    raw_cache = {
        sid: (RAW_DIR / m["file"]).read_text(encoding="utf-8")
        for sid, m in manifest.items()
        if (RAW_DIR / m["file"]).exists()
    }
    failures: list[str] = []
    checked_rows: list[tuple[str, int | None]] = []
    for f in facts:
        fid = f["id"]
        sid = f["source_id"]
        if sid not in raw_cache:
            failures.append(f"{fid}: no raw source file for {sid}")
            checked_rows.append((fid, None))
            continue
        ok, line_no = find_line_and_check(raw_cache[sid], f["quote"])
        if not ok:
            failures.append(f"{fid} [{sid}]: quote not found in raw source: {f['quote'][:60]}...")
        if not f.get("date_original") or not f.get("date_rule"):
            failures.append(f"{fid}: date_original/date_rule is required")
        if f["date_precision"] != "year" and not f.get("notes"):
            failures.append(f"{fid}: non-exact date requires an uncertainty note")
        checked_rows.append((fid, line_no))
    if failures:
        for msg in failures:
            print("[VERIFY FAIL]", msg)
        raise SystemExit(f"{len(failures)} validation failure(s); old database left untouched")

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    if TMP_PATH.exists():
        TMP_PATH.unlink()

    conn = sqlite3.connect(TMP_PATH)
    try:
        conn.executescript(SCHEMA)
        conn.execute("PRAGMA foreign_keys = ON")

        # --- sources -----------------------------------------------------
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

        # --- facts -------------------------------------------------------
        people_cache: dict[str, int] = {}
        places_cache: dict[str, int] = {}
        tags_cache: dict[str, int] = {}
        missing_norms: list[str] = []

        def get_entity_id(cache: dict[str, int], kind: str, name: str) -> int:
            if name in cache:
                return cache[name]
            norm = norms.get((kind, name))
            if norm is None:
                missing_norms.append(f"{kind}:{name}")
                # placeholder id only to let validation collect all errors
                return -1
            table, col = ("people", "person_id") if kind == "person" else ("places", "place_id")
            cur = conn.execute(
                f"""INSERT INTO {table}
                    (name, original_form, normalization_rule, source_id, raw_line, notes)
                    VALUES (?,?,?,?,?,?)""",
                (
                    name,
                    norm["original_form"],
                    norm["normalization_rule"],
                    norm["source_id"],
                    norm["raw_line"],
                    norm.get("notes"),
                ),
            )
            cache[name] = int(cur.lastrowid)
            return cache[name]

        def get_tag_id(tag: str, source_id: str, raw_line: int, fact_id: str) -> int:
            if tag not in tags_cache:
                cur = conn.execute(
                    """INSERT INTO tags (tag, source_id, raw_line, notes)
                       VALUES (?,?,?,?)""",
                    (
                        tag,
                        source_id,
                        raw_line,
                        f"受控主题词（非史料原词）；首见于 {fact_id} 所在行。",
                    ),
                )
                tags_cache[tag] = int(cur.lastrowid)
            return tags_cache[tag]

        for f, (fid, line_no) in zip(facts, checked_rows):
            sid = f["source_id"]
            if line_no is None:
                continue  # already recorded in failures
            conn.execute(
                """INSERT INTO facts
                   (id, date_text, date_original, year_start, year_end,
                    date_precision, date_rule, period, summary, quote,
                    source_id, locator, raw_line, notes)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    fid,
                    f["date_text"],
                    f["date_original"],
                    f.get("year_start"),
                    f.get("year_end"),
                    f["date_precision"],
                    f["date_rule"],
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
                pid = get_entity_id(people_cache, "person", name)
                if pid != -1:
                    conn.execute(
                        """INSERT OR IGNORE INTO fact_people
                           (fact_id, person_id, source_id, raw_line) VALUES (?,?,?,?)""",
                        (fid, pid, sid, line_no),
                    )
            for place in f.get("places", []):
                plid = get_entity_id(places_cache, "place", place)
                if plid != -1:
                    conn.execute(
                        """INSERT OR IGNORE INTO fact_places
                           (fact_id, place_id, source_id, raw_line) VALUES (?,?,?,?)""",
                        (fid, plid, sid, line_no),
                    )
            for tag in f.get("tags", []):
                tid = get_tag_id(tag, sid, line_no, fid)
                conn.execute(
                    """INSERT OR IGNORE INTO fact_tags
                       (fact_id, tag_id, source_id, raw_line) VALUES (?,?,?,?)""",
                    (fid, tid, sid, line_no),
                )

        if missing_norms:
            raise SystemExit(
                "Names missing from name_normalizations.json (add original_form, "
                f"normalization_rule, source_id, raw_line): {sorted(set(missing_norms))}"
            )

        # --- FTS index ---------------------------------------------------
        rows = conn.execute(
            """SELECT f.id, f.summary, f.quote,
                      COALESCE(v.names, ''), COALESCE(v.places, '')
                 FROM facts f JOIN v_facts_full v ON v.id = f.id"""
        ).fetchall()
        conn.executemany(
            "INSERT INTO facts_fts (fact_id, summary, quote, names, places) VALUES (?,?,?,?,?)",
            rows,
        )

        # --- meta --------------------------------------------------------
        built_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        count = lambda table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        main_tables = [
            "sources", "facts", "people", "places", "tags",
            "fact_people", "fact_places", "fact_tags",
        ]
        total_rows = sum(count(t) for t in main_tables)
        meta = {
            "schema_version": "2",
            "built_at_utc": built_at,
            "fact_count": str(count("facts")),
            "source_count": str(count("sources")),
            "people_count": str(count("people")),
            "place_count": str(count("places")),
            "tag_count": str(count("tags")),
            "total_data_rows": str(total_rows),
            "quote_verification": "all quotes matched raw source text and raw_line",
            "project": "DHG508 week-04 Great Wall mini database",
        }
        conn.executemany("INSERT INTO db_meta (key, value) VALUES (?,?)", meta.items())

        conn.commit()
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if fk_errors or integrity != "ok":
            raise SystemExit(f"Database check failed: integrity={integrity}, fk_errors={fk_errors}")
    except Exception:
        conn.close()
        if TMP_PATH.exists():
            TMP_PATH.unlink()
        raise
    conn.close()

    os.replace(TMP_PATH, DB_PATH)

    print(
        f"Built {DB_PATH} ({DB_PATH.stat().st_size:,} bytes): "
        f"{len(facts)} facts, {len(source_meta)} sources, "
        f"{len(people_cache)} people, {len(places_cache)} places, "
        f"{len(tags_cache)} tags, {total_rows} data rows total"
    )
    print(f"Integrity: {integrity}; foreign-key errors: 0")
    print(f"Quote verification: {len(facts)}/{len(facts)} matched raw source text")


if __name__ == "__main__":
    main()
