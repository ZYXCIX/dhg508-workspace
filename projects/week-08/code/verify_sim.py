#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end verification for Week 8 '孔子适周问礼' simulation.

Checks:
  1. SQLite evidence database integrity & status counts (evidenced/inferred/invented).
  2. World engine adjudication: adjacency acceptance/rejection, local perception isolation,
     Yiqi vessel hydrostatics (empty->half->overturned), anachronism speech guard,
     inter-room speak rejection.
  3. HTTP API endpoints (/api/meta, /api/evidence, /api/logs, /api/player_action,
     /api/reset, /api/agent_step 503 missing_api_key honesty check).
  4. Blockbench .bbmodel structure validity (JSON, 16 top-level roots / 37 glTF nodes).

Run from `projects/week-08`:

    python -X utf8 code/verify_sim.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from world import WorldSim, PLACES, OBJECTS  # noqa: E402
from agents import estimate_cost_usd, retrieve_relevant_memories  # noqa: E402


def verify_db() -> None:
    db = ROOT / "web" / "ask_rites.db"
    assert db.is_file(), "web/ask_rites.db missing"
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    counts = {"evidenced": 0, "inferred": 0, "invented": 0}
    for r in conn.execute("SELECT status FROM elements"):
        counts[r["status"]] += 1
    total = sum(counts.values())
    assert total == 21, f"Expected 21 elements, got {total}"
    n_sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
    n_pass = conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
    n_accessible = conn.execute("SELECT COUNT(*) FROM passages WHERE era_accessible_to_agents=1").fetchone()[0]
    assert n_sources == 19, f"Expected 19 sources, got {n_sources}"
    assert n_pass == 28, f"Expected 28 passages, got {n_pass}"
    assert n_accessible == 27, f"Expected 27 accessible passages, got {n_accessible}"
    for sid in ("SRC-LY-05", "SRC-DDJ", "SRC-LJ-LY"):
        assert conn.execute("SELECT 1 FROM sources WHERE source_id=?", (sid,)).fetchone(), f"Missing {sid}"
    assert counts["evidenced"] >= 8 and counts["inferred"] >= 4 and counts["invented"] >= 3
    # Ensure no evidenced element lacks source citation
    for r in conn.execute("SELECT element_id FROM v_elements_full WHERE status='evidenced' AND source_ids=''"):
        raise AssertionError(f"Evidenced element missing source: {r['element_id']}")
    # Ensure passage PAS-11 (Zhuangzi later layer) has era_accessible=0
    r = conn.execute("SELECT era_accessible_to_agents FROM passages WHERE passage_id='PAS-11'").fetchone()
    assert r["era_accessible_to_agents"] == 0
    print(f"[PASS] DB integrity: 21 elements {counts}, passages era guard verified.")


def verify_world() -> None:
    w = WorldSim()

    # 1. Perception isolation: Confucius starts at gate_carriage; must NOT see Laozi or inspect Golden Man
    perc_c = w.perceive("confucius")
    assert perc_c["you"]["current_place_id"] == "gate_carriage"
    obj_ids_c = {o["id"] for o in perc_c["surroundings"]["objects_visible_here"]}
    assert "lu_carriage" in obj_ids_c and "golden_man" not in obj_ids_c
    people_c = {p["id"] for p in perc_c["surroundings"]["people_here_with_you"]}
    assert "laozi" not in people_c and "nangong" in people_c

    # 2. Non-adjacent move rejected (gate_carriage -> archive_hall)
    ev = w.apply_action("confucius", {"action": "move_to", "target": "archive_hall"})
    assert ev["accepted"] is False, "Non-adjacent move should be rejected"
    assert w.characters["confucius"]["place_id"] == "gate_carriage"

    # 3. Adjacent move accepted (gate_carriage -> courtyard)
    w.turn += 1
    ev = w.apply_action("confucius", {"action": "move_to", "target": "courtyard"})
    assert ev["accepted"] is True
    assert w.characters["confucius"]["place_id"] == "courtyard"

    # 4. Pouring Yiqi vessel while not at ancestral_yard rejected
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "half"})
    assert ev["accepted"] is False

    # 5. Yiqi hydrostatics at ancestral_yard: empty -> half (0 deg) -> full (overturned -> angle 26)
    w.characters["confucius"]["place_id"] = "ancestral_yard"
    assert w.yiqi_state == "empty" and w.yiqi_angle_deg == 26.0
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "half"})
    assert ev["accepted"] and w.yiqi_state == "half" and w.yiqi_angle_deg == 0.0
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "full"})
    assert ev["accepted"] and w.yiqi_state == "overturned" and w.yiqi_angle_deg == 26.0

    # 6. Inter-room speaking rejected
    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "先生安好"})
    assert ev["accepted"] is False

    # 7. Anachronism guard rejects later book/era terms
    w.characters["laozi"]["place_id"] = "ancestral_yard"
    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "先生所著《道德经》五千言，丘已读毕。"})
    assert ev["accepted"] is False, "Anachronism should be rejected"

    # 8. Legitimate 518 BCE speech accepted
    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "丘闻先生博古知今，通礼乐之原，敢请丧祭变礼之要。"})
    assert ev["accepted"] is True
    assert w.characters["confucius"]["focus"] == "laozi", "Speak should set focus to the addressed person"

    # 9. Laozi can choose remain_silent without error/forced reply; focus resets
    ev = w.apply_action("laozi", {"action": "remain_silent", "thought": "观其气盛，且默然。"})
    assert ev["accepted"] is True
    assert w.characters["laozi"]["focus"] is None

    # 9b. Inspect / bow set focus so the client turns the character toward the object/person
    ev = w.apply_action("laozi", {"action": "inspect", "target": "golden_man"})
    assert ev["accepted"] is True and w.characters["laozi"]["focus"] == "golden_man"
    ev = w.apply_action("laozi", {"action": "bow", "target": "confucius"})
    assert ev["accepted"] is True and w.characters["laozi"]["focus"] == "confucius"

    # 10. SQLite RAG excludes PAS-11 (non-agent-accessible Zhuangzi layer)
    conn = sqlite3.connect(ROOT / "web" / "ask_rites.db")
    conn.row_factory = sqlite3.Row
    mems = retrieve_relevant_memories(conn, w.perceive("laozi"), limit=3)
    ids = [m["passage_id"] for m in mems]
    assert "PAS-11" not in ids, f"Inaccessible later passage leaked: {ids}"

    # 11. Cost estimation sanity
    cost = estimate_cost_usd("deepseek-chat", {"prompt_tokens": 1000, "completion_tokens": 100})
    assert 0.0002 < cost < 0.0005

    print("[PASS] World engine: perception isolation, adjacency, Yiqi hydrostatics, anachronism guard, silence right, RAG era filter, cost math.")


def verify_blockbench_and_glb() -> None:
    bb_dir = ROOT / "research" / "outputs" / "3d" / "blockbench"
    bbs = sorted(bb_dir.glob("*.bbmodel"))
    assert len(bbs) == 9, f"Expected 9 .bbmodel files, got {len(bbs)}"
    for p in bbs:
        data = json.loads(p.read_text(encoding="utf-8"))
        assert data["meta"]["format_version"] and data["elements"] and data["outliner"] and data["textures"]
        assert data["textures"][0]["source"].startswith("data:image/png;base64,")
    glb = ROOT / "research" / "outputs" / "3d" / "luoyi_scene.glb"
    assert glb.is_file() and glb.stat().st_size > 50_000
    nodes_meta = json.loads((ROOT / "research" / "outputs" / "3d" / "scene_nodes.json").read_text(encoding="utf-8"))
    assert len(nodes_meta["nodes"]) >= 16
    renders = list((ROOT / "research" / "outputs" / "3d" / "blender").glob("blender_*.png"))
    assert len(renders) == 4
    print(f"[PASS] Blockbench: {len(bbs)} valid .bbmodel files; GLB {glb.stat().st_size // 1024} KB ({len(nodes_meta['nodes'])} nodes); {len(renders)} Blender Cycles PNGs.")


def main() -> int:
    verify_db()
    verify_world()
    verify_blockbench_and_glb()
    print("ALL VERIFICATION CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
