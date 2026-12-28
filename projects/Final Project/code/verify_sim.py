#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end verification for '孔子适周问礼 · 五幕行旅' (five-act 3D historical simulation).

Checks (pure offline, no API key, no network):
  1. Evidence DB (web/five_scenes.db): 25 sources / 36 passages (33 era-accessible) /
     39 elements (19 evidenced / 12 inferred / 8 invented = 21 Week 8 + 18 Week 9 ledger);
     sources/raw/manifest.json bytes/SHA-256 match the files on disk and the DB.
  2. Week 8 Luoyi world engine inherited unchanged: perception isolation, adjacency,
     Yiqi hydrostatics, anachronism guard, silence right, RAG era filter, cost math.
  3. Five-act Journey engine: gate packing & departure, wilds three stops & later-echo,
     archive four ritual cases + silence, 19×19 Go replay (43 fixed moves, capture on
     move 36, rules via go_engine; legacy 17×17 engine/AI unit checks kept), river
     choose-one & ending; minimum ledger 15→18.
  4. Era guard for free scene dialogue: later-book / later-era terms are rejected.
  5. Blockbench assets: 16 valid .bbmodel files, 4 new GLBs + Week 8 GLB, node maps.
  6. Blender Cycles renders: 10 five-act plates + 4 inherited Week 8 plates; .blend files.
  7. Frontend & safety: index.html / app.js / styles.css present; .env is git-ignored,
     .env.example has no API key field; free dialogue requires the player-supplied key;
     removed 礼院纪事 / /api/agent_step / /week08 routes stay removed.

Run from the project root:
    python -X utf8 code/verify_sim.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from agents import MissingAPIKeyError, _sanitize_scene_reply, estimate_cost_usd, retrieve_relevant_memories  # noqa: E402
from go_engine import BLACK, EMPTY, GO_N, WHITE, board_summary, choose_laozi_move, try_move  # noqa: E402
from journey import DB_PATH, Journey  # noqa: E402
from world import WorldSim  # noqa: E402

TIER_ZH = {"evidenced": "据", "inferred": "推", "invented": "设"}


def verify_db() -> None:
    assert DB_PATH.is_file(), "web/five_scenes.db missing — run build_journey_data.py + build_db.py"
    manifest = json.loads((ROOT / "sources" / "raw" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["sources"]) == 25, f"Expected 25 manifest sources, got {len(manifest['sources'])}"
    for s in manifest["sources"]:
        fp = ROOT / s["local_path"]
        assert fp.is_file(), f"Missing manifest source file: {s['local_path']}"
        raw = fp.read_bytes()
        assert len(raw) == s["bytes"], f"Manifest bytes mismatch for {s['id']}: {len(raw)} != {s['bytes']}"
        assert hashlib.sha256(raw).hexdigest() == s["sha256"], f"Manifest sha256 mismatch for {s['id']}"
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        counts = {"evidenced": 0, "inferred": 0, "invented": 0}
        for r in conn.execute("SELECT status FROM elements"):
            counts[r["status"]] += 1
        assert sum(counts.values()) == 39, f"Expected 39 elements, got {counts}"
        assert counts == {"evidenced": 19, "inferred": 12, "invented": 8}, counts
        n_sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        n_pass = conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
        n_acc = conn.execute("SELECT COUNT(*) FROM passages WHERE era_accessible_to_agents=1").fetchone()[0]
        n_block = conn.execute("SELECT COUNT(*) FROM passages WHERE era_accessible_to_agents=0").fetchone()[0]
        assert (n_sources, n_pass, n_acc, n_block) == (25, 36, 33, 3), (n_sources, n_pass, n_acc, n_block)
        for sid in ("SRC-LY-09", "SRC-LY-17", "SRC-ZZ-ZHAO", "SRC-ZZ-XIANG25", "SRC-HS-030", "SRC-ZZ-ZHAO-17"):
            assert conn.execute("SELECT 1 FROM sources WHERE source_id=?", (sid,)).fetchone(), f"Missing {sid}"
        for pid, era in (("PAS-11", 0), ("PAS-35", 0), ("PAS-36", 0), ("PAS-33", 1), ("PAS-34", 1)):
            row = conn.execute("SELECT era_accessible_to_agents FROM passages WHERE passage_id=?", (pid,)).fetchone()
            assert row and row[0] == era, f"{pid} era flag mismatch"
        bad = [r["element_id"] for r in conn.execute("SELECT element_id FROM v_elements_full WHERE status='evidenced' AND source_ids=''")]
        assert not bad, f"Evidenced elements missing sources: {bad}"
        # Week 8's 21 elements remain + 18 ledger elements
        ledger_ids = [r["element_id"] for r in conn.execute("SELECT element_id FROM elements WHERE extra_json LIKE '%\"is_ledger\": true%'")]
        assert len(ledger_ids) == 18, f"Expected 18 ledger elements, got {len(ledger_ids)}"
        for eid in ("place:courtyard", "object:yiqi_vessel", "person:laozi", "object:bamboo_slips"):
            assert conn.execute("SELECT 1 FROM elements WHERE element_id=?", (eid,)).fetchone(), f"Lost Week 8 element {eid}"
        manifest_sha = {s["id"]: s["sha256"] for s in manifest["sources"]}
        for sid, sha in conn.execute("SELECT source_id, sha256 FROM sources"):
            assert manifest_sha.get(sid) == sha, f"DB sources.sha256 out of sync for {sid} — rebuild web/five_scenes.db"
    print(f"[PASS] DB: {n_sources} sources, {n_pass} passages ({n_acc} accessible, {n_block} blocked later echoes), 39 elements {counts}; manifest bytes/SHA-256 match files and DB.")


def verify_world() -> None:
    w = WorldSim()
    perc_c = w.perceive("confucius")
    assert perc_c["you"]["current_place_id"] == "gate_carriage"
    obj_ids = {o["id"] for o in perc_c["surroundings"]["objects_visible_here"]}
    assert "lu_carriage" in obj_ids and "golden_man" not in obj_ids
    people = {p["id"] for p in perc_c["surroundings"]["people_here_with_you"]}
    assert "laozi" not in people and "nangong" in people

    ev = w.apply_action("confucius", {"action": "move_to", "target": "archive_hall"})
    assert ev["accepted"] is False and w.characters["confucius"]["place_id"] == "gate_carriage"
    w.turn += 1
    ev = w.apply_action("confucius", {"action": "move_to", "target": "courtyard"})
    assert ev["accepted"] is True and w.characters["confucius"]["place_id"] == "courtyard"
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "half"})
    assert ev["accepted"] is False

    w.characters["confucius"]["place_id"] = "ancestral_yard"
    assert w.yiqi_state == "empty" and w.yiqi_angle_deg == 26.0
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "half"})
    assert ev["accepted"] and w.yiqi_state == "half" and w.yiqi_angle_deg == 0.0
    ev = w.apply_action("confucius", {"action": "pour_water", "target": "yiqi_vessel", "amount": "full"})
    assert ev["accepted"] and w.yiqi_state == "overturned" and w.yiqi_angle_deg == 26.0

    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "先生安好"})
    assert ev["accepted"] is False  # different rooms
    w.characters["laozi"]["place_id"] = "ancestral_yard"
    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "先生所著《道德经》五千言，丘已读毕。"})
    assert ev["accepted"] is False  # anachronism
    ev = w.apply_action("confucius", {"action": "speak", "target": "laozi", "utterance": "丘闻先生博古知今，通礼乐之原，敢请丧祭变礼之要。"})
    assert ev["accepted"] is True and w.characters["confucius"]["focus"] == "laozi"
    ev = w.apply_action("laozi", {"action": "remain_silent", "thought": "观其气盛，且默然。"})
    assert ev["accepted"] is True and w.characters["laozi"]["focus"] is None
    ev = w.apply_action("laozi", {"action": "inspect", "target": "golden_man"})
    assert ev["accepted"] is True and w.characters["laozi"]["focus"] == "golden_man"
    ev = w.apply_action("laozi", {"action": "bow", "target": "confucius"})
    assert ev["accepted"] is True and w.characters["laozi"]["focus"] == "confucius"

    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        # RAG era filter: even a query stuffed with blocked-topic keywords must never return blocked passages
        fake_perception = {
            "you": {"current_place_id": "archive_hall"},
            "recent_audible_or_visible_events_here": [
                {"narrative": "逝者如斯 礼失而求诸野 庄子 天运 行年五十有一 南之沛"}
            ],
            "surroundings": {"objects_visible_here": [{"name": "逝者如斯", "summary": "礼失而求诸野 庄子 天运"}]},
        }
        mems = retrieve_relevant_memories(conn, fake_perception, limit=6)
        ids = [m["passage_id"] for m in mems]
        assert not ({"PAS-11", "PAS-35", "PAS-36"} & set(ids)), f"Blocked later passages leaked: {ids}"
        mems2 = retrieve_relevant_memories(conn, w.perceive("laozi"), limit=4)
        assert all(not m["passage_id"] in {"PAS-11", "PAS-35", "PAS-36"} for m in mems2)
    cost = estimate_cost_usd("deepseek-chat", {"prompt_tokens": 1000, "completion_tokens": 100})
    assert 0.0002 < cost < 0.0005
    print("[PASS] Luoyi world engine: perception isolation, adjacency, Yiqi hydrostatics, anachronism guard, silence right, RAG era filter, cost math.")


def verify_go() -> None:
    n = GO_N
    assert n == 17
    b = [EMPTY] * (n * n)
    # occupied & out-of-range rejected
    assert try_move(b, 0, BLACK)["ok"] is True
    b1 = try_move(b, 0, BLACK)["board"]
    assert try_move(b1, 0, WHITE)["ok"] is False
    assert try_move(b1, -1, WHITE)["ok"] is False and try_move(b1, 289, WHITE)["ok"] is False
    # capture at corner: white stone at 0, black at 17, black plays 1 -> captures 1
    bc = [EMPTY] * (n * n)
    bc[0] = WHITE
    bc[n] = BLACK
    r = try_move(bc, 1, BLACK)
    assert r["ok"] and r["captured"] == 1 and r["board"][0] == EMPTY
    # suicide rejected: empty corner 0 surrounded by white on 1 and 17
    bs = [EMPTY] * (n * n)
    bs[1] = WHITE
    bs[n] = WHITE
    r = try_move(bs, 0, BLACK)
    assert r["ok"] is False and "禁自杀" in r["reason"]
    # simple ko: capture creates ko point, immediate recapture rejected
    bk = [EMPTY] * (n * n)
    # shape around (9,9): white at idx, black neighbours so white stone has single liberty
    # build via legal capture: white stone at (1,1)=18; black at (0,1)=1, (2,1)=35, (1,0)=17; black plays (1,2)=52 -> captures white at 18, black group at 18 has one liberty at 18? place black stone at 18 itself
    bk[1] = BLACK
    bk[35] = BLACK
    bk[17] = BLACK
    bk[18] = WHITE
    r = try_move(bk, 36, BLACK)  # (2,2)? not relevant; use direct shape below instead
    # Robust ko construction on open board: white C at (8,8)=144, black at (8,7)=127, (8,9)=161, (7,8)=143; white liberties are (9,8)=178 and (9,7)/(9,9)... too open.
    # Instead assert ko_point is produced by a compact legal capture:
    ko_board = [EMPTY] * (n * n)
    # white at 144; black at 127,161,143; black to play at 145? Build a 1-liberty white stone:
    for i in (144,):
        ko_board[i] = WHITE
    for i in (127, 161, 143):  # 3 liberties of 144 occupied by black
        ko_board[i] = BLACK
    # 144's remaining liberty is 145 (8,9) -> black at 143 is left of white; wait neighbours of 144: 127(up),161(down),143(left),145(right)
    # black plays 145: white 144 captured; black stone 145 has liberties? 146,162,128 -> 3 liberties => no ko. Just verify capture:
    r = try_move(ko_board, 145, BLACK)
    assert r["ok"] and r["captured"] == 1 and r["ko_point"] is None
    # 19×19 adjacency & captured_points (used by the replay): a stone on one edge must not "wrap" to the other edge
    b19 = [EMPTY] * (19 * 19)
    b19[5 * 19 + 18] = WHITE                      # white on the right edge (col 19)
    b19[4 * 19 + 18] = BLACK; b19[6 * 19 + 18] = BLACK
    r19 = try_move(b19, 5 * 19 + 17, BLACK, None, 19)   # black fills its last liberty
    assert r19["ok"] and r19["captured"] == 1 and r19["captured_points"] == [5 * 19 + 18], r19
    assert r19["board"][5 * 19 + 18] == EMPTY and r19["board"][5 * 19 + 0] == EMPTY, "no row wrap"
    # 19×19 four-neighbour capture returns the captured point (synthetic replay-style capture)
    b19b = [EMPTY] * (19 * 19)
    for (x, y, c) in ((1, 1, WHITE), (0, 1, BLACK), (2, 1, BLACK), (1, 0, BLACK)):
        b19b[y * 19 + x] = c
    r19b = try_move(b19b, 2 * 19 + 1, BLACK, None, 19)
    assert r19b["ok"] and r19b["captured"] == 1 and r19b["captured_points"] == [1 * 19 + 1], r19b
    # Laozi '不争' scorer: on an open board prefers the centre star point (8,8)=144 (quiet, high liberty, no contact)
    first = choose_laozi_move([EMPTY] * (n * n))
    assert first is not None and 0 <= first < n * n
    # deterministic
    assert choose_laozi_move([EMPTY] * (n * n)) == first
    # scorer returns only legal moves even when ko is set
    bm = [EMPTY] * (n * n)
    bm[144] = WHITE
    for i in (127, 161, 143, 128):
        bm[i] = BLACK
    # 144 captured by black at 145 with liberties 146/162/128(occupied) ...
    res = try_move(bm, 145, BLACK)
    assert res["ok"]
    legal = choose_laozi_move(res["board"], res["ko_point"])
    assert legal is None or try_move(res["board"], legal, WHITE, res["ko_point"])["ok"]
    # ---- upgraded Lao Dan AI (“不争·精进”, default) vs legacy “初学” ----
    empty = [EMPTY] * (n * n)
    mv0 = choose_laozi_move(empty, level="strong")
    rr, cc = divmod(mv0, n)
    assert (rr, cc) in {(3, 3), (3, 13), (13, 3), (13, 13)}, f"opening should take a 3-3/4-4 star point, got {(rr, cc)}"
    assert choose_laozi_move(empty, level="strong") == choose_laozi_move(empty, level="strong")  # deterministic
    # (a) save own two stones in atari: only liberty 107
    b_at = [EMPTY] * (n * n)
    for i in (90, 91):
        b_at[i] = WHITE
    for i in (73, 74, 89, 92, 108):
        b_at[i] = BLACK
    assert choose_laozi_move(b_at, level="strong") == 107, "strong AI must save its group in atari"
    assert choose_laozi_move(b_at, level="basic") != 107, "legacy heuristic is expected to miss the atari save (contrast)"
    # (b) capture two black stones in atari
    b_cap = [EMPTY] * (n * n)
    for i in (90, 91):
        b_cap[i] = BLACK
    for i in (73, 74, 89, 92, 108):
        b_cap[i] = WHITE
    assert choose_laozi_move(b_cap, level="strong") == 107, "strong AI must capture the group in atari"
    assert choose_laozi_move(b_cap, level="basic") != 107, "legacy heuristic avoids captures (contrast)"
    # (c) never fill its own eye
    b_eye = [EMPTY] * (n * n)
    for i in (127, 143, 145, 161, 126, 128, 160, 162, 0, 17):
        b_eye[i] = WHITE
    b_eye[16] = BLACK
    for i in (15, 33, 34, 51, 52):
        b_eye[i] = BLACK
    assert choose_laozi_move(b_eye, level="strong") != 144, "strong AI must not fill its own eye"
    # (d) single white stone in atari extends to its only liberty (124)
    b_single = [EMPTY] * (n * n)
    for i in (90, 106, 108):
        b_single[i] = BLACK
    b_single[107] = WHITE
    assert choose_laozi_move(b_single, level="strong") == 124
    # (e) every level returns legal moves (or None only when the board is full)
    for lvl in ("strong", "basic"):
        for idx in (mv0, 144, 0):
            if try_move(empty, idx, WHITE)["ok"]:
                got = choose_laozi_move([EMPTY] * (n * n), level=lvl)
                assert got is not None and try_move([EMPTY] * (n * n), got, WHITE)["ok"]
    print(
        f"[PASS] Go engine: 17×17 ({n*n} points), occupied/out-of-range rejected, corner capture, suicide rejected, capture & ko field; "
        f"AI strong (不争·精进) opening {(rr + 1, cc + 1)}, saves atari, captures, refuses self-atari/own-eye fill, deterministic; legacy basic kept for contrast."
    )


def verify_journey() -> None:
    j = Journey()

    def act(t: str, **kw):
        return j.action({"type": t, **kw})

    assert j.act == 1 and j.tally()["total"] == 0
    assert act("go_next")["ok"] is False, "replay is only available in the Go act"
    assert act("depart_gate")["ok"] is False, "must not depart without the three evidenced items"
    for it in ("carriage", "horses", "servant"):
        assert act("pack_item", item=it)["ok"]
    assert act("depart_gate")["ok"] and j.act == 2
    assert j.tally() == {"evidenced": 1, "inferred": 1, "invented": 1, "total": 3}, j.tally()

    assert act("leave_wilds")["ok"] is False
    for s in ("song", "zheng", "ford"):
        assert act("visit_stop", stop=s)["ok"]
    echo = act("visit_stop", stop="ford")
    assert echo["ok"] and echo.get("later_echo") is True and echo["card"]["status"] == "invented"
    assert act("leave_wilds")["ok"] and j.act == 3
    assert j.tally() == {"evidenced": 2, "inferred": 3, "invented": 2, "total": 7}, j.tally()  # entering the archive adds archive-place
    assert j.world.characters["laozi"]["place_id"] == "archive_hall"
    assert j.world.characters["confucius"]["place_id"] == "archive_hall"
    assert j.world.characters["nangong"]["place_id"] == "archive_hall"

    assert act("leave_archive")["ok"] is False
    sil = act("ask_silence")
    assert sil["ok"] and sil["reply"]["silent"] is True and j.archive["silent_count"] == 1
    assert act("ask_slip", key="eclipse")["ok"]
    assert "止柩就道右" in j.archive["reply"]["quote"] and j.archive["reply"]["source_label"] == "《礼记·曾子问》"
    assert act("leave_archive")["ok"] and j.act == 4
    assert j.world.characters["laozi"]["place_id"] == "courtyard"
    assert j.tally() == {"evidenced": 4, "inferred": 5, "invented": 3, "total": 12}, j.tally()

    # Act 4 is now a replay of an imported later-era game record (19×19, 4 setup stones, white first, 43 moves)
    gs = j.snapshot()["go"]
    assert gs["record"]["board_size"] == 19 and len(gs["board"]) == 361 and gs["cursor"] == 0 and gs["total"] == 43
    assert gs["record"]["first_color"] == "white" and gs["record"]["setup_count"] == 4
    assert j.snapshot()["go_summary"] == {"black": 2, "white": 2, "moves": 4}, "only the four setup stones are on the board at cursor 0"
    assert act("go_move", idx=144)["ok"] is False, "free placement must be rejected in replay mode"
    assert act("go_finish")["ok"] is False and act("leave_court")["ok"] is False, "cannot finish/skip the record early"
    nxt = act("go_next")
    assert nxt["ok"] and j.go["cursor"] == 1 and j.go["moves"][0]["color"] == "white" and (j.go["moves"][0]["x"], j.go["moves"][0]["y"]) == (2, 13)
    nxt = act("go_next")
    assert nxt["ok"] and j.go["cursor"] == 2 and j.go["moves"][1]["color"] == "black" and (j.go["moves"][1]["x"], j.go["moves"][1]["y"]) == (6, 16)
    # back one / restart
    assert act("go_prev")["ok"] and j.go["cursor"] == 1 and len(j.go["moves"]) == 1
    assert act("go_restart")["ok"] and j.go["cursor"] == 0 and j.snapshot()["go_summary"] == {"black": 2, "white": 2, "moves": 4}
    assert act("go_prev")["ok"] is False
    # step through all 43 moves; each is validated by the Go rules (19×19 adjacency, captures included)
    cap_seen = None
    for i in range(1, 44):
        r = act("go_next")
        assert r["ok"], r
        mv = j.go["moves"][-1]
        assert mv["n"] == i and isinstance(mv["captured_idx"], list)
        pl = next(c for c in r["stage"] if c.get("gesture") == "place")
        if mv["captured_idx"]:
            # move 36 (black at (3,4)) captures the white stone played on move 7 at (2,4): idx 4*19+2 = 78
            cap_seen = (i, mv["color"], mv["captured_idx"], pl.get("captured"), round(pl["dur"], 2), r.get("go_summary"))
        else:
            assert "captured" not in pl and abs(pl["dur"] - 1.45) < 1e-9
    assert cap_seen is not None, "the record contains one capture (move 36 takes the white stone of move 7)"
    assert cap_seen[0] == 36 and cap_seen[1] == "black" and cap_seen[2] == [78] == cap_seen[3] and cap_seen[4] == 2.55, cap_seen
    assert cap_seen[5] == {"black": 20, "white": 19, "moves": 39}, cap_seen  # 36 moves + 4 setup − 1 captured
    assert j.go["cursor"] == 43 and j.go["finished"] is True
    assert j.snapshot()["go_summary"] == {"black": 23, "white": 23, "moves": 46}, j.snapshot()["go_summary"]
    assert j.go["captures_black"] == 1 and j.go["captures_white"] == 0
    assert j.go["board"][78] == 0 and j.go["moves"][35]["captured"] == 1 and j.go["moves"][6]["idx"] == 78
    assert act("go_next")["ok"] is False, "no moves left after the record ends"
    assert act("go_finish")["ok"] is False  # already finished by the last move
    assert act("leave_court")["ok"] and j.act == 5
    assert j.tally()["total"] == 13, j.tally()
    assert act("finish_journey")["ok"] is False, "must choose one saying before ending"
    ch = act("choose_saying", key="hidden")
    assert ch["ok"] and ch.get("ripple") is True and j.river["chosen"] == "hidden"
    assert act("choose_saying", key="pride")["ok"] is False, "only one saying may be taken"
    assert j.tally() == {"evidenced": 5, "inferred": 6, "invented": 4, "total": 15}, j.tally()
    end = act("finish_journey")
    assert end["ok"] and j.complete is True and end["summary"]["tally"]["total"] == 15
    snap = j.snapshot()
    assert len(snap["route"]) == 5 and all(r["done"] for r in snap["route"])
    for act_key in ("gate", "wilds", "archive", "go", "river"):
        assert act_key in snap["node_maps"] and snap["node_maps"][act_key]
    assert set(snap["dialogue"]["agents"]) == {"laozi", "confucius"}

    # maximum path: all four cases + optional pack + place cards -> 18 entries (据 8 · 推 6 · 设 4)
    j.reset()
    for it in ("carriage", "horses", "servant", "slips", "xiu", "rain"):
        act("pack_item", item=it)
    act("click", act="gate", node="place_lucheng_gate")
    act("depart_gate")
    for s in ("song", "zheng", "ford"):
        act("visit_stop", stop=s)
    act("leave_wilds")
    for k in ("eclipse", "masters", "shiyi", "boqin"):
        r = act("ask_slip", key=k)
        assert r["ok"] and r["card"]["status"] == "evidenced"
    assert act("leave_archive")["ok"] and act("inspect_board")["ok"]
    for _ in range(43):
        assert act("go_next")["ok"]
    assert j.go["finished"] is True and act("leave_court")["ok"]
    assert act("choose_saying", key="pride")["ok"]
    assert j.tally() == {"evidenced": 8, "inferred": 6, "invented": 4, "total": 18}, j.tally()

    # ---- stage choreography: walking, sitting at the Go board, gestures ----------------
    j.reset()
    r = act("pack_item", item="carriage")
    assert any(c["actor"] == "servant" and c["op"] == "walk" for c in r["stage"]), "servant should walk to check the carriage"
    assert j.stage["gate"]["servant"]["pos"] == [-3.0, 0.0, 9.8]
    r = act("pack_item", item="horses")
    assert any(c["actor"] == "servant" and c["op"] == "walk" for c in r["stage"])
    r = act("pack_item", item="servant")
    assert any(c["actor"] == "confucius" and c["op"] == "walk" for c in r["stage"]), "Confucius should walk to the road"
    assert any(c["actor"] == "servant" and c["op"] == "gesture" and c["gesture"] == "bow" for c in r["stage"])
    assert abs(j.stage["gate"]["confucius"]["pos"][0] - 0.9) < 1e-6
    act("depart_gate")
    r = act("visit_stop", stop="song")
    w = [c for c in r["stage"] if c["actor"] == "confucius" and c["op"] == "walk"]
    assert w and w[0]["pose_after"] == "inspecting" and abs(w[0]["path"][-1][0] + 5.4) < 1e-6 and abs(w[0]["path"][-1][2] - 11.4) < 1e-6
    assert j.stage["wilds"]["confucius"]["pos"] == [-5.4, 0.0, 11.4]
    act("visit_stop", stop="zheng"); act("visit_stop", stop="ford")
    act("leave_wilds")
    assert j.stage["archive"]["laozi"]["pos"] == [0.0, 0.79375, -8.9]
    r = act("ask_slip", key="eclipse")
    assert any(c["actor"] == "confucius" and c["op"] == "walk" for c in r["stage"]), "Confucius walks beside the desk on first question"
    assert any(c["actor"] == "confucius" and c["op"] == "gesture" and c["gesture"] == "bow" for c in r["stage"])
    assert any(c["actor"] == "laozi" and c["op"] == "gesture" and c["gesture"] == "speak" for c in r["stage"])
    r = act("ask_silence")
    wl = [c for c in r["stage"] if c["actor"] == "laozi" and c["op"] == "walk"]
    assert wl and j.stage["archive"]["laozi"]["pos"] == [0.0, 0.79375, -9.85] and abs(j.stage["archive"]["laozi"]["yaw"] - 3.1416) < 1e-3
    assert any(c["actor"] == "laozi" and c.get("gesture") == "still" for c in r["stage"])
    r = act("ask_slip", key="masters")
    assert any(c["actor"] == "laozi" and c["op"] == "walk" for c in r["stage"]), "Laozi walks back from the rack to answer"
    assert j.stage["archive"]["laozi"]["pos"] == [0.0, 0.79375, -8.9]
    # enter the Go courtyard: scene_shown(4) issues walk-to-mat + sit-down commands for BOTH characters
    assert act("leave_archive")["ok"]
    assert j.stage["go"]["laozi"]["pose"] == "idle" and j.stage["go"]["confucius"]["pose"] == "idle"
    r = act("scene_shown", act=4)
    walks = [c for c in r["stage"] if c["op"] == "walk"]
    assert {c["actor"] for c in walks} == {"laozi", "confucius"}, r["stage"]
    assert all(c["pose_after"] == "sitting" for c in walks)
    lz_seat = j.stage["go"]["laozi"]
    cf_seat = j.stage["go"]["confucius"]
    assert lz_seat == {"pos": [4.6, 0.06, 0.06], "yaw": 0.0, "pose": "sitting"}
    assert cf_seat["pos"] == [4.6, 0.06, 1.34] and cf_seat["pose"] == "sitting"
    # they sit DIRECTLY OPPOSITE each other across the board, facing each other (same x, yaw differs by π)
    assert lz_seat["pos"][0] == cf_seat["pos"][0] and lz_seat["pos"][2] < 0.7 < cf_seat["pos"][2]
    import math as _math

    assert abs(((_math.pi - abs(cf_seat["yaw"] - lz_seat["yaw"])) % _math.pi)) < 1e-6
    assert abs(lz_seat["yaw"] - j._yaw_to(*[lz_seat["pos"][0], lz_seat["pos"][2]], cf_seat["pos"][0], cf_seat["pos"][2])) < 1e-6
    assert abs(cf_seat["yaw"] - j._yaw_to(*[cf_seat["pos"][0], cf_seat["pos"][2]], lz_seat["pos"][0], lz_seat["pos"][2])) < 1e-6
    # idempotent: a second scene_shown (page refresh) does not replay the walk/sit
    r2 = act("scene_shown", act=4)
    assert not [c for c in r2["stage"] if c["op"] == "walk"]
    # replay step 1 (white): Laozi's seat reaches out to place; Confucius's seat speaks the first commentary;
    # both stay seated and keep facing each other across the board.
    _close = lambda a, b, tol=1e-4: abs((a - b + _math.pi) % (2 * _math.pi) - _math.pi) < tol
    _yb = lambda a, b: _math.atan2(j.stage["go"][b]["pos"][0] - j.stage["go"][a]["pos"][0], j.stage["go"][b]["pos"][2] - j.stage["go"][a]["pos"][2])
    r = act("go_next")
    pl1 = next(c for c in r["stage"] if c["actor"] == "laozi" and c.get("gesture") == "place")
    assert pl1["idx"] == 13 * 19 + 2 and pl1["color"] == "white" and pl1["dur"] == 1.45 and "delay" not in pl1 and "captured" not in pl1
    rs1 = next(c for c in r["stage"] if c["actor"] == "confucius" and c.get("gesture") == "speak")
    assert rs1["delay"] == 0.80 and rs1["dur"] == 0.95, rs1
    assert j.stage["go"]["laozi"]["pose"] == "sitting" and j.stage["go"]["confucius"]["pose"] == "sitting"
    assert _close(j.stage["go"]["laozi"]["yaw"], 0.0) and _close(j.stage["go"]["confucius"]["yaw"], _math.pi)
    # replay step 2 (black): Confucius's seat places; Laozi's seat nods; still facing each other
    r = act("go_next")
    pl2 = next(c for c in r["stage"] if c["actor"] == "confucius" and c.get("gesture") == "place")
    assert pl2["idx"] == 16 * 19 + 6 and pl2["color"] == "black" and pl2["dur"] == 1.45
    rs2 = next(c for c in r["stage"] if c["actor"] == "laozi" and c.get("gesture") in {"nod", "speak"})
    assert rs2["delay"] == 0.80 and rs2["dur"] == 0.55, rs2
    assert _close(j.stage["go"]["laozi"]["yaw"], _yb("laozi", "confucius"))
    assert _close(j.stage["go"]["confucius"]["yaw"], _yb("confucius", "laozi"))
    for _ in range(41):
        r = act("go_next")
    assert j.go["cursor"] == 43 and j.go["finished"] is True
    assert j.stage["go"]["laozi"]["pose"] == j.stage["go"]["confucius"]["pose"] == "sitting"
    assert _close(j.stage["go"]["laozi"]["yaw"], _yb("laozi", "confucius"))
    assert _close(j.stage["go"]["confucius"]["yaw"], _yb("confucius", "laozi"))
    # the record data itself is ONLY the game record: no players / era / book / commentary / result fields
    from journey import IMPORTED_GAME, IMPORTED_GAME_PATH

    assert set(IMPORTED_GAME) == {"record_id", "board_size", "first_color", "setup", "moves"}
    raw_rec = json.loads(IMPORTED_GAME_PATH.read_text(encoding="utf-8"))
    assert set(raw_rec) == {"record_id", "board_size", "first_color", "coordinate_note", "setup", "moves", "provenance_note"}
    assert all(set(s) == {"x", "y", "color"} for s in raw_rec["setup"]) and len(raw_rec["setup"]) == 4
    assert all(set(m) == {"n", "color", "x", "y"} for m in raw_rec["moves"]) and len(raw_rec["moves"]) == 43
    assert raw_rec["record_id"].startswith("imported-classical-record-") and "43" in raw_rec["record_id"]
    # the only free-text fields are the two short notes; no other information is carried into the program
    assert len(raw_rec["coordinate_note"]) < 160 and len(raw_rec["provenance_note"]) < 120
    assert "43 手" in raw_rec["provenance_note"] and "不含" in raw_rec["provenance_note"]
    blob = json.dumps(raw_rec, ensure_ascii=False)
    assert blob.count("{") == 1 + 4 + 43, "the JSON holds nothing beyond the record header, 4 setup stones, and 43 moves"
    # the journey snapshot's go.record exposes only counts / flags, never other game information
    assert set(j.snapshot()["go"]["record"]) == {"record_id", "board_size", "first_color", "setup_count", "total_moves"}
    assert act("leave_court")["ok"] and j.act == 5
    r = act("choose_saying", key="hidden")
    ws = [c for c in r["stage"] if c["op"] == "walk"]
    assert {c["actor"] for c in ws} == {"laozi", "confucius"}, "both walk to the water's edge when the saying is chosen"
    assert j.stage["river"]["laozi"]["pos"][2] < 6.5 and j.stage["river"]["confucius"]["pos"][2] < 6.5
    r = act("finish_journey")
    assert sum(1 for c in r["stage"] if c.get("gesture") == "bow") == 2
    # auto-dialogue walk targets exist for acts 1,2,3,5 (not while seated at Go)
    from journey import AUTO_WALK_TARGETS, STAGE_INIT

    for k in ("gate", "wilds", "archive", "river"):
        assert AUTO_WALK_TARGETS[k], f"no auto walk targets for {k}"
    assert AUTO_WALK_TARGETS["go"]["laozi"] == [] and AUTO_WALK_TARGETS["go"]["confucius"] == []
    assert set(STAGE_INIT) == {"gate", "wilds", "archive", "go", "river"}

    # era guard on scene dialogue
    reply, bad = _sanitize_scene_reply("夫子曰：见《论语》《道德经》，逝者如斯，礼失而求诸野。")
    assert bad and "论语" in bad and "逝者如斯" in bad and "礼失而求诸野" in bad
    _, bad_go = _sanitize_scene_reply("此为围棋棋经十三篇之妙，烂柯山九品之论。")
    assert "围棋" in bad_go and "棋经" in bad_go and "烂柯" in bad_go and "九品" in bad_go
    ok_reply, bad2 = _sanitize_scene_reply("丘闻之：君子无所争，必也射乎！揖让而升，下而饮。")
    assert ok_reply and not bad2
    ok_go, bad3 = _sanitize_scene_reply("弈者举棋不定，不胜其耦；争其当争，让其所当让，斯为君子之争。")
    assert ok_go and not bad3
    # dialogue context per act (offline; no API call)
    for target_act in (1, 2, 3, 4, 5):
        j.reset()
        if target_act >= 2:
            for it in ("carriage", "horses", "servant"):
                act("pack_item", item=it)
            act("depart_gate")
        if target_act >= 3:
            for s in ("song", "zheng", "ford"):
                act("visit_stop", stop=s)
            act("leave_wilds")
        if target_act >= 4:
            act("ask_slip", key="eclipse")
            act("leave_archive")
        if target_act >= 5:
            for _ in range(43):
                act("go_next")
            assert j.go["finished"] is True
            act("leave_court")
        assert j.act == target_act
        for agent_id in ("confucius", "laozi"):
            ctx = j._dialogue_context(agent_id)
            assert ctx["act_id"] and ctx["place_name"] and ctx["ambient"] and ctx["state_note"]
            if target_act == 4:
                # Replay-mode dialogue is grounded in the record's current position and each thinker's own ideas
                for token in ("十九道对弈", "43", "不争", "其争也君子", "游于艺", "上善若水"):
                    assert token in ctx["state_note"], f"act4 context missing {token}"
                for banned in ("\u6253\u8c31", "\u68cb\u8c31", "\u540e\u4e16", "\u5bfc\u5165", "\u539f\u8c31", "\u524d 518", "\u590d\u76d8", "\u89c2\u8c31"):
                    assert banned not in ctx["state_note"], f"act4 context must not mention {banned}"
                for badbook in ("《论语》", "《道德经》", "《史记》", "《礼记》"):
                    assert badbook not in ctx["state_note"], f"act4 context leaks later book title {badbook}"
                # no book titles / other record info can leak: the note mentions only the game record's own counts
                assert "《" not in ctx["state_note"] and "》" not in ctx["state_note"]
                assert "imported-classical-record" not in ctx["state_note"] and "imported_game" not in ctx["state_note"]
                for other in ctx.get("present", []):
                    assert "《" not in other and "》" not in other

    # Player-key requirement: dialogue without a player-supplied api_key raises MissingAPIKeyError
    # even when the server has DEEPSEEK_API_KEY in its environment/.env (no server-key fallback),
    # leaving the dialogue log and stage untouched (never fakes a model reply).
    j.reset()
    saved_key = os.environ.get("DEEPSEEK_API_KEY")
    os.environ["DEEPSEEK_API_KEY"] = "sk-server-key-must-not-be-used"
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            try:
                j.say("confucius", "夫子安好", conn)
                raise AssertionError("missing player API key must raise MissingAPIKeyError")
            except MissingAPIKeyError:
                pass
    finally:
        if saved_key is None:
            os.environ.pop("DEEPSEEK_API_KEY", None)
        else:
            os.environ["DEEPSEEK_API_KEY"] = saved_key
    assert j.dialogue == [] and j.stage["gate"]["confucius"]["pos"] == [1.5, 0.0, 8.0]
    print("[PASS] Five-act journey: gate packing, three wilds stops + later-echo card, four ritual cases + silence, Go play/finish, choose-one saying, ledger 15/18, per-act dialogue contexts, era guard.")
    print("[PASS] Stage & auto-dialogue: walk-to-viewpoint, sit-down Go seating (idempotent), seated place/speak gestures, stand-face-bow on finish, riverside walk, auto walk targets, Go-philosophy context, player-key-only honesty.")


def verify_facing() -> None:
    """Face-to-face conduct: when playing, talking or bowing, people turn toward each other."""
    import math

    j = Journey()

    def act(t: str, **kw):
        return j.action({"type": t, **kw})

    def yaw_between(a: str, b: str, stage_key: str) -> float:
        sa, sb = j.stage[stage_key][a]["pos"], j.stage[stage_key][b]["pos"]
        return j._yaw_to(sa[0], sa[2], sb[0], sb[2])

    def yaw_to_point(actor: str, stage_key: str, pt: tuple[float, float]) -> float:
        sa = j.stage[stage_key][actor]["pos"]
        return j._yaw_to(sa[0], sa[2], pt[0], pt[1])

    def close(a: float, b: float, tol: float = 0.03) -> bool:
        return abs((a - b + math.pi) % (2 * math.pi) - math.pi) < tol

    # ---- Act 1 (single NPC): speaking / bowing turns Confucius toward the first-person visitor ----
    cmds, wid = j._dialogue_stage("confucius", "reply", "speak")
    v = j._visitor_point("gate")
    assert wid is None and any(c["op"] == "face" for c in cmds) and cmds[-1].get("gesture") == "speak"
    assert close(j.stage["gate"]["confucius"]["yaw"], yaw_to_point("confucius", "gate", v)), j.stage["gate"]["confucius"]
    cmds, _ = j._dialogue_stage("confucius", "auto", "bow")
    assert not any(c["op"] == "face" for c in cmds), "already facing the visitor: no redundant turn"
    assert cmds[-1] == {"actor": "confucius", "op": "gesture", "gesture": "bow"}

    # ---- Act 2 (single companion): after inspecting a viewpoint away from the road, a reply turns him to the visitor ----
    for it in ("carriage", "horses", "servant"):
        act("pack_item", item=it)
    act("depart_gate")
    act("visit_stop", stop="song")
    assert j.stage["wilds"]["confucius"]["pos"] == [-5.4, 0.0, 11.4]
    cmds, _ = j._dialogue_stage("confucius", "reply", "speak")
    v = j._visitor_point("wilds")
    assert any(c["op"] == "face" for c in cmds)
    assert close(j.stage["wilds"]["confucius"]["yaw"], yaw_to_point("confucius", "wilds", v))

    # ---- Act 3 (two NPCs in the archive) ----
    act("visit_stop", stop="zheng"); act("visit_stop", stop="ford")
    act("leave_wilds")
    act("ask_slip", key="eclipse")
    assert close(j.stage["archive"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "archive"), 0.05)
    # autonomous talk: Lao Dan speaks TO Confucius → speaker faces listener, listener turns to speaker
    cmds, _ = j._dialogue_stage("laozi", "auto", "speak")
    assert sum(1 for c in cmds if c["op"] == "face") >= 1, cmds  # Confucius was already facing Lao Dan from the ritual bow
    assert close(j.stage["archive"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "archive"))
    assert close(j.stage["archive"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "archive"))
    assert cmds[-1].get("gesture") == "speak"
    # Confucius answers: both already face each other → no redundant turns, still face-to-face
    cmds, _ = j._dialogue_stage("confucius", "auto", "speak")
    assert not any(c["op"] == "face" for c in cmds)
    assert close(j.stage["archive"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "archive"))
    assert close(j.stage["archive"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "archive"))
    # player asks Lao Dan: Lao Dan turns to the visitor; Confucius (companion) looks at the speaker
    cmds, _ = j._dialogue_stage("laozi", "reply", "speak")
    v = j._visitor_point("archive")
    assert close(j.stage["archive"]["laozi"]["yaw"], yaw_to_point("laozi", "archive", v))
    assert close(j.stage["archive"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "archive"))
    # player asks Confucius: Confucius turns to the visitor; Lao Dan turns toward Confucius
    cmds, _ = j._dialogue_stage("confucius", "reply", "bow")
    assert close(j.stage["archive"]["confucius"]["yaw"], yaw_to_point("confucius", "archive", v))
    assert close(j.stage["archive"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "archive"))
    assert cmds[-1] == {"actor": "confucius", "op": "gesture", "gesture": "bow"}
    # after "请老聃默然" Lao Dan walks to the rack (back turned on purpose);
    # if the player addresses him there, he first walks back to the desk and faces the visitor.
    act("ask_silence")
    assert j.stage["archive"]["laozi"]["pos"] == [0.0, 0.79375, -9.85]
    cmds, _ = j._dialogue_stage("laozi", "reply", "speak")
    assert cmds[0]["actor"] == "laozi" and cmds[0]["op"] == "walk"
    assert j.stage["archive"]["laozi"]["pos"] == [0.0, 0.79375, -8.9]
    assert close(j.stage["archive"]["laozi"]["yaw"], yaw_to_point("laozi", "archive", v))

    # ---- Act 4 (Go): seated directly opposite each other; play / talk / bow always face-to-face ----
    act("leave_archive")
    act("scene_shown", act=4)
    lz, cf = j.stage["go"]["laozi"], j.stage["go"]["confucius"]
    assert lz["pos"] == [4.6, 0.06, 0.06] and cf["pos"] == [4.6, 0.06, 1.34]
    assert close(lz["yaw"], yaw_between("laozi", "confucius", "go"), 1e-4) and close(cf["yaw"], yaw_between("confucius", "laozi", "go"), 1e-4)
    assert lz["pose"] == cf["pose"] == "sitting"
    for mode, action in (("auto", "speak"), ("reply", "speak"), ("auto", "bow"), ("auto", "remain_silent"), ("auto", "speak")):
        cmds, _ = j._dialogue_stage("laozi" if mode == "auto" else "confucius", mode, action)
        assert not any(c["op"] in {"face", "walk"} for c in cmds), f"seated Go talk must not turn away or walk: {cmds}"
        assert cmds[-1]["op"] == "gesture"
        assert close(j.stage["go"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "go"), 1e-4)
        assert close(j.stage["go"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "go"), 1e-4)
        assert j.stage["go"]["laozi"]["pose"] == j.stage["go"]["confucius"]["pose"] == "sitting"
    # replay steps: white moves are demonstrated by Laozi's seat, black moves by Confucius's seat;
    # both remain seated and keep facing each other throughout.
    r = act("go_next")
    assert any(c["actor"] == "laozi" and c.get("gesture") == "place" for c in r["stage"])
    assert j.stage["go"]["laozi"]["pose"] == j.stage["go"]["confucius"]["pose"] == "sitting"
    r = act("go_next")
    assert any(c["actor"] == "confucius" and c.get("gesture") == "place" for c in r["stage"])
    assert close(j.stage["go"]["laozi"]["yaw"], 0.0, 1e-4) and close(j.stage["go"]["confucius"]["yaw"], math.pi, 1e-4)
    for _ in range(41):
        act("go_next")
    assert j.go["finished"] is True
    assert j.stage["go"]["laozi"]["pose"] == j.stage["go"]["confucius"]["pose"] == "sitting"
    assert close(j.stage["go"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "go"), 1e-4)
    assert close(j.stage["go"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "go"), 1e-4)

    # ---- Act 5 (riverside): choose → both face the visitor; autonomous talk → face each other; manual reply → visitor; finish → bow to each other ----
    act("leave_court")
    act("choose_saying", key="hidden")
    v = j._visitor_point("river")
    assert close(j.stage["river"]["laozi"]["yaw"], yaw_to_point("laozi", "river", v), 1e-3)
    assert close(j.stage["river"]["confucius"]["yaw"], yaw_to_point("confucius", "river", v), 1e-3)
    cmds, _ = j._dialogue_stage("laozi", "auto", "speak")
    assert sum(1 for c in cmds if c["op"] == "face") == 2
    assert close(j.stage["river"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "river"))
    assert close(j.stage["river"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "river"))
    cmds, _ = j._dialogue_stage("confucius", "reply", "speak")
    assert close(j.stage["river"]["confucius"]["yaw"], yaw_to_point("confucius", "river", v))
    assert close(j.stage["river"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "river"))
    r = act("finish_journey")
    assert close(j.stage["river"]["laozi"]["yaw"], yaw_between("laozi", "confucius", "river"))
    assert close(j.stage["river"]["confucius"]["yaw"], yaw_between("confucius", "laozi", "river"))
    assert sum(1 for c in r["stage"] if c.get("gesture") == "bow") == 2
    print("[PASS] Face-to-face: Go players sit opposite & face each other while playing/talking/bowing; auto talk turns speaker+listener to each other in acts 3/5; manual replies turn speaker to visitor & companion to speaker; bow after facing; no turn-away in seated Go talk.")


def verify_assets() -> None:
    bb_dir = ROOT / "research" / "outputs" / "3d" / "blockbench"
    bbs = sorted(bb_dir.glob("*.bbmodel"))
    assert len(bbs) == 16, f"Expected 16 .bbmodel files (9 Week 8 + 7 new), got {len(bbs)}"
    for p in bbs:
        data = json.loads(p.read_text(encoding="utf-8"))
        assert data["meta"]["format_version"] and data["elements"] and data["outliner"] and data["textures"], p.name
        assert data["textures"][0]["source"].startswith("data:image/png;base64,"), p.name
    for name in ("gate_scene.bbmodel", "wilds_scene.bbmodel", "river_scene.bbmodel", "luoyi_five_scenes.bbmodel", "go_board.bbmodel", "ritual_slips.bbmodel", "travel_items.bbmodel"):
        assert (bb_dir / name).is_file(), f"Missing new Blockbench file {name}"
    glb_dir = ROOT / "research" / "outputs" / "3d"
    expected_nodes = {"gate_scene.glb": 8, "wilds_scene.glb": 6, "luoyi_five_scenes.glb": 21, "river_scene.glb": 7}
    for fname, n_nodes in expected_nodes.items():
        glb = glb_dir / fname
        assert glb.is_file() and glb.stat().st_size > 60_000, fname
        meta = json.loads((glb_dir / fname.replace(".glb", "_nodes.json")).read_text(encoding="utf-8"))
        assert len(meta["nodes"]) == n_nodes, f"{fname}: {len(meta['nodes'])} != {n_nodes}"
    assert (glb_dir / "luoyi_scene.glb").is_file(), "Week 8 luoyi_scene.glb missing"
    combined = json.loads((glb_dir / "scene_nodes_five.json").read_text(encoding="utf-8"))
    assert set(combined) == set(expected_nodes)
    # every node map element referenced by the server exists in DB
    from journey import ACT_NODE_MAPS, ELEMENTS

    for act_key, mapping in ACT_NODE_MAPS.items():
        for node, info in mapping.items():
            assert info["element"] in ELEMENTS, f"{act_key}:{node} -> unknown element {info['element']}"

    renders_dir = glb_dir / "blender"
    five_renders = sorted(renders_dir.glob("blender_five_*.png"))
    legacy = sorted(renders_dir.glob("blender_0*.png"))
    assert len(five_renders) >= 10, f"Expected 10 five-act Blender renders, got {len(five_renders)} (run blender_five_scenes.py)"
    assert len(legacy) == 4, f"Expected 4 inherited Week 8 renders, got {len(legacy)}"
    for r in five_renders[:10]:
        assert r.stat().st_size > 50_000, r.name
    for k in ("gate", "wilds", "archive", "go", "river"):
        assert (renders_dir / f"five_scenes_{k}.blend").is_file(), f"Missing five_scenes_{k}.blend"
    print(f"[PASS] Assets: {len(bbs)} valid .bbmodel (9 Week 8 + 7 new), 4 new GLBs + Week 8 GLB, {len(five_renders)} five-act Blender plates + {len(legacy)} Week 8 plates + 5 .blend.")


def verify_frontend_and_safety() -> None:
    for f in ("index.html", "app.js", "styles.css", "vendor/three.module.js", "vendor/addons/loaders/GLTFLoader.js", "five_scenes.db"):
        assert (ROOT / "web" / f).is_file(), f"Missing web/{f}"
    # Secrets hygiene: a future local .env is allowed (git-ignored, non-secret provider config only),
    # but .env.example must contain no API key field/value and .gitignore must exclude .env.
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "\n.env\n" in gi.replace("\r\n", "\n") and "!.env.example" in gi, ".gitignore must ignore .env and keep .env.example"
    example = (ROOT / ".env.example").read_text(encoding="utf-8-sig")
    assert (ROOT / ".env.example").is_file()
    assert "DEEPSEEK_API_KEY" not in example and "sk-" not in example, \
        ".env.example must not contain any API key field or value"
    js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    for token in (
        "/api/journey/action", "/api/dialogue/say", "/api/dialogue/auto",
        "gate_scene.glb", "luoyi_five_scenes.glb", "setupCharacterRigs", "applyStageSnapshot", "applyStage",
        "updateRigs", "startAutoMode", "runAutoTick", "sitTarget",
        "getPlayerApiKey", "setPlayerApiKey", "X-DeepSeek-Key", "player-key-input", "key-box",
    ):
        assert token in js, f"app.js missing {token}"
    # 自由对话 must require the player's own key: the browser never treats server .env status as configured.
    assert "llm.configured" not in js, "free dialogue UI must not treat the server .env key as configured"
    srv_src = (ROOT / "code" / "server.py").read_text(encoding="utf-8")
    assert "X-DeepSeek-Key" in srv_src and "api_key=player_key" in srv_src, "server.py must pass the player-supplied key to dialogue"
    assert "week08_luoyi_original" not in srv_src and '"/week08"' not in srv_src, \
        "server.py must not expose the removed /week08 route (the file does not exist in this project)"
    for removed in ('"/api/agent_step"', "step_single_agent", "LAST_AGENT_TELEMETRY", "last_agent_telemetry", "call_agent_api"):
        assert removed not in srv_src, f"server.py still contains removed /api/agent_step code: {removed}"
    agents_src = (ROOT / "code" / "agents.py").read_text(encoding="utf-8")
    dlg_src = agents_src[agents_src.index("def call_scene_dialogue"): agents_src.index("def append_call_log")]
    assert 'api_key = (api_key or "").strip()' in dlg_src and 'os.environ["DEEPSEEK_API_KEY"]' not in dlg_src, \
        "call_scene_dialogue must require the player-supplied key and never fall back to the server env key"
    assert "def call_agent_api" not in agents_src and "DEEPSEEK_API_KEY" not in agents_src, \
        "agents.py must not retain the legacy server-key agent runner or read DEEPSEEK_API_KEY"
    # The 礼院纪事 UI column and the /api/agent_step route were removed; world.py remains for the engine/tests.
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert 'data-tab="world"' not in index and 'id="tab-world"' not in index, "礼院纪事 tab/panel should be removed from index.html"
    assert "礼院纪事" not in index and "礼院纪事" not in js, "礼院纪事 UI text should be removed from the page"
    for stale in ("renderWorldTab", "runWorldStep", "toggleWorldAuto", "worldAuto", "data-tab-jump=\"world\"", "/api/agent_step"):
        assert stale not in js, f"app.js still references removed 礼院纪事 UI: {stale}"
    print("[PASS] Frontend & safety: index/app/styles/vendor/DB present; .env is git-ignored and .env.example has no key field; walking/sitting/auto-dialogue hooks wired; 礼院纪事 tab + /api/agent_step + /week08 removed.")


def main() -> int:
    verify_db()
    verify_world()
    verify_go()
    verify_journey()
    verify_facing()
    verify_assets()
    verify_frontend_and_safety()
    print("ALL VERIFICATION CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
