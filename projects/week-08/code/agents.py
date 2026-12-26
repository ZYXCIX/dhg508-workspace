#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Autonomous agent runner + SQLite knowledge retrieval + real API logging
for '孔子适周问礼' (Confucius & Lao Dan).

Supports:
  - DeepSeek official Chat Completions API (https://api.deepseek.com/chat/completions)

Every API call (prompt, perception input, raw model output, token usage, cost
in USD, latency, and world validation outcome) is appended to
`artifacts/logs/api_calls.jsonl`. The API key is read strictly from environment
variables or `.env` (never committed to Git or exposed to the browser).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
DB_PATH = ROOT / "web" / "ask_rites.db"
SKILLS_DIR = ROOT / "skills"
LOG_DIR = ROOT / "artifacts" / "logs"
CALL_LOG_PATH = LOG_DIR / "api_calls.jsonl"

# Reference pricing per 1M tokens (USD) for transparent cost accounting
# DeepSeek V3 / deepseek-chat official standard pricing:
#   cache hit input: $0.07 / 1M, cache miss input: $0.27 / 1M, output: $1.10 / 1M
PRICING_PER_1M_USD: dict[str, dict[str, float]] = {
    "deepseek-chat": {"input": 0.27, "cache_hit": 0.07, "output": 1.10},
    "deepseek-reasoner": {"input": 0.55, "cache_hit": 0.14, "output": 2.19},
    "deepseek-flash": {"input": 0.15, "cache_hit": 0.04, "output": 0.60},
    "default": {"input": 0.30, "cache_hit": 0.10, "output": 1.20},
}


def load_dotenv(path: Path = ENV_FILE) -> None:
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
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def provider_status() -> dict[str, Any]:
    load_dotenv()
    ds_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    ds_model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat").strip() or "deepseek-chat"
    ds_url = (
        os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip().rstrip("/")
        or "https://api.deepseek.com"
    )
    return {
        "configured": bool(ds_key),
        "provider": "deepseek",
        "active_provider": "deepseek" if ds_key else None,
        "model": ds_model,
        "base_url": ds_url,
        "deepseek": {"has_key": bool(ds_key), "model": ds_model, "base_url": ds_url},
    }


def load_skill_prompt(agent_id: str) -> str:
    skill_file = SKILLS_DIR / agent_id / "SKILL.md"
    if not skill_file.is_file():
        raise FileNotFoundError(f"Missing skill file: {skill_file}")
    text = skill_file.read_text(encoding="utf-8")
    # Strip YAML frontmatter to save prompt tokens
    text = re.sub(r"^---\n[\s\S]*?\n---\n+", "", text)
    return text.strip()


def retrieve_relevant_memories(conn: sqlite3.Connection, perception: dict[str, Any], limit: int = 4) -> list[dict[str, str]]:
    """Retrieve era-accessible historical passages from SQLite matching the current place,
    objects, or recent spoken words. Passages marked `era_accessible_to_agents = 0`
    (e.g. later Warring States Zhuangzi meta-commentary) are strictly excluded.
    """
    place_id = perception["you"]["current_place_id"]
    context_blob = json.dumps(perception["recent_audible_or_visible_events_here"], ensure_ascii=False)
    context_blob += " " + json.dumps(perception["surroundings"]["objects_visible_here"], ensure_ascii=False)

    place_boost_keywords: dict[str, list[str]] = {
        "gate_carriage": ["适周", "一乘车", "南宫敬叔", "年少好礼", "礼容", "车马", "竖子", "孔子"],
        "courtyard": ["适周", "问礼", "吾从周", "礼", "仁", "君子"],
        "archive_hall": ["守藏室", "丧礼", "日食", "宗庙", "史佚", "骄气", "送言", "道法自然", "上善若水", "见素抱朴", "守静", "不争", "知者不言", "礼者忠信之薄", "仁", "礼", "君子", "为政以德", "克己复礼", "大同", "小康", "自知者明"],
        "ancestral_yard": ["金人", "三缄其口", "欹器", "宥坐之器", "慎言", "讷于言", "谦", "上善若水", "江海", "处下", "注水", "虚则欹", "中则正", "满则覆"],
        "mingtang_wall": ["明堂", "墉画", "周公", "大同", "小康", "天下为公", "吾从周", "礼义为纪"],
    }
    boost = set(place_boost_keywords.get(place_id, []))

    rows = conn.execute(
        """
        SELECT passage_id, work, topic, agent_memory_summary, keywords_json
        FROM passages
        WHERE era_accessible_to_agents = 1
        ORDER BY passage_id
        """
    ).fetchall()

    scored: list[tuple[int, sqlite3.Row]] = []
    for r in rows:
        kws = json.loads(r["keywords_json"])
        score = 0
        for kw in kws:
            if kw in context_blob:
                score += 2 + min(len(kw), 7)
            if kw in boost:
                score += 4
        scored.append((score, r))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["passage_id"]))
    chosen = [r for sc, r in scored[:limit] if sc > 0] or [r for _, r in scored[:2]]
    return [
        {
            "passage_id": r["passage_id"],
            "topic": r["topic"],
            "memory": r["agent_memory_summary"],
        }
        for r in chosen
    ]


def estimate_cost_usd(model: str, usage: dict[str, Any]) -> float:
    rates = PRICING_PER_1M_USD.get(model, PRICING_PER_1M_USD["default"])
    prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
    completion_tokens = int(usage.get("completion_tokens", 0) or 0)
    cache_hit = int(usage.get("prompt_cache_hit_tokens", 0) or 0)
    cache_miss = int(usage.get("prompt_cache_miss_tokens", max(0, prompt_tokens - cache_hit)) or 0)

    usd = (
        cache_hit * rates["cache_hit"]
        + cache_miss * rates["input"]
        + completion_tokens * rates["output"]
    ) / 1_000_000.0
    return round(usd, 7)


def extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = (raw_text or "").strip()
    # Strip optional markdown code fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    # Fallback: locate first {...} block
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        obj = json.loads(m.group(0))
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"Model did not return valid JSON object: {raw_text[:200]}")


class MissingAPIKeyError(RuntimeError):
    pass


def call_agent_api(
    agent_id: str,
    perception: dict[str, Any],
    conn: sqlite3.Connection,
    custom_model: str | None = None,
) -> dict[str, Any]:
    """Send ONE compact, incremental perception payload for `agent_id` to DeepSeek,
    parse the proposed JSON action, and return both the proposal and full telemetry
    for logging.
    """
    status = provider_status()
    if not status["configured"]:
        raise MissingAPIKeyError(
            "未检测到 DeepSeek API Key：请在项目根目录 `.env` 或环境变量中设置 `DEEPSEEK_API_KEY`。"
        )

    provider = "deepseek"
    api_key = os.environ["DEEPSEEK_API_KEY"].strip()
    base_url = status["base_url"]
    model = (custom_model or status["model"]).strip()
    endpoint = f"{base_url}/chat/completions"

    skill_instructions = load_skill_prompt(agent_id)
    memories = retrieve_relevant_memories(conn, perception, limit=4)

    system_prompt = (
        f"{skill_instructions}\n\n"
        "【言行逻辑硬性守则】\n"
        "1. 只能针对 `perception` 中同处一地的人或物行动与发言；若想见的人不在当前地点，必须先 move_to 沿相邻通路前往，不可隔室对话或对空气长篇独白。\n"
        "2. 初见前辈或同处一室尚未行揖礼时，先 bow 再发言；发言、行礼、观物都要面向对象（世界会按你的动作目标自动让你面向该人/物）。同处一室时不要背对或侧身对人说话。\n"
        "3. 行动须与言语前后一致：说了“入内”“前往”“往见”下一步就应 move_to；要 inspect 某物必须人在该物所在处；注水只在宥坐欹器所在的庙阶前。\n"
        "4. 不要原地重复空谈：每次发言须承接刚才的见闻、对方的话或具体礼制/哲理问题，逐渐推进论题；若正在静观、理简或对方尚未开言，可选 remain_silent。\n"
        "5. 自由延伸的对话与行动可以超出“适周问礼”字面记载，但必须符合你的历史人格、学问与著作思想"
        "（孔丘：祖述周礼、克己复礼为仁、忠恕、好学敏求、入太庙每事问、和而不同、讷言敏行、知其不可而为之；"
        "老聃：道法自然、上善若水、处下不争、见素抱朴少私寡欲、致虚守静、知者不言、慈俭不敢为天下先、祸福相倚）。"
        "绝不可说出《论语》《道德经》等后世书名、后世弟子/朝代名或秦汉以后词汇。\n\n"
        "【输出格式硬性要求】\n"
        "只输出一个合法 JSON 对象，不要包含 Markdown 代码块或多余解释。\n"
        "你只能从 user 消息 `perception.available_actions` 列出的合法目标中选择一个动作。"
    )

    user_payload = {
        "historical_memories_recalled": memories,
        "perception": perception,
    }
    user_content = json.dumps(user_payload, ensure_ascii=False, separators=(",", ":"))

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]

    req_body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.55,
        "max_tokens": 260,
        "response_format": {"type": "json_object"},
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    t0 = time.perf_counter()
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(req_body, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"DeepSeek HTTP {exc.code}: {err_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接 DeepSeek API ({endpoint}): {exc}") from exc

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    resp_json = json.loads(raw_bytes.decode("utf-8"))
    choice = (resp_json.get("choices") or [{}])[0]
    raw_content = (choice.get("message") or {}).get("content") or ""
    usage = resp_json.get("usage") or {}
    cost_usd = estimate_cost_usd(model, usage)

    proposal = extract_json_object(raw_content)

    record = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "turn": perception["turn"],
        "agent_id": agent_id,
        "provider": provider,
        "model": resp_json.get("model") or model,
        "latency_ms": latency_ms,
        "usage": {
            "prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
            "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
            "total_tokens": int(usage.get("total_tokens", 0) or 0),
            "prompt_cache_hit_tokens": int(usage.get("prompt_cache_hit_tokens", 0) or 0),
        },
        "cost_usd": cost_usd,
        "retrieved_passages": [m["passage_id"] for m in memories],
        "messages_sent": messages,
        "raw_output": raw_content,
        "parsed_proposal": proposal,
    }
    return record


def append_call_log(record: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with CALL_LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_call_logs(limit: int = 50) -> dict[str, Any]:
    if not CALL_LOG_PATH.is_file():
        return {"total_calls": 0, "total_tokens": 0, "total_cost_usd": 0.0, "recent_calls": []}

    records: list[dict[str, Any]] = []
    total_tokens = 0
    total_cost = 0.0
    for line in CALL_LOG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        records.append(rec)
        total_tokens += int(rec.get("usage", {}).get("total_tokens", 0) or 0)
        total_cost += float(rec.get("cost_usd", 0.0) or 0.0)

    # Return compact view for the web UI (preserving full prompt/input/output in details)
    return {
        "total_calls": len(records),
        "total_tokens": total_tokens,
        "total_cost_usd": round(total_cost, 6),
        "log_file": "artifacts/logs/api_calls.jsonl",
        "recent_calls": records[-limit:],
    }
