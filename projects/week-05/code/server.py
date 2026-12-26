#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Great Wall Archive — Python server + one HTML page (standard library only).

Serves:
  GET  /                    single-page app (code/web/index.html)
  GET  /api/meta            database counts, periods, DeepSeek configuration status
  GET  /api/search          read-only search/browse over the SQLite database
  GET  /api/facts/<id>      one fact with raw quote, source and name normalization
  POST /api/ask             retrieve facts from SQLite + real DeepSeek Chat Completions call

The DeepSeek call follows the official API docs (https://api-docs.deepseek.com/,
fetched 2026-12-26): POST https://api.deepseek.com/chat/completions,
model "deepseek-flash", Bearer key from DEEPSEEK_API_KEY (server-side only).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sqlite3
import sys
import traceback
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:  # Optional: improves simplified/traditional matching for quotes; server works without it.
    from zhconv import convert as _zh_convert  # type: ignore
except Exception:  # noqa: BLE001
    _zh_convert = None

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "artifacts" / "great_wall.db"
WEB_PAGE = Path(__file__).resolve().parent / "web" / "index.html"
QUESTIONS_FILE = ROOT / "questions.md"
ENV_FILE = ROOT / ".env"

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
MAX_BODY_BYTES = 32 * 1024
MAX_QUESTION_CHARS = 1000


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

def load_dotenv(path: Path = ENV_FILE) -> None:
    """Load simple KEY=VALUE lines from a local .env (ignored by Git).

    Existing environment variables are never overwritten.
    """
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def deepseek_config() -> dict:
    return {
        "api_key": os.environ.get("DEEPSEEK_API_KEY", "").strip(),
        "base_url": os.environ.get("DEEPSEEK_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/") or DEFAULT_BASE_URL,
        "model": os.environ.get("DEEPSEEK_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
        "thinking": os.environ.get("DEEPSEEK_THINKING", "disabled").strip().lower(),
        "reasoning_effort": os.environ.get("DEEPSEEK_REASONING_EFFORT", "low").strip().lower(),
    }


# --------------------------------------------------------------------------- #
# Database helpers (read-only)
# --------------------------------------------------------------------------- #

class DatabaseUnavailable(RuntimeError):
    pass


def db_path() -> Path:
    override = os.environ.get("GREAT_WALL_DB", "").strip()
    return Path(override).expanduser().resolve() if override else DEFAULT_DB


def connect_db() -> sqlite3.Connection:
    path = db_path()
    if not path.is_file():
        raise DatabaseUnavailable(
            "数据库不存在：请先在项目根目录运行 `python -X utf8 code/build_db.py` 生成 artifacts/great_wall.db。"
        )
    uri = path.resolve().as_uri() + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise DatabaseUnavailable(f"无法只读打开数据库：{exc}") from exc
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def fetch_all_facts(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT v.*, s.url, s.raw_file, s.work, s.chapter
        FROM v_facts_full v
        JOIN sources s ON s.source_id = v.source_id
        ORDER BY v.id
        """
    ).fetchall()
    return [dict(r) for r in rows]


EXTRA_PERIOD_TERMS = ["战国", "秦", "西汉", "新", "东汉", "北魏", "北齐", "隋", "唐", "宋", "金", "明", "清"]


def fetch_lexicon(conn: sqlite3.Connection) -> dict:
    people = [r["name"] for r in conn.execute("SELECT name FROM people ORDER BY name")]
    places = [r["name"] for r in conn.execute("SELECT name FROM places ORDER BY name")]
    tags = [r["tag"] for r in conn.execute("SELECT tag FROM tags ORDER BY tag")]
    periods = [r["period"] for r in conn.execute("SELECT DISTINCT period FROM facts ORDER BY period")]
    works = [r["work"] for r in conn.execute("SELECT DISTINCT work FROM sources ORDER BY work")]
    aliases = [
        {"kind": r["kind"], "normalized_name": r["normalized_name"], "original_form": r["original_form"]}
        for r in conn.execute("SELECT kind, normalized_name, original_form FROM v_name_normalizations")
    ]
    return {
        "people": people, "places": places, "tags": tags,
        "periods": periods, "works": works, "aliases": aliases,
    }


def get_meta(conn: sqlite3.Connection) -> dict:
    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM db_meta")}
    periods = [
        {"period": r["period"], "count": r["n"]}
        for r in conn.execute("SELECT period, COUNT(*) AS n FROM facts GROUP BY period ORDER BY n DESC, period")
    ]
    cfg = deepseek_config()
    return {
        "project": "DHG508 week-06 Great Wall Archive",
        "schema_version": meta.get("schema_version"),
        "built_at_utc": meta.get("built_at_utc"),
        "counts": {
            "facts": int(meta.get("fact_count", 0)),
            "sources": int(meta.get("source_count", 0)),
            "people": int(meta.get("people_count", 0)),
            "places": int(meta.get("place_count", 0)),
            "tags": int(meta.get("tag_count", 0)),
            "rows": int(meta.get("total_data_rows", 0)),
        },
        "periods": periods,
        "deepseek": {
            "configured": bool(cfg["api_key"]),
            "model": cfg["model"],
            "thinking": cfg["thinking"],
        },
    }


# --------------------------------------------------------------------------- #
# Retrieval: light-weight character n-gram + entity scoring over 95 facts
# --------------------------------------------------------------------------- #

_PUNCT_RE = re.compile(r"[^\w\u4e00-\u9fff]+", re.UNICODE)
_ID_RE = re.compile(r"\bF\d{3}\b", re.IGNORECASE)
_STOP_CHARS = set("的了吗呢吧啊呀是在有和与或及就都也很把被为对从到问请问一下到底哪哪一年什么怎么为什么多少如何是否能否可以")


def _clean_query(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _compact(text: str) -> str:
    return _PUNCT_RE.sub("", (text or "").lower())


def _ngrams(text: str, lengths=(2, 3, 4)) -> set[str]:
    out: set[str] = set()
    n = len(text)
    for size in lengths:
        if n < size:
            continue
        for i in range(n - size + 1):
            gram = text[i : i + size]
            # Skip grams that are purely stop words or contain too many stop chars.
            if all(ch in _STOP_CHARS for ch in gram):
                continue
            if sum(ch in _STOP_CHARS for ch in gram) >= size - 1 and size >= 3:
                continue
            out.add(gram)
    return out


def _search_norm(text: str) -> str:
    text = text or ""
    if _zh_convert is not None:
        try:
            text = _zh_convert(text, "zh-cn")
        except Exception:  # noqa: BLE001
            pass
    return text.lower()


def _fact_fields(fact: dict) -> dict:
    return {
        "summary": fact.get("summary") or "",
        "names": fact.get("names") or "",
        "places": fact.get("places") or "",
        "tags": fact.get("tags") or "",
        "quote": fact.get("quote") or "",
        "date_text": fact.get("date_text") or "",
        "notes": fact.get("notes") or "",
        "citation": fact.get("citation") or "",
    }


FIELD_WEIGHTS = {
    "summary": 3.0,
    "names": 2.5,
    "places": 2.5,
    "tags": 2.5,
    "quote": 1.5,
    "date_text": 1.0,
    "notes": 0.5,
    "citation": 0.3,
}

FACT_FIELD_NAMES = ("summary", "names", "places", "tags", "quote", "date_text", "notes", "citation")
_QUOTED_RE = re.compile(r"[“\"「『']([^”\"」』']{1,6})[”\"」』']")


def _isolated(term: str, text: str) -> bool:
    """True if a single-character term stands alone (e.g. 唐 in 汉、唐、宋)."""
    return re.search(r"(?<![\u4e00-\u9fff])" + re.escape(term) + r"(?![\u4e00-\u9fff])", text) is not None


def search_facts(
    conn: sqlite3.Connection,
    question: str,
    limit: int = 8,
    period: str | None = None,
) -> tuple[list[dict], int]:
    """Return (top facts with '_score', total positive-score matches)."""
    query = _clean_query(question)
    facts = fetch_all_facts(conn)
    if period:
        facts = [f for f in facts if f.get("period") == period]

    if not query:
        total = len(facts)
        return [{**f, "_score": 0.0} for f in facts[:limit]], total

    lexicon = fetch_lexicon(conn)
    q_norm = _search_norm(query)
    q_compact = _compact(q_norm)
    id_hits = {m.upper() for m in _ID_RE.findall(query)}

    # Entities known to the database that appear in the user's question.
    # term -> set(kind) where kind is person/place/tag/period/work.
    entity_kinds: dict[str, set[str]] = {}

    def add_entity_force(term: str, kind: str) -> None:
        t = _search_norm(term)
        if t:
            entity_kinds.setdefault(t, set()).add(kind)

    def add_entity(term: str, kind: str) -> None:
        t = _search_norm(term)
        if not t:
            return
        if len(t) >= 2 and t in q_norm:
            add_entity_force(t, kind)
        elif len(t) == 1 and t in q_norm:
            add_entity_force(t, kind)

    for group, kind in (("people", "person"), ("places", "place"), ("tags", "tag"),
                        ("periods", "period"), ("works", "work")):
        for term in lexicon[group]:
            add_entity(term, kind)
    for term in EXTRA_PERIOD_TERMS:
        add_entity(term, "period")

    # Resolve explicitly quoted aliases via name normalization (e.g. “襄” → 完颜襄).
    for quoted in _QUOTED_RE.findall(query):
        qt = _search_norm(quoted)
        if not qt:
            continue
        for alias in lexicon["aliases"]:
            if qt == _search_norm(alias["original_form"]):
                add_entity_force(alias["normalized_name"], alias["kind"])
        for group, kind in (("people", "person"), ("places", "place")):
            for term in lexicon[group]:
                if qt == _search_norm(term):
                    add_entity_force(term, kind)

    # Character n-grams from the question, kept only if they occur in the DB.
    field_cache = {f["id"]: {k: _search_norm(v) for k, v in _fact_fields(f).items()} for f in facts}
    all_texts = [" ".join(fields.values()) for fields in field_cache.values()]
    grams = _ngrams(q_compact)
    df: dict[str, int] = {}
    for gram in grams:
        count = sum(1 for text in all_texts if gram in text)
        if count:
            df[gram] = count
    n_docs = len(facts) or 1
    gram_weights = {
        gram: (0.35 + 0.25 * len(gram)) * math.log((n_docs + 1) / (count + 0.5))
        for gram, count in df.items()
    }

    entity_weights: dict[str, float] = {}
    for term in entity_kinds:
        count = sum(1 for text in all_texts if term in text)
        if count:
            entity_weights[term] = 2.0 + len(term) * 0.8 + math.log((n_docs + 1) / (count + 0.5))

    # Dynasty/period words in the question boost rows whose `period` matches.
    period_terms = [term for term, kinds in entity_kinds.items() if "period" in kinds and len(term) <= 2]
    period_terms = [t for t in period_terms if any(t in (f.get("period") or "") for f in facts)]

    scored: list[dict] = []
    for fact in facts:
        fields = field_cache[fact["id"]]
        score = 0.0

        for gram, weight in gram_weights.items():
            for field, text in fields.items():
                if gram in text:
                    occurrences = min(text.count(gram), 3)
                    score += weight * FIELD_WEIGHTS[field] * (0.5 + 0.5 * occurrences)

        for term, weight in entity_weights.items():
            kinds = entity_kinds.get(term, set())
            if len(term) == 1:
                # Single-character terms: only exact tokens / isolated occurrences,
                # or substring inside a person/place token (e.g. 襄 → 完颜襄).
                for field in ("names", "places", "tags"):
                    tokens = [x.strip() for x in fields[field].split("、") if x.strip()]
                    if term in tokens:
                        score += weight * 2.5
                    elif field in ("names", "places") and kinds & {"person", "place"}:
                        if any(term in tok for tok in tokens):
                            score += weight * 2.2
                for field, mul in (("summary", 1.8), ("quote", 1.0), ("date_text", 0.4)):
                    if _isolated(term, fields[field]):
                        score += weight * mul
                if "person" in kinds or "place" in kinds:
                    for field, mul in (("summary", 1.2), ("quote", 0.8)):
                        if term in fields[field]:
                            score += weight * mul
            else:
                for field in ("names", "places", "tags"):
                    if term in fields[field]:
                        tokens = [x.strip() for x in fields[field].split("、")]
                        score += weight * (2.5 if term in tokens else 1.2)
                for field, mul in (("summary", 1.8), ("quote", 1.0), ("date_text", 0.4)):
                    if term in fields[field]:
                        score += weight * mul

        for term in period_terms:
            if term in (fact.get("period") or ""):
                score += 30.0 if len(term) >= 2 else 24.0

        if fact["id"].upper() in id_hits:
            score += 1000.0

        if score > 0:
            scored.append({**fact, "_score": round(score, 4)})

    scored.sort(key=lambda f: (-f["_score"], f["id"]))
    total = sum(1 for f in scored if f["_score"] > 0)
    return scored[:limit], total


def get_fact_detail(conn: sqlite3.Connection, fact_id: str) -> dict | None:
    row = conn.execute(
        """
        SELECT f.id, f.date_text, f.date_original, f.year_start, f.year_end,
               f.date_precision, f.date_rule, f.period, f.summary, f.quote,
               f.source_id, f.locator, f.raw_line, f.notes,
               s.citation, s.work, s.chapter, s.author, s.url, s.raw_file
        FROM facts f
        JOIN sources s ON s.source_id = f.source_id
        WHERE f.id = ?
        """,
        (fact_id,),
    ).fetchone()
    if row is None:
        return None
    fact = dict(row)

    def related(sql: str) -> list[dict]:
        return [dict(r) for r in conn.execute(sql, (fact_id,)).fetchall()]

    people = related(
        """
        SELECT p.name, p.original_form, p.normalization_rule, p.source_id, p.raw_line, p.notes
        FROM fact_people fp JOIN people p ON p.person_id = fp.person_id
        WHERE fp.fact_id = ? ORDER BY p.name
        """
    )
    places = related(
        """
        SELECT pl.name, pl.original_form, pl.normalization_rule, pl.source_id, pl.raw_line, pl.notes
        FROM fact_places fp JOIN places pl ON pl.place_id = fp.place_id
        WHERE fp.fact_id = ? ORDER BY pl.name
        """
    )
    tags = related(
        """
        SELECT t.tag, t.notes
        FROM fact_tags ft JOIN tags t ON t.tag_id = ft.tag_id
        WHERE ft.fact_id = ? ORDER BY t.tag
        """
    )
    return {"fact": fact, "people": people, "places": places, "tags": tags}


def retrieval_line(question: str, total: int, used: int) -> str:
    q = _clean_query(question)
    if len(q) > 60:
        q = q[:60] + "…"
    return f"检索：v_facts_full 关键词/实体匹配「{q}」，命中 {total} 条，取前 {used} 条。"


# --------------------------------------------------------------------------- #
# DeepSeek call (real API, official OpenAI-compatible Chat Completions format)
# --------------------------------------------------------------------------- #

SYSTEM_PROMPT = """你是“长城档案员”，只依据用户消息中提供的【数据库检索结果】和【未决问题】回答中国历代长城史事问题。

必须遵守：
1. 只使用检索结果中的条目；不得用常识、记忆或网络补充年代、数字、因果、人物或地点。检索结果没有答案时，回答“数据库中暂未收录相关记载”，并说明检索范围。问题前提与库内记载冲突时，先指出前提不成立，再给库内可证内容。
2. 每条陈述后附引用，格式为 [F### · 《书名》卷次《篇名》]，严格使用检索结果中的 id 和 citation，不得改动；不要编造 id、行号、原文或链接。
3. 直接引用原文时只能逐字复制检索结果里的 quote 字段并注明“原文摘录”；其余用现代汉语概括。
4. 日期保留原词与精度：date_precision 为 reign/circa/era/undated 时保留“在位时/约/时期/无纪年”，不写确定年份，不补月日。
5. 不同史料互异时并列各自出处，不擅自裁定；相关未决问题指向 questions.md 的条目编号。评价须写明是史料/史臣的评价，不是你的判断。
6. 与长城历史无关的请求直接说明不在范围内，不代答、不查库。
7. 不要写“检索：……”行（服务端会显示实际检索动作与命中数）。用简洁中文分点回答，3–5 条以内；不用表情、套话或元话语。"""


class DeepSeekError(RuntimeError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _format_context(matches: list[dict]) -> str:
    if not matches:
        return "（无命中：数据库中没有检索到相关条目。）"
    blocks = []
    for fact in matches:
        lines = [
            f"[{fact['id']}]",
            f"id: {fact['id']}",
            f"date_text: {fact.get('date_text') or ''}",
            f"date_precision: {fact.get('date_precision') or ''}",
            f"period: {fact.get('period') or ''}",
            f"summary: {fact.get('summary') or ''}",
            f"quote: {fact.get('quote') or ''}",
            f"citation: {fact.get('citation') or ''}",
            f"locator: {fact.get('locator') or ''}",
            f"raw_file:raw_line: {fact.get('raw_file') or ''}:{fact.get('raw_line')}",
            f"names: {fact.get('names') or '—'}",
            f"places: {fact.get('places') or '—'}",
            f"tags: {fact.get('tags') or '—'}",
            f"notes: {fact.get('notes') or '—'}",
        ]
        if fact.get("url"):
            lines.append(f"url: {fact['url']}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _read_questions() -> str:
    try:
        text = QUESTIONS_FILE.read_text(encoding="utf-8")
    except OSError:
        return "（questions.md 暂不可读）"
    # Keep the prompt bounded while preserving the leading numbered items.
    return text[:6000]


def _extract_error(body: bytes) -> tuple[str, str]:
    """Return (code, message) from a DeepSeek error response without echoing headers."""
    code = ""
    message = ""
    try:
        data = json.loads(body.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        data = None
    if isinstance(data, dict):
        err = data.get("error") if isinstance(data.get("error"), dict) else data
        code = str(err.get("code") or err.get("type") or "").strip()
        message = str(err.get("message") or "").strip()
    else:
        message = body.decode("utf-8", "replace").strip()[:500]
    return code, message[:800]


DEEPSEEK_ERROR_HINTS = {
    400: "请求格式错误（Invalid Format）",
    401: "API key 无效或认证失败（Authentication Fails）",
    402: "账户余额不足（Insufficient Balance）",
    408: "请求超时（Request Timeout）",
    413: "请求过大（Request Too Large）",
    422: "请求参数无效（Invalid Parameters）",
    429: "请求过于频繁，触发限流（Rate Limit Reached）",
    500: "DeepSeek 服务内部错误（Server Error）",
    503: "DeepSeek 服务过载（Server Overloaded）",
    504: "网关超时（Gateway Timeout）",
}


def call_deepseek(question: str, matches: list[dict], total: int) -> dict:
    cfg = deepseek_config()
    if not cfg["api_key"]:
        raise DeepSeekError(
            503,
            "missing_api_key",
            "未配置 DEEPSEEK_API_KEY：请在启动服务器前设置环境变量，或在项目根目录创建 .env 文件（该文件已被 .gitignore 忽略）。",
        )

    used = len(matches)
    public_context = _format_context(matches)
    user_content = (
        f"【用户问题】\n{question}\n\n"
        f"【数据库检索结果】共命中 {total} 条，提供前 {used} 条：\n{public_context}\n\n"
        f"【未决问题（questions.md）】\n{_read_questions()}"
    )

    payload: dict = {
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "stream": False,
        "max_tokens": 2048,
    }
    if cfg["thinking"] == "enabled":
        payload["thinking"] = {"type": "enabled"}
        effort = cfg["reasoning_effort"] if cfg["reasoning_effort"] in {"low", "high", "max"} else "low"
        payload["reasoning_effort"] = effort
    else:
        payload["thinking"] = {"type": "disabled"}
        payload["temperature"] = 0.2

    url = cfg["base_url"] + "/chat/completions"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {cfg['api_key']}",
            "User-Agent": "GreatWallArchive/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read() if hasattr(exc, "read") else b""
        code, upstream_message = _extract_error(body)
        hint = DEEPSEEK_ERROR_HINTS.get(exc.code, f"DeepSeek API 返回错误 HTTP {exc.code}")
        detail = f"：{upstream_message}" if upstream_message else ""
        raise DeepSeekError(exc.code, code or f"http_{exc.code}", f"{hint}{detail}") from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        raise DeepSeekError(502, "network_error", f"无法连接 DeepSeek API：{reason}") from exc
    except TimeoutError as exc:
        raise DeepSeekError(504, "timeout", "DeepSeek API 请求超时，请稍后重试。") from exc

    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise DeepSeekError(502, "invalid_response", "DeepSeek API 返回了无法解析的响应。") from exc

    choices = data.get("choices") if isinstance(data, dict) else None
    if not choices:
        upstream_code, upstream_message = _extract_error(raw)
        raise DeepSeekError(502, upstream_code or "empty_response",
                            f"DeepSeek API 没有返回答案：{upstream_message or '空响应'}")
    message = choices[0].get("message") or {}
    answer = (message.get("content") or "").strip()
    if not answer:
        raise DeepSeekError(502, "empty_answer", "DeepSeek API 返回了空答案，请重试。")

    valid_ids = {f["id"] for f in matches}
    cited_ids = sorted(set(re.findall(r"\bF\d{3}\b", answer)))
    return {
        "answer": answer,
        "reasoning_content": message.get("reasoning_content") or None,
        "model": data.get("model") or cfg["model"],
        "usage": data.get("usage") or {},
        "finish_reason": choices[0].get("finish_reason"),
        "cited_ids": cited_ids,
        "uncited_ids": sorted(valid_ids - set(cited_ids)),
        "unknown_cited_ids": sorted(set(cited_ids) - valid_ids),
    }


def _public_fact(fact: dict) -> dict:
    keys = (
        "id", "date_text", "date_original", "year_start", "year_end",
        "date_precision", "period", "summary", "quote", "source_id",
        "citation", "locator", "raw_line", "raw_file", "url",
        "names", "places", "tags", "notes",
    )
    out = {k: fact.get(k) for k in keys if k in fact}
    if "_score" in fact:
        out["score"] = fact["_score"]
    return out


# --------------------------------------------------------------------------- #
# HTTP handler
# --------------------------------------------------------------------------- #

class Handler(BaseHTTPRequestHandler):
    server_version = "GreatWallArchive/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:  # noqa: D401
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- responses --------------------------------------------------------- #
    def _send(self, status: int, body: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        if extra:
            for key, value in extra.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _error(self, status: int, code: str, message: str, **extra) -> None:
        payload = {"error": code, "message": message}
        payload.update(extra)
        self._json(status, payload)

    def _html(self, status: int, text: str) -> None:
        self._send(
            status,
            text.encode("utf-8"),
            "text/html; charset=utf-8",
            {
                "Content-Security-Policy": (
                    "default-src 'self'; img-src 'self' data:; "
                    "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                    "connect-src 'self'; base-uri 'none'; form-action 'self'"
                )
            },
        )

    # -- GET --------------------------------------------------------------- #
    def do_GET(self) -> None:  # noqa: N802
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            if path in ("/", "/index.html"):
                if not WEB_PAGE.is_file():
                    self._error(500, "missing_web_page", "缺少 code/web/index.html")
                    return
                self._html(200, WEB_PAGE.read_text(encoding="utf-8"))
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            if path == "/api/meta":
                with connect_db() as conn:
                    self._json(200, get_meta(conn))
                return
            if path == "/api/health":
                cfg = deepseek_config()
                self._json(200, {
                    "ok": db_path().is_file(),
                    "database": db_path().name,
                    "deepseek_configured": bool(cfg["api_key"]),
                    "model": cfg["model"],
                })
                return
            if path == "/api/search":
                self._handle_search(parsed)
                return
            if path.startswith("/api/facts/"):
                fact_id = path[len("/api/facts/"):].strip().upper()
                if not re.fullmatch(r"F\d{3}", fact_id):
                    self._error(400, "invalid_fact_id", "事实 id 格式应为 F001–F999。")
                    return
                with connect_db() as conn:
                    detail = get_fact_detail(conn, fact_id)
                if detail is None:
                    self._error(404, "not_found", f"数据库中没有 {fact_id}。")
                    return
                self._json(200, detail)
                return
            self._error(404, "not_found", "路径不存在。")
        except DatabaseUnavailable as exc:
            self._error(503, "database_unavailable", str(exc))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            self._error(500, "internal_error", "服务器内部错误，请查看服务器日志。")

    def _handle_search(self, parsed) -> None:
        params = parse_qs(parsed.query)
        q = (params.get("q", [""])[0] or "").strip()
        period = (params.get("period", [""])[0] or "").strip() or None
        try:
            limit = int(params.get("limit", ["20"])[0])
        except ValueError:
            limit = 20
        limit = max(1, min(limit, 100))
        with connect_db() as conn:
            matches, total = search_facts(conn, q, limit=limit, period=period)
        self._json(200, {
            "query": q,
            "period": period,
            "count": total,
            "limit": limit,
            "results": [_public_fact(f) for f in matches],
        })

    # -- POST -------------------------------------------------------------- #
    def do_POST(self) -> None:  # noqa: N802
        try:
            parsed = urlparse(self.path)
            if parsed.path != "/api/ask":
                self._error(404, "not_found", "路径不存在。")
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            if length <= 0:
                self._error(400, "empty_body", "请求体为空，需要 JSON：{\"question\": \"...\"}。")
                return
            if length > MAX_BODY_BYTES:
                self._error(413, "request_too_large", "请求体过大。")
                return
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self._error(400, "invalid_json", "请求体不是合法的 UTF-8 JSON。")
                return
            question = body.get("question") if isinstance(body, dict) else None
            if not isinstance(question, str) or not question.strip():
                self._error(400, "missing_question", "请提供非空的 question 字段。")
                return
            question = question.strip()
            if len(question) > MAX_QUESTION_CHARS:
                self._error(400, "question_too_long", f"问题过长（上限 {MAX_QUESTION_CHARS} 字）。")
                return

            with connect_db() as conn:
                matches, total = search_facts(conn, question, limit=8)

            result = call_deepseek(question, matches, total)
            self._json(200, {
                "question": question,
                "answer": result["answer"],
                "retrieval": {
                    "query": question,
                    "total": total,
                    "used": len(matches),
                    "line": retrieval_line(question, total, len(matches)),
                },
                "sources": [_public_fact(f) for f in matches],
                "model": result["model"],
                "usage": result["usage"],
                "finish_reason": result["finish_reason"],
                "cited_ids": result["cited_ids"],
                "uncited_ids": result["uncited_ids"],
                "unknown_cited_ids": result["unknown_cited_ids"],
            })
        except DatabaseUnavailable as exc:
            self._error(503, "database_unavailable", str(exc))
        except DeepSeekError as exc:
            self._error(exc.status if 400 <= exc.status < 600 else 502, exc.code, exc.message)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            self._error(500, "internal_error", "服务器内部错误，请查看服务器日志。")


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #

def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Great Wall Archive web app server")
    parser.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port (default: 8000)")
    args = parser.parse_args()

    if not db_path().is_file():
        print(
            "Database not found: {}\nRun `python -X utf8 code/build_db.py` first.".format(db_path()),
            file=sys.stderr,
        )
        return 1
    if not WEB_PAGE.is_file():
        print(f"Web page not found: {WEB_PAGE}", file=sys.stderr)
        return 1

    cfg = deepseek_config()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Great Wall Archive app running at http://{args.host}:{args.port}")
    print(f"Database: {db_path()}")
    print(
        "DeepSeek: {status} (model={model}, thinking={thinking})".format(
            status="configured" if cfg["api_key"] else "NOT configured — set DEEPSEEK_API_KEY to enable /api/ask",
            model=cfg["model"],
            thinking=cfg["thinking"],
        )
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
