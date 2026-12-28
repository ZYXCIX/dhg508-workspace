#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Autonomous agent runner + SQLite knowledge retrieval + real API logging
for '孔子适周问礼' (Confucius & Lao Dan).

Supports:
  - DeepSeek official Chat Completions API (https://api.deepseek.com/chat/completions)

Every API call (prompt, perception input, raw model output, token usage, cost
in USD, latency, and world validation outcome) is appended to
`artifacts/logs/api_calls.jsonl`; the API key is never written to that log.
`call_scene_dialogue` (the only LLM call path) requires the player-supplied
per-request `api_key` sent by the browser in `X-DeepSeek-Key` and never reads or
falls back to a server-side API key.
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
DB_PATH = ROOT / "web" / "five_scenes.db"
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
    # Test/capture hook: lets automated runs verify the honest "no API key" path
    # without touching .env or spending real API credits.
    if os.environ.get("JOURNEY_IGNORE_DOTENV") == "1":
        return
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return
    # Only non-secret provider config is loaded; API keys are never read from .env.
    allowed_keys = {"DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL"}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key in allowed_keys and key not in os.environ:
            os.environ[key] = val


def provider_status() -> dict[str, Any]:
    """Public provider configuration. The server-side API key is
    deliberately ignored: every model call uses the player-supplied key."""
    load_dotenv()
    ds_model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat").strip() or "deepseek-chat"
    ds_url = (
        os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip().rstrip("/")
        or "https://api.deepseek.com"
    )
    return {
        "configured": False,
        "provider": "deepseek",
        "active_provider": None,
        "model": ds_model,
        "base_url": ds_url,
        "key_source": "player_request_header",
        "deepseek": {"has_key": False, "model": ds_model, "base_url": ds_url},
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
        # Five-scene journey places (acts 1, 2, 4, 5)
        "lucheng_gate": ["鲁", "南宫敬叔", "适周", "一乘车", "两马", "竖子", "年少好礼", "束脩", "送人以言", "礼"],
        "wilds_song": ["宋不足征", "殷礼", "文献不足", "宋", "礼", "君子", "学"],
        "wilds_zheng": ["天子失官", "学在四夷", "郯子", "四夷", "学", "礼", "吾从周"],
        "wilds_ford": ["学在四夷", "文献不足", "礼", "水", "上善若水", "知者不言", "野"],
        "go_court": ["博弈", "弈", "举棋不定", "君子无所争", "揖让", "游于艺", "不争", "上善若水", "处下", "礼"],
        "river_bank": ["送人以言", "骄气", "多欲", "良贾深藏若虚", "犹龙", "上善若水", "不争", "逝者如斯", "礼"],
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


# --------------------------------------------------------------------------- #
# Five-scene free dialogue (acts 1, 2, 5 + uniform quick dialogue in acts 3, 4)
# --------------------------------------------------------------------------- #

SCENE_DIALOGUE_FORBIDDEN = [
    "论语", "道德经", "史记", "礼记", "庄子", "荀子", "孔子家语", "曾子问", "汉书", "艺文志",
    "东汉", "汉朝", "大汉", "道教", "佛教", "儒家", "道家", "西汉", "战国", "秦朝", "秦始皇",
    "逝者如斯", "礼失而求诸野", "五千言", "函谷关",
    # later Go literature / modern terms (Spring-Autumn people only know “弈”)
    "围棋", "棋经", "棋谱", "十诀", "烂柯", "九品", "当湖", "施襄夏", "范西屏", "黄龙士", "吴清源", "本因坊",
]


def _sanitize_scene_reply(reply: str) -> tuple[str, list[str]]:
    bad = [t for t in SCENE_DIALOGUE_FORBIDDEN if t in reply]
    return reply, bad


def call_scene_dialogue(
    agent_id: str,
    *,
    act_id: str,
    act_name: str,
    place_name: str,
    place_id: str,
    present: list[str],
    ambient: str,
    recent: list[str],
    player_utterance: str = "",
    state_note: str = "",
    mode: str = "reply",
    conn: sqlite3.Connection,
    custom_model: str | None = None,
    allowed_actions: list[str] | None = None,
    walk_targets: list[dict[str, Any]] | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Real DeepSeek free-dialogue call for a five-scene agent (孔子 / 老聃).

    mode='reply' — reply in character to the player's typed utterance.
    mode='auto'  — one autonomous line/action from `allowed_actions`
                   (speak / bow / remain_silent / walk) + optional walk target id.
    In act 4 (对弈) the prompt additionally frames the conversation as Go philosophy
    grounded in each thinker's own ideas and the actual board state.
    The API key must be supplied by the player per request (`api_key`); the server's
    own `.env` / environment key is deliberately NOT used as a fallback for dialogue.
    Uses the same era-safe retrieval, cost math and JSONL log as the historical
    agent runner, but the server-side API key is never read or used.
    """
    status = provider_status()
    api_key = (api_key or "").strip()
    if not api_key:
        raise MissingAPIKeyError(
            "未输入玩家 DeepSeek API Key：请在“自由对话”页输入你自己的 DeepSeek API Key 后再发言或开启自动对话（不会使用服务器端 Key）。"
        )
    base_url = status["base_url"]
    model = (custom_model or status["model"]).strip()
    endpoint = f"{base_url}/chat/completions"

    skill_instructions = load_skill_prompt(agent_id)
    perception = {
        "turn": 0,
        "you": {"agent_id": agent_id, "current_place_id": place_id, "current_place_name": place_name},
        "surroundings": {
            "ambient_description": ambient,
            "people_here_with_you": present,
            "objects_visible_here": [{"name": act_name, "summary": state_note}],
        },
        "recent_audible_or_visible_events_here": recent,
    }
    memories = retrieve_relevant_memories(conn, perception, limit=4)

    walk_targets = walk_targets or []
    if mode == "reply":
        role_rules = (
            "现在是玩家（南宫敬叔）当面对你说话。请以你的历史人格、口吻与思想直接作答："
            "先承接对方的话，再给一句有分量的回应。只输出 JSON："
            '{"reply": "你的答话（不超过 80 字）", "mood": "平静|思量|柔和|严峻|怅然|欣然", '
            '"action": "speak|bow|remain_silent"}。若对方失礼或所问不合时宜，可选择 remain_silent，但仍给出简短 reply 说明。'
        )
    else:
        allowed = [a for a in (allowed_actions or ["speak", "bow", "remain_silent"]) if a in {"speak", "bow", "remain_silent", "walk"}]
        if not allowed:
            allowed = ["speak", "remain_silent"]
        if "walk" not in allowed:
            allowed = [a for a in allowed if a != "walk"]
        wtxt = "；".join(f"{t['id']}={t.get('hint', t['id'])}" for t in walk_targets) if walk_targets else ""
        action_desc = "speak=说一句；bow=作揖；remain_silent=沉默"
        if "walk" in allowed:
            action_desc += f"；walk=起身走到别处（务必在 walk_to 填一个地点编号：{wtxt}）"
        walk_field = ', "walk_to": "地点编号（仅 action=walk 时填）"' if "walk" in allowed else ""
        role_rules = (
            "此刻没有玩家提问，请你按自己的性情与当前场景自主行动一次，只从这些动作中选一个：" + "、".join(allowed) + "。"
            f"{action_desc}。若你正在对弈/观弈（已入席），则以交谈、作揖或默然为主，不可离席。"
            "只输出 JSON："
            '{"action": "' + "|".join(allowed) + '", "reply": "台词或心声（不超过 80 字）", '
            '"mood": "平静|思量|柔和|严峻|怅然|欣然", "thought": "一句行动理由"' + walk_field + "}。"
        )

    go_philosophy_rule = ""
    if act_id == "go":
        go_philosophy_rule = (
            "5. 【对弈论道】你此刻正与对方隔着一张十九道棋枰对弈（老聃执白、孔丘执黑；南宫敬叔在东席观弈）。"
            "这盘棋开局四枚座子（黑白各二），白先，共四十三手；棋局正由你们二人一子一子下出。"
            "无论玩家问你什么，或你自主发言，都要以对局者的身份扣住当前盘面（对弈进度、黑白子数、提子数、最近落点与最近评语）来谈“弈之道”，"
            "并且只从你本人的思想出发：\n"
            "   - 孔丘：以“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”"
            "“饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已”为底色——弈中有争，但争须有节、有礼、可游可习；重揖让、重反己、重学而不厌。\n"
            "   - 老聃：以“上善若水，水善利万物而不争”“夫唯不争，故无尤”“柔弱胜刚强”“知其雄，守其雌”“为道日损”"
            "“多言数穷，不如守中”为底色——弈中不必争先，处下、守柔、留余、不轻提子、不轻启争；重不言之教。\n"
            "   - 你们可以互相应答、引眼前盘面为喻、就“争/不争”彼此商量甚至温和驳难；但不要把对方写成后世道家/儒家教主，"
            "也不要谈后世棋经、棋品、九品、国手（称“弈”，不要说“围棋”）。\n"
        )

    system_prompt = (
        f"{skill_instructions}\n\n"
        "【五幕行旅 · 场景对话规则】\n"
        f"1. 你此刻身处「{act_name}」—「{place_name}」。只可谈论当前场景中你能看见、听见的人与物，不可假装知道别处的事。\n"
        "2. 对话可以超出史书记载自由延伸，但必须符合你的历史人格与著作思想："
        "孔丘——祖述周礼、克己复礼、忠恕、好学敏求、入太庙每事问、和而不同、讷言敏行、知其不可而为之；"
        "老聃——道法自然、上善若水、处下不争、见素抱朴、致虚守静、知者不言、慈俭不敢为天下先。\n"
        "3. 绝对禁止说出后世书名、后世人物/朝代名或秦汉以后才有的词（如《论语》《道德经》《史记》《礼记》《汉书》等）。"
        "也不要引用后世才凝练的“逝者如斯”“礼失而求诸野”。\n"
        "4. 用先秦人物的口吻说简短的话（80 字以内），不要写现代网络语、不要谈“模拟/游戏/玩家/AI/系统/证据等级”。\n"
        f"{go_philosophy_rule}\n"
        f"【输出格式】\n{role_rules}\n只输出一个合法 JSON 对象，不要 Markdown 代码块或解释。"
    )
    user_payload = {
        "historical_memories_recalled": memories,
        "act_name": act_name,
        "place": place_name,
        "present": present,
        "ambient": ambient,
        "recent_events": recent[-6:],
        "scene_state": state_note,
        "player_says": player_utterance if mode == "reply" else "",
    }
    if mode == "auto":
        user_payload["allowed_auto_actions"] = allowed
        if walk_targets:
            user_payload["walk_targets"] = [{"id": t["id"], "hint": t.get("hint", "")} for t in walk_targets]
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, separators=(",", ":"))},
    ]
    req_body = {
        "model": model,
        "messages": messages,
        "temperature": 0.6,
        "max_tokens": 240,
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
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

    reply = re.sub(r"\s+", " ", str(proposal.get("reply") or proposal.get("utterance") or "").strip())[:120]
    action = str(proposal.get("action") or "speak").strip().lower()
    valid_auto = set(allowed_actions or ["speak", "bow", "remain_silent"])
    if mode != "auto":
        if action not in {"speak", "bow", "remain_silent"}:
            action = "speak"
    elif action not in valid_auto:
        action = "speak"
    walk_to = str(proposal.get("walk_to") or proposal.get("target") or "").strip()
    valid_walk_ids = {t["id"] for t in walk_targets}
    if action == "walk" and walk_to not in valid_walk_ids:
        action = "speak"
        walk_to = ""
    if action != "walk":
        walk_to = ""
    mood = str(proposal.get("mood") or "平静").strip()[:8]
    thought = str(proposal.get("thought") or "").strip()[:120]
    reply, bad_terms = _sanitize_scene_reply(reply)
    if bad_terms:
        # Era-boundary guard: record the rejection honestly instead of letting later-book terms through.
        record_guard = {
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "turn": 0,
            "agent_id": agent_id,
            "provider": "deepseek",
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
            "scene": act_id,
            "mode": mode,
            "era_guard": {"rejected": True, "bad_terms": bad_terms},
        }
        append_call_log(record_guard)
        raise ValueError(
            f"时代越界拦截：模型答话含前 518 年不存在的后世词汇（{'、'.join(bad_terms)}），已退回，请换个问法或重试。"
        )

    record = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "turn": 0,
        "agent_id": agent_id,
        "provider": "deepseek",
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
        "scene": act_id,
        "mode": mode,
        "era_guard": {"rejected": False, "bad_terms": []},
    }
    append_call_log(record)
    return {
        "agent_id": agent_id,
        "reply": reply or "（默然良久）",
        "action": action,
        "walk_to": walk_to,
        "mood": mood,
        "thought": thought,
        "telemetry": {
            "agent_id": agent_id,
            "scene": act_id,
            "mode": mode,
            "provider": "deepseek",
            "model": record["model"],
            "latency_ms": latency_ms,
            "usage": record["usage"],
            "cost_usd": cost_usd,
            "retrieved_passages": record["retrieved_passages"],
        },
        "provider": provider_status(),
    }


def append_call_log(record: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with CALL_LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_call_logs(limit: int = 50) -> dict[str, Any]:
    if not CALL_LOG_PATH.is_file():
        return {"total_calls": 0, "total_tokens": 0, "total_cost_usd": 0.0, "log_file": "artifacts/logs/api_calls.jsonl", "recent_calls": []}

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
