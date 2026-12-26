#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP simulation server for Week 8: '孔子适周问礼' (Confucius Visits Zhou to Ask About Rites).

Standard-library only (`http.server` + `sqlite3`), serving:
  GET  /                       Three.js + Blockbench 3D interactive web simulation
  GET  /vendor/<path>          Vendored Three.js ES modules
  GET  /assets/luoyi_scene.glb Blockbench-exported 3D Eastern Zhou compound GLB
  GET  /assets/renders/<file>  Blender Cycles preview renders & raw reference images
  GET  /api/meta               Core statement, DB counts, API provider status, world snapshot
  GET  /api/evidence           All 21 simulation elements (evidenced/inferred/invented) + sources
  GET  /api/logs               Full prompt/input/output/cost ledger from artifacts/logs/api_calls.jsonl
  POST /api/player_action      Execute player (Nangong Jingshu) action in the world engine
  POST /api/agent_step         Run autonomous agent turn(s) (Confucius and/or Lao Dan) via DeepSeek Chat Completions
  POST /api/reset              Reset world state to Turn 0

Run from `projects/week-08`:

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
    append_call_log,
    call_agent_api,
    load_dotenv,
    provider_status,
    read_call_logs,
)
from world import WorldSim  # noqa: E402

WEB_DIR = ROOT / "web"
DB_PATH = WEB_DIR / "ask_rites.db"
GLB_PATH = ROOT / "research" / "outputs" / "3d" / "luoyi_scene.glb"
BLENDER_RENDERS_DIR = ROOT / "research" / "outputs" / "3d" / "blender"
RAW_IMG_DIR = ROOT / "sources" / "raw" / "images"

SIM_LOCK = threading.Lock()
WORLD = WorldSim()
LAST_AGENT_TELEMETRY: dict[str, Any] = {}


def connect_ro_db() -> sqlite3.Connection:
    if not DB_PATH.is_file():
        raise FileNotFoundError(
            "Missing web/ask_rites.db — run `python -X utf8 code/build_db.py` first."
        )
    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def fetch_evidence_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM db_meta")}
    sources = [
        dict(r)
        for r in conn.execute("SELECT * FROM sources ORDER BY source_id")
    ]
    passages = [
        {
            **dict(r),
            "keywords": json.loads(r["keywords_json"]),
        }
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
    return {
        "meta": meta,
        "sources": sources,
        "passages": passages,
        "elements": elements,
    }


def step_single_agent(
    agent_id: str,
    conn: sqlite3.Connection,
    custom_model: str | None = None,
) -> dict[str, Any]:
    perception = WORLD.perceive(agent_id)
    call_rec = call_agent_api(
        agent_id=agent_id,
        perception=perception,
        conn=conn,
        custom_model=custom_model,
    )
    world_event = WORLD.apply_action(agent_id, call_rec["parsed_proposal"])
    call_rec["world_outcome"] = {
        "accepted": world_event["accepted"],
        "action_executed": world_event["action"],
        "narrative": world_event["narrative"],
    }
    append_call_log(call_rec)
    LAST_AGENT_TELEMETRY[agent_id] = {
        "turn": call_rec["turn"],
        "agent_id": agent_id,
        "provider": call_rec["provider"],
        "model": call_rec["model"],
        "latency_ms": call_rec["latency_ms"],
        "usage": call_rec["usage"],
        "cost_usd": call_rec["cost_usd"],
        "retrieved_passages": call_rec["retrieved_passages"],
        "perception_sent": perception,
        "parsed_proposal": call_rec["parsed_proposal"],
        "world_outcome": call_rec["world_outcome"],
    }
    return LAST_AGENT_TELEMETRY[agent_id]


class SimHandler(BaseHTTPRequestHandler):
    server_version = "LuoyiAskRitesSim/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(f"[http] {self.address_string()} - {fmt % args}\n")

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
            self._send_json(404, {"error": "not_found", "path": str(path.name)})
            return
        data = path.read_bytes()
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/javascript":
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
        if length > 64 * 1024:
            raise ValueError("Request payload too large")
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path

        try:
            if route in {"/", "/index.html"}:
                return self._send_file(WEB_DIR / "index.html", "text/html")

            if route == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            if route.startswith("/vendor/"):
                rel = route[len("/vendor/") :]
                candidate = (WEB_DIR / "vendor" / rel).resolve()
                if not str(candidate).startswith(str((WEB_DIR / "vendor").resolve())):
                    return self._send_json(403, {"error": "forbidden"})
                ctype = "application/javascript" if candidate.suffix == ".js" else None
                return self._send_file(candidate, ctype)

            if route == "/assets/luoyi_scene.glb":
                return self._send_file(GLB_PATH, "model/gltf-binary")

            if route.startswith("/assets/blender/"):
                fname = Path(route).name
                return self._send_file(BLENDER_RENDERS_DIR / fname)

            if route.startswith("/assets/raw_images/"):
                fname = Path(route).name
                return self._send_file(RAW_IMG_DIR / fname)

            if route == "/api/meta":
                with SIM_LOCK, closing(connect_ro_db()) as conn:
                    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM db_meta")}
                    return self._send_json(
                        200,
                        {
                            "meta": meta,
                            "llm": provider_status(),
                            "world": WORLD.snapshot(),
                            "last_telemetry": LAST_AGENT_TELEMETRY,
                            "ledger_summary": {
                                k: v
                                for k, v in read_call_logs(limit=5).items()
                                if k != "recent_calls"
                            },
                        },
                    )

            if route == "/api/evidence":
                with closing(connect_ro_db()) as conn:
                    return self._send_json(200, fetch_evidence_payload(conn))

            if route == "/api/logs":
                qs = parse_qs(parsed.query)
                limit = min(200, max(1, int((qs.get("limit") or ["40"])[0])))
                return self._send_json(200, read_call_logs(limit=limit))

            return self._send_json(404, {"error": "not_found", "route": route})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            return self._send_json(500, {"error": "server_error", "message": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path

        try:
            body = self._read_json_body()

            if route == "/api/reset":
                with SIM_LOCK:
                    LAST_AGENT_TELEMETRY.clear()
                    snap = WORLD.reset()
                return self._send_json(200, {"ok": True, "world": snap})

            if route == "/api/player_action":
                proposal = body.get("proposal") or body
                auto_agents = bool(body.get("auto_agents", False))
                custom_model = body.get("model") or None

                with SIM_LOCK:
                    WORLD.turn += 1
                    player_ev = WORLD.apply_action("nangong", proposal)
                    agent_runs: list[dict[str, Any]] = []
                    agent_error: str | None = None

                    if auto_agents:
                        try:
                            with closing(connect_ro_db()) as conn:
                                for aid in ("confucius", "laozi"):
                                    agent_runs.append(
                                        step_single_agent(
                                            aid,
                                            conn,
                                            custom_model=custom_model,
                                        )
                                    )
                        except MissingAPIKeyError as exc:
                            agent_error = str(exc)
                        except Exception as exc:  # noqa: BLE001
                            agent_error = f"Agent API 调用异常：{exc}"

                    return self._send_json(
                        200,
                        {
                            "ok": True,
                            "player_event": player_ev,
                            "agent_runs": agent_runs,
                            "agent_error": agent_error,
                            "world": WORLD.snapshot(),
                            "last_telemetry": LAST_AGENT_TELEMETRY,
                            "ledger": read_call_logs(limit=15),
                        },
                    )

            if route == "/api/agent_step":
                which = body.get("agents") or ["confucius", "laozi"]
                if isinstance(which, str):
                    which = [which]
                custom_model = body.get("model") or None

                with SIM_LOCK, closing(connect_ro_db()) as conn:
                    WORLD.turn += 1
                    runs = []
                    for aid in which:
                        if aid not in {"confucius", "laozi"}:
                            continue
                        runs.append(
                            step_single_agent(
                                aid,
                                conn,
                                custom_model=custom_model,
                            )
                        )
                    return self._send_json(
                        200,
                        {
                            "ok": True,
                            "agent_runs": runs,
                            "world": WORLD.snapshot(),
                            "last_telemetry": LAST_AGENT_TELEMETRY,
                            "ledger": read_call_logs(limit=20),
                        },
                    )

            return self._send_json(404, {"error": "not_found", "route": route})

        except MissingAPIKeyError as exc:
            return self._send_json(
                503,
                {
                    "error": "missing_api_key",
                    "message": str(exc),
                    "llm": provider_status(),
                },
            )
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            return self._send_json(500, {"error": "server_error", "message": str(exc)})


def main() -> int:
    load_dotenv()
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("model/gltf-binary", ".glb")

    parser = argparse.ArgumentParser(description="Run the Week 8 Confucius Visits Zhou 3D simulation server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8008, help="Bind port (default 8008)")
    args = parser.parse_args()

    st = provider_status()
    srv = ThreadingHTTPServer((args.host, args.port), SimHandler)
    print(f"Serving '孔子适周问礼' 3D Simulation at http://{args.host}:{args.port}")
    print(f"Database: {DB_PATH.relative_to(ROOT)} | 3D Scene: {GLB_PATH.relative_to(ROOT)}")
    print(f"DeepSeek API configured: {st['configured']} (model: {st['model']})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
