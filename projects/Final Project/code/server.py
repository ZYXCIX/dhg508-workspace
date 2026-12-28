#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP simulation server for '孔子适周问礼 · 五幕行旅' (five-act historical simulation).

Standard library only (`http.server` + `sqlite3`), serving:
  GET  /                        Five-act Three.js + Blockbench 3D web simulation
  GET  /app.js, /styles.css     Frontend modules
  GET  /vendor/<path>           Vendored Three.js ES modules (from Week 8)
  GET  /assets/3d/<file>        Blockbench-exported act GLBs + node maps
  GET  /assets/renders/<file>   Blender Cycles renders & Week 8 renders
  GET  /api/journey/state       Full five-act state (act, ledger, mechanics, world, dialogue)
  GET  /api/evidence            Evidence database (39 elements / 36 passages / 25 sources)
  GET  /api/meta                Core statement, DB counts, API provider status
  GET  /api/logs                Real API call ledger (prompts, usage, cost)
  POST /api/journey/action      Authoritative five-act mechanics (gate, wilds, archive, go, river)
  POST /api/journey/reset       Reset the whole journey
  POST /api/dialogue/say        Real DeepSeek free dialogue with an in-scene agent (all five acts;
                                requires the player's own key in the X-DeepSeek-Key header)
  POST /api/dialogue/auto       Real DeepSeek autonomous line/action for an in-scene agent
                                (player-supplied X-DeepSeek-Key only; no server .env fallback)
  POST /api/player_action       Week 8 world actions (inspect / bow / pour_water / speak / move_to)

Run from the project root (projects/Final Project):

    python -X utf8 code/server.py
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sqlite3
import sys
import threading
import traceback
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "code") not in sys.path:
    sys.path.insert(0, str(ROOT / "code"))

from agents import (  # noqa: E402
    MissingAPIKeyError,
    load_dotenv,
    provider_status,
    read_call_logs,
)
from journey import Journey  # noqa: E402

WEB_DIR = ROOT / "web"
DB_PATH = WEB_DIR / "five_scenes.db"
GLB_DIR = ROOT / "research" / "outputs" / "3d"
BLENDER_RENDERS_DIR = ROOT / "research" / "outputs" / "3d" / "blender"
RAW_IMG_DIR = ROOT / "sources" / "raw" / "images"

SIM_LOCK = threading.Lock()
JOURNEY = Journey()
JOURNEY.lock = SIM_LOCK
LAST_DIALOGUE_TELEMETRY: dict[str, Any] = {}

STATIC_FILES = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/app.js": ("app.js", "application/javascript"),
    "/styles.css": ("styles.css", "text/css"),
}


def connect_ro_db() -> sqlite3.Connection:
    if not DB_PATH.is_file():
        raise FileNotFoundError("Missing web/five_scenes.db — run `python -X utf8 code/build_db.py` first.")
    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def fetch_evidence_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM db_meta")}
    sources = [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY source_id")]
    passages = [
        {**dict(r), "keywords": json.loads(r["keywords_json"])}
        for r in conn.execute("SELECT * FROM passages ORDER BY passage_id")
    ]
    elements = [
        {
            **dict(r),
            "extra": json.loads(r["extra_json"]),
            "source_id_list": [s for s in r["source_ids"].split(", ") if s],
        }
        for r in conn.execute("SELECT * FROM v_elements_full ORDER BY category, element_id")
    ]
    return {"meta": meta, "sources": sources, "passages": passages, "elements": elements}


def llm_payload() -> dict[str, Any]:
    st = provider_status()
    summary = read_call_logs(limit=1)
    return {
        "llm": st,
        "logs_summary": {
            "total_calls": summary["total_calls"],
            "total_tokens": summary["total_tokens"],
            "total_cost_usd": summary["total_cost_usd"],
            "log_file": summary["log_file"],
        },
        "last_dialogue_telemetry": LAST_DIALOGUE_TELEMETRY,
    }


def state_payload() -> dict[str, Any]:
    return {"ok": True, "state": JOURNEY.snapshot(), **llm_payload()}


class SimHandler(BaseHTTPRequestHandler):
    server_version = "FiveScenesJourney/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(f"[http] {self.address_string()} - {fmt % args}\n")

    # ------------------------------------------------------------ responses
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
        if not path.is_file():
            self._send_json(404, {"error": "not_found", "path": path.name})
            return
        data = path.read_bytes()
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or "javascript" in ctype:
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        if length > 128 * 1024:
            raise ValueError("Request payload too large")
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def _safe_under(self, base: Path, rel: str) -> Path | None:
        candidate = (base / rel).resolve()
        try:
            candidate.relative_to(base.resolve())
        except ValueError:
            return None
        return candidate

    # ------------------------------------------------------------ GET
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path
        try:
            if route in STATIC_FILES:
                fname, ctype = STATIC_FILES[route]
                return self._send_file(WEB_DIR / fname, ctype)

            if route == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            if route.startswith("/vendor/"):
                rel = route[len("/vendor/"):]
                candidate = self._safe_under(WEB_DIR / "vendor", rel)
                if candidate is None:
                    return self._send_json(403, {"error": "forbidden"})
                ctype = "application/javascript" if candidate.suffix == ".js" else None
                return self._send_file(candidate, ctype)

            if route.startswith("/assets/3d/"):
                rel = route[len("/assets/3d/"):]
                candidate = self._safe_under(GLB_DIR, rel)
                if candidate is None:
                    return self._send_json(403, {"error": "forbidden"})
                ctype = "model/gltf-binary" if candidate.suffix == ".glb" else None
                return self._send_file(candidate, ctype)

            if route.startswith("/assets/renders/") or route.startswith("/assets/blender/"):
                fname = Path(route).name
                p = BLENDER_RENDERS_DIR / fname
                if not p.is_file():
                    p = ROOT / "research" / "outputs" / "3d" / fname
                return self._send_file(p)

            if route.startswith("/assets/raw_images/"):
                fname = Path(route).name
                return self._send_file(RAW_IMG_DIR / fname)

            if route == "/api/meta":
                with SIM_LOCK, closing(connect_ro_db()) as conn:
                    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM db_meta")}
                    snap = JOURNEY.snapshot()
                    return self._send_json(
                        200,
                        {
                            "meta": meta,
                            "world": snap["world"],
                            "ledger_summary": {
                                k: v for k, v in read_call_logs(limit=5).items() if k != "recent_calls"
                            },
                            **llm_payload(),
                        },
                    )

            if route == "/api/evidence":
                with closing(connect_ro_db()) as conn:
                    return self._send_json(200, fetch_evidence_payload(conn))

            if route == "/api/journey/state":
                with SIM_LOCK:
                    return self._send_json(200, state_payload())

            if route == "/api/logs":
                qs = parse_qs(parsed.query)
                limit = min(200, max(1, int((qs.get("limit") or ["40"])[0])))
                return self._send_json(200, read_call_logs(limit=limit))

            return self._send_json(404, {"error": "not_found", "route": route})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            return self._send_json(500, {"error": "server_error", "message": str(exc)})

    # ------------------------------------------------------------ POST
    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path
        try:
            body = self._read_json_body()

            if route == "/api/journey/state":
                with SIM_LOCK:
                    return self._send_json(200, state_payload())

            if route in {"/api/journey/action", "/api/journey/reset"}:
                with SIM_LOCK:
                    if route.endswith("/reset"):
                        body = {"type": "reset"}
                    if "action" in body and "type" not in body:
                        body = {**body, "type": body["action"]}
                    result = JOURNEY.action(body)
                    payload = {"result": result, "state": JOURNEY.snapshot(), **llm_payload()}
                return self._send_json(200, payload)

            if route in ("/api/dialogue/say", "/api/dialogue/auto"):
                player_key = (self.headers.get("X-DeepSeek-Key") or "").strip()
                if not player_key:
                    return self._send_json(
                        401,
                        {
                            "ok": False,
                            "error": "missing_player_api_key",
                            "message": "请先在“自由对话”页输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。",
                            "llm": provider_status(),
                        },
                    )
                agent_id = str(body.get("agent_id") or "confucius")
                model = body.get("model") or None
                with SIM_LOCK, closing(connect_ro_db()) as conn:
                    try:
                        if route == "/api/dialogue/say":
                            text = str(body.get("text") or "")
                            res = JOURNEY.say(agent_id, text, conn, mode="reply", custom_model=model, api_key=player_key)
                        else:
                            res = JOURNEY.say(agent_id, "", conn, mode="auto", custom_model=model, api_key=player_key)
                    except ValueError as exc:
                        return self._send_json(400, {"ok": False, "error": "bad_request", "message": str(exc)})
                    LAST_DIALOGUE_TELEMETRY[agent_id] = res.get("telemetry", {})
                    payload = {"result": res, "state": JOURNEY.snapshot(), **llm_payload()}
                return self._send_json(200, payload)

            if route == "/api/player_action":
                proposal = body.get("proposal") or body
                with SIM_LOCK:
                    JOURNEY.world.turn += 1
                    player_ev = JOURNEY.world.apply_action("nangong", proposal)
                    payload = {
                        "ok": True,
                        "player_event": player_ev,
                        "world": JOURNEY.world.snapshot(),
                        "state": JOURNEY.snapshot(),
                        **llm_payload(),
                    }
                return self._send_json(200, payload)

            return self._send_json(404, {"error": "not_found", "route": route})

        except MissingAPIKeyError as exc:
            return self._send_json(503, {"ok": False, "error": "missing_api_key", "message": str(exc), "llm": provider_status()})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            msg = str(exc)
            status = 502 if ("DeepSeek" in msg or "无法连接" in msg or "时代越界" in msg) else 500
            return self._send_json(status, {"ok": False, "error": "server_error", "message": msg})


def main() -> int:
    load_dotenv()
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("model/gltf-binary", ".glb")
    parser = argparse.ArgumentParser(description="Run the five-act Confucius Visits Zhou 3D simulation server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8010, help="Bind port (default 8010)")
    args = parser.parse_args()

    st = provider_status()
    srv = ThreadingHTTPServer((args.host, args.port), SimHandler)
    print(f"Serving '孔子适周问礼 · 五幕行旅' 3D simulation at http://{args.host}:{args.port}")
    print(f"Database: {DB_PATH.relative_to(ROOT)} | GLB dir: {GLB_DIR.relative_to(ROOT)}")
    print(f"DeepSeek model: {st['model']} @ {st['base_url']} (free dialogue requires the player's own key entered in the page; server-side .env API key is not used).")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
