#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
由一份或多份 records*.json 建立 SQLite 数据库（greatwall.db）。

数据来源（可同时传入多个 JSON，按顺序合并）
------------------------------------------
    records.json          《明史》79 条，人工校订，status=reviewed
    records_corpus.json   八部正史自动抽取，status=auto（extract_corpus.py 生成）

表结构
------
    meta(key, value)                        -- 数据源、说明、生成日期等
    works(id, title, author, dynasty,       -- 文献（正史）目录
          era, period, url, license, n)
    records(id, work_id, work, volume,      -- 每条长城记载
            section, line, dynasty, category, status, text)
    terms(term)                             -- 出现过的长城用词
    record_terms(record_id, term)           -- 记录与用词的多对多关系

只重建记录相关的表，geo_*（地图）表原样保留。

用法
----
    python build_db.py                          # records.json [+ records_corpus.json]
    python build_db.py in1.json in2.json out.db # 指定输入与输出
"""

import json
import os
import sqlite3
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSONS = [os.path.join(HERE, "records.json"),
                 os.path.join(HERE, "records_corpus.json")]
DEFAULT_DB = os.path.join(HERE, "greatwall.db")

SCHEMA = """
DROP TABLE IF EXISTS record_terms;
DROP TABLE IF EXISTS terms;
DROP TABLE IF EXISTS records;
DROP TABLE IF EXISTS works;
DROP TABLE IF EXISTS meta;

CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE works (
    id      TEXT PRIMARY KEY,
    title   TEXT NOT NULL,
    author  TEXT,
    dynasty TEXT,          -- 成书朝代
    era     TEXT,          -- 记述时代（用于筛选）
    period  TEXT,          -- 时间轴键：zhanguo/qin/han/beichao/sui/jin/ming
    url     TEXT,
    license TEXT,
    n       INTEGER
);

CREATE TABLE records (
    id       TEXT PRIMARY KEY,
    work_id  TEXT NOT NULL,
    work     TEXT NOT NULL,
    volume   TEXT NOT NULL,
    section  TEXT NOT NULL,
    line     INTEGER NOT NULL,
    dynasty  TEXT NOT NULL,          -- 记述时代
    category TEXT NOT NULL,
    status   TEXT NOT NULL DEFAULT 'auto',   -- reviewed / auto
    text     TEXT NOT NULL
);

CREATE TABLE terms (
    term TEXT PRIMARY KEY
);

CREATE TABLE record_terms (
    record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,
    term      TEXT NOT NULL REFERENCES terms(term),
    PRIMARY KEY (record_id, term)
);

CREATE INDEX idx_records_category ON records(category);
CREATE INDEX idx_records_volume   ON records(volume);
CREATE INDEX idx_records_section  ON records(section);
CREATE INDEX idx_records_line     ON records(line);
CREATE INDEX idx_records_dynasty  ON records(dynasty);
CREATE INDEX idx_records_status   ON records(status);
CREATE INDEX idx_records_work     ON records(work_id);
CREATE INDEX idx_record_terms_term ON record_terms(term);
"""

# 《明史》单源 JSON 没有 works 字段，按此补齐
MING_WORK = {
    "id": "MZ", "title": "明史", "author": "张廷玉等",
    "dynasty": "清", "era": "明", "period": "ming",
    "url": "records.json（本地，明史.txt）", "license": "公有领域（二十四史原文）",
}


def _load_docs(paths):
    docs = []
    for p in paths:
        if not os.path.isfile(p):
            print("WARN: 未找到 %s，跳过" % p)
            continue
        with open(p, "r", encoding="utf-8") as fh:
            docs.append(json.load(fh))
    return docs


def build(json_paths, db_path):
    docs = _load_docs(json_paths)
    if not docs:
        raise SystemExit("ERROR: 没有可用的输入 JSON")

    works = {}
    records = []
    sources, criteria, topics, generated = [], [], [], []

    for doc in docs:
        if doc.get("criteria"):
            criteria.append(doc["criteria"])
        if doc.get("topic"):
            topics.append(doc["topic"])
        if doc.get("source"):
            sources.append(doc["source"])
        if doc.get("generated"):
            generated.append(doc["generated"])

        for w in doc.get("works", []):
            works[w["id"]] = dict(w)

        print("  %-28s %4d 条" % (os.path.basename(str(doc.get("source", "?"))),
                                  len(doc.get("records", []))))
        for r in doc.get("records", []):
            wid = r.get("work_id")
            if wid is None:
                # 单源（明史）文档：补默认值
                wid = "MZ"
                works.setdefault("MZ", dict(MING_WORK))
                r = dict(r)
                r.setdefault("dynasty", "明")
                r.setdefault("status", "reviewed")
                r.setdefault("work", "明史")
                r.setdefault("section", r.get("section", "其他"))
            r = dict(r)
            r["work_id"] = wid
            r["work"] = works.get(wid, {}).get("title", r.get("work", ""))
            r["dynasty"] = r.get("dynasty") or works.get(wid, {}).get("era", "")
            r["status"] = r.get("status", "auto")
            records.append(r)

    # 去重（同一 id 只留第一条）
    seen, uniq = set(), []
    for r in records:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        uniq.append(r)
    records = uniq

    # 补每个文献的条数
    for wid, w in works.items():
        w["n"] = sum(1 for r in records if r["work_id"] == wid)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA)

        meta = {
            "source": " · ".join(dict.fromkeys(sources)) or "records.json",
            "source_path": "sources/raw/*.txt + 明史.txt",
            # 多源时以「通代」标准为准（带 works 的那份），单源则用其自身标准
            "criteria": next((c for d in docs for c in [d.get("criteria")]
                              if d.get("works") and c), None)
                        or criteria[0],
            "topic": next((t for d in docs for t in [d.get("topic")]
                           if d.get("works") and t), None)
                     or (topics[0] if topics else
                         "历代长城称谓不同：战国称长城/钜防，汉称塞/障塞，"
                         "北朝称长堑/塞围，金称界壕/壕堑，明称边墙/边垣"),
            "generated": max(generated) if generated else date.today().isoformat(),
            "count": str(len(records)),
            "works": str(len(works)),
            "reviewed": str(sum(1 for r in records if r["status"] == "reviewed")),
            "auto": str(sum(1 for r in records if r["status"] == "auto")),
        }
        conn.executemany("INSERT INTO meta(key, value) VALUES (?, ?)",
                         sorted(meta.items()))

        conn.executemany(
            "INSERT INTO works(id, title, author, dynasty, era, period, url, license, n) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            [(w.get("id"), w.get("title", ""), w.get("author", ""),
              w.get("dynasty", ""), w.get("era", ""), w.get("period", ""),
              w.get("url", ""), w.get("license", ""), int(w.get("n", 0)))
             for w in works.values()],
        )

        conn.executemany(
            "INSERT INTO records(id, work_id, work, volume, section, line, "
            "dynasty, category, status, text) VALUES (?,?,?,?,?,?,?,?,?,?)",
            [(r["id"], r["work_id"], r["work"], r.get("volume", "卷?"),
              r.get("section", "其他"), int(r.get("line", 0)), r["dynasty"],
              r.get("category", "记载"), r["status"], r.get("text", ""))
             for r in records],
        )

        all_terms = sorted({t for r in records for t in r.get("terms", [])})
        conn.executemany("INSERT INTO terms(term) VALUES (?)", [(t,) for t in all_terms])
        conn.executemany(
            "INSERT INTO record_terms(record_id, term) VALUES (?, ?)",
            [(r["id"], t) for r in records for t in r.get("terms", [])],
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "records": len(records),
        "works": len(works),
        "reviewed": sum(1 for r in records if r["status"] == "reviewed"),
        "auto": sum(1 for r in records if r["status"] == "auto"),
        "terms": len(all_terms),
        "record_terms": sum(len(r.get("terms", [])) for r in records),
    }


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    db_path = DEFAULT_DB
    if args and args[-1].endswith(".db"):
        db_path = args[-1]
        args = args[:-1]
    json_paths = args or [p for p in DEFAULT_JSONS if os.path.isfile(p)]

    if not json_paths:
        sys.stderr.write("ERROR: 找不到 records.json / records_corpus.json\n")
        return 1

    stats = build(json_paths, db_path)
    print(
        "Built %s  (records=%d [reviewed=%d, auto=%d], works=%d, terms=%d)"
        % (db_path, stats["records"], stats["reviewed"], stats["auto"],
           stats["works"], stats["terms"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
