#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Five-act journey state machine for '孔子适周问礼 · 五幕行旅'

Acts (from Week 9's plan, now playable in 3D):
  1 gate    鲁城门 · 装车与辞行
  2 wilds   宋郑之野 · 观风与问道
  3 archive 周守藏室 · 以简问礼
  4 go      庭院弈棋 · 对弈（老聃执白、孔丘执黑：19 路、四座子、白先、43 手）
  5 river   洛邑河边 · 临水赠言

The Luoyi compound rules (perception, adjacency, Yiqi, anachronism guard, agent memory)
are inherited unchanged from Week 8's `world.WorldSim`; this module wraps it with the
five-act state, the shared travel ledger (据/推/设) and the new mechanics.
"""

from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path
from typing import Any

from go_engine import (
    BLACK,
    EMPTY,
    WHITE,
    board_summary,
    try_move,
)
from world import OBJECTS, PLACES, WorldSim

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "sources" / "processed" / "journey_data.json"
DB_PATH = ROOT / "web" / "five_scenes.db"
IMPORTED_GAME_PATH = ROOT / "sources" / "processed" / "imported_game.json"


def _load_imported_game() -> dict[str, Any]:
    """Only the game record itself is imported (board size, first colour, setup stones, moves).
    No players, era, book title, commentary, result or any other original metadata is read."""
    raw = json.loads(IMPORTED_GAME_PATH.read_text(encoding="utf-8"))
    n = int(raw["board_size"])
    first_color = raw.get("first_color", "white")
    setup = [{"x": int(s["x"]), "y": int(s["y"]), "color": s["color"]} for s in raw.get("setup", [])]
    moves: list[dict[str, Any]] = []
    for i, mv in enumerate(raw.get("moves", []), start=1):
        color = mv.get("color") or (first_color if i % 2 == 1 else ("black" if first_color == "white" else "white"))
        moves.append({"n": i, "color": color, "x": int(mv["x"]), "y": int(mv["y"])})
    return {"record_id": raw.get("record_id", "imported-record"), "board_size": n, "first_color": first_color, "setup": setup, "moves": moves}


IMPORTED_GAME: dict[str, Any] = _load_imported_game()

TIER_ZH = {"evidenced": "据", "inferred": "推", "invented": "设"}

ACT_IDS = {1: "gate", 2: "wilds", 3: "archive", 4: "go", 5: "river"}

# Gate act: item key -> (label, tier, required, evidence element, 3D node, note)
GATE_ITEMS: dict[str, dict[str, Any]] = {
    "carriage": {"name": "一乘车", "required": True, "node": "obj_lu_carriage", "element": "gate-carriage", "sub": "鲁君所赐 · 独辀双轮"},
    "horses": {"name": "两马", "required": True, "node": "obj_lu_carriage", "element": "gate-carriage", "sub": "驾独辀车 · 二褐马"},
    "servant": {"name": "一竖子", "required": True, "node": "char_servant", "element": "gate-carriage", "sub": "侍御守车 · 随行"},
    "slips": {"name": "礼简", "required": False, "node": "obj_pack_slips", "element": "gate-kit", "sub": "路上温习 · 推"},
    "xiu": {"name": "束脩", "required": False, "node": "obj_pack_xiu", "element": "gate-kit", "sub": "贽礼 · 设"},
    "rain": {"name": "蓑衣", "required": False, "node": "obj_pack_rain", "element": "gate-kit", "sub": "野行备雨 · 设"},
}

WILDS_STOPS: dict[str, dict[str, Any]] = {
    "song": {
        "element": "wilds-song",
        "node": "place_wilds_song",
        "name": "宋之野 · 社树",
        "tier": "inferred",
        "quote": "夏禮，吾能言之，杞不足徵也；殷禮，吾能言之，宋不足徵也。文獻不足故也。",
        "gloss": "孔子说：殷礼我能讲，但宋国已拿不出足够证据来核对——不是没有记忆，是文献不足。",
        "source_label": "《论语·八佾》3.9",
        "note": "把“社树下的追忆”复原成可停靠的一站，是根据文本所作的推论。",
    },
    "zheng": {
        "element": "wilds-zheng",
        "node": "place_wilds_zheng",
        "name": "郑之野 · 乡校",
        "tier": "inferred",
        "quote": "天子失官，學在四夷，猶信。",
        "gloss": "前525年，孔子向郯子学古官名后说：天子那里失了职官之学，学问散在四方——原来是真的。",
        "source_label": "《左传·昭公十七年》",
        "note": "“乡校里还留着旧仪”是推论；郑地乡校场景本身无直接记载。",
    },
    "ford": {
        "element": "wilds-ford",
        "node": "place_wilds_ford",
        "name": "野渡 · 残简",
        "tier": "invented",
        "quote": "仲尼有言：「禮失而求諸野。」",
        "gloss": "东汉班固在《汉书·艺文志》里引的这句话，是对“野中有礼”的后世总结。",
        "source_label": "《汉书·艺文志》（东汉，约公元1世纪）",
        "note": "若把它写成前518年的现场口号就是时代错置；这里只作为“后世回响”卡，不进入角色之口。",
        "later_echo": True,
    },
}

SLIP_KEYS = ["eclipse", "masters", "shiyi", "boqin"]

GO_QUOTES = {
    "confucius": [
        {"t": "君子無所爭，必也射乎！揖讓而升，下而飲，其爭也君子。", "s": "《论语·八佾》3.7"},
        {"t": "不有博弈者乎？為之，猶賢乎已。", "s": "《论语·阳货》17.22"},
        {"t": "志於道，據於德，依於仁，游於藝。", "s": "《论语·述而》7.6"},
    ],
    "laozi": [
        {"t": "上善若水。水善利萬物而不爭。", "s": "《道德经》第8章（思想底色）"},
        {"t": "夫唯不爭，故無尤。", "s": "《道德经》第8章（思想底色）"},
        {"t": "柔弱勝剛強。", "s": "《道德经》第78章（思想底色）"},
    ],
}

SAYING_KEYS = ["pride", "hidden", "words"]

# Node names exported by Blockbench -> (evidence element id, label, hint)
ACT_NODE_MAPS: dict[str, dict[str, dict[str, str]]] = {
    "gate": {
        "place_lucheng_gate": {"element": "gate-place", "label": "鲁城门与驻车场", "hint": "推 · 点击查证"},
        "obj_lu_carriage": {"element": "gate-carriage", "label": "鲁君所赐一乘车两马", "hint": "据 · 点击查证"},
        "obj_pack_slips": {"element": "gate-kit", "label": "行囊 · 礼简", "hint": "设 · 点击查看"},
        "obj_pack_xiu": {"element": "gate-kit", "label": "行囊 · 束脩", "hint": "设 · 点击查看"},
        "obj_pack_rain": {"element": "gate-kit", "label": "行囊 · 蓑衣", "hint": "设 · 点击查看"},
        "char_confucius": {"element": "person:confucius", "label": "孔丘（夫子）", "hint": "据 · 点击查证"},
        "char_servant": {"element": "person:servant", "label": "御车竖子", "hint": "据 · 点击查证"},
    },
    "wilds": {
        "place_wilds_song": {"element": "wilds-song", "label": "宋之野 · 社树", "hint": "推 · 点击记下见闻"},
        "place_wilds_zheng": {"element": "wilds-zheng", "label": "郑之野 · 乡校", "hint": "推 · 点击记下见闻"},
        "place_wilds_ford": {"element": "wilds-ford", "label": "野渡 · 残简", "hint": "设 · 点击记下见闻"},
        "obj_wilds_ford_slips": {"element": "wilds-ford", "label": "野渡残简", "hint": "设 · 点击记下见闻"},
        "char_confucius": {"element": "person:confucius", "label": "孔丘（同行）", "hint": "据 · 点击查证"},
    },
    "luoyi": {
        "place_courtyard": {"element": "place:courtyard", "label": "成周礼院中庭", "hint": "设 · 点击查证"},
        "obj_courtyard_pine": {"element": "object:courtyard_pine", "label": "中庭古柏与石础", "hint": "设 · 点击查证"},
        "place_gate_carriage": {"element": "place:gate_carriage", "label": "院门车马处", "hint": "推 · 点击查证"},
        "obj_lu_carriage": {"element": "object:lu_carriage", "label": "鲁君所赐一乘车两马", "hint": "据 · 点击查证"},
        "place_archive_hall": {"element": "archive-place", "label": "周守藏室", "hint": "据 · 点击查证"},
        "obj_bamboo_slips": {"element": "archive-shelf", "label": "守藏室竹简木架", "hint": "推 · 点击查证"},
        "obj_writing_desk": {"element": "archive-shelf", "label": "守藏室漆几案", "hint": "推 · 点击查证"},
        "obj_slip_eclipse": {"element": "archive-eclipse", "label": "日食止柩", "hint": "据 · 点击请问老聃"},
        "obj_slip_masters": {"element": "archive-masters", "label": "迁主必跸", "hint": "据 · 点击请问老聃"},
        "obj_slip_shiyi": {"element": "archive-shiyi", "label": "史佚用棺", "hint": "据 · 点击请问老聃"},
        "obj_slip_boqin": {"element": "archive-boqin", "label": "伯禽金革", "hint": "据 · 点击请问老聃"},
        "place_ancestral_yard": {"element": "place:ancestral_yard", "label": "太祖后稷庙右阶", "hint": "据 · 点击查证"},
        "obj_golden_man": {"element": "object:golden_man", "label": "三缄其口金人", "hint": "据 · 点击查证"},
        "obj_yiqi_vessel": {"element": "object:yiqi_vessel", "label": "宥坐欹器", "hint": "推 · 可注水"},
        "place_mingtang_wall": {"element": "place:mingtang_wall", "label": "明堂四门墉画廊", "hint": "据 · 点击查证"},
        "obj_mingtang_murals": {"element": "object:mingtang_murals", "label": "明堂四门墉画", "hint": "据 · 点击查证"},
        "char_confucius": {"element": "person:confucius", "label": "孔丘", "hint": "据 · 点击查证"},
        "char_laozi": {"element": "person:laozi", "label": "老聃（守藏室之史）", "hint": "据 · 点击查证"},
        "char_servant": {"element": "person:servant", "label": "御车竖子", "hint": "据 · 点击查证"},
        "obj_go_board": {"element": "go-style", "label": "十九道棋枰（对弈）", "hint": "推/设 · 点击观弈"},
    },
    "river": {
        "place_river_bank": {"element": "river-bank", "label": "洛邑河边", "hint": "推 · 点击查证"},
        "obj_river_sayings": {"element": "river-words", "label": "临别赠言（三简）", "hint": "据/设 · 点击选一句带走"},
        "char_confucius": {"element": "person:confucius", "label": "孔丘", "hint": "据 · 点击查证"},
        "char_laozi": {"element": "person:laozi", "label": "老聃", "hint": "据 · 点击查证"},
        "char_servant": {"element": "person:servant", "label": "御车竖子", "hint": "据 · 点击查证"},
    },
}

# Which agent ids may be freely talked to in each act
ACT_AGENTS: dict[int, list[str]] = {
    1: ["confucius"],
    2: ["confucius"],
    3: ["laozi", "confucius"],
    4: ["laozi", "confucius"],
    5: ["laozi", "confucius"],
}

AGENT_NAMES = {"confucius": "孔丘", "laozi": "老聃", "servant": "竖子"}
ACT_NAMES = {1: "鲁城门", 2: "宋郑之野", 3: "周守藏室", 4: "庭院弈棋", 5: "洛邑河边"}

# --------------------------------------------------------------------------- #
# 3D stage state & choreography (walking, sitting at the Go board, gestures)
# Coordinates are metres in the act's GLB space: pos = [x, base_y, z]; model front = +Z.
# --------------------------------------------------------------------------- #
STAGE_INIT: dict[str, dict[str, dict[str, Any]]] = {
    "gate": {
        "confucius": {"pos": [1.5, 0.0, 8.0], "yaw": 0.14, "pose": "idle"},
        "servant": {"pos": [-1.5, 0.0, 11.0], "yaw": -0.66, "pose": "idle"},
    },
    "wilds": {
        "confucius": {"pos": [2.6, 0.0, 11.6], "yaw": 0.21, "pose": "idle"},
    },
    "archive": {
        "laozi": {"pos": [0.0, 0.79375, -8.9], "yaw": 0.0, "pose": "idle"},
        "confucius": {"pos": [1.55, 0.79375, -8.35], "yaw": -1.91, "pose": "idle"},
    },
    "go": {
        # They walk in, take the two opposite mats and sit down FACE TO FACE across the board (on scene_shown(4)):
        # Lao Dan on the north mat faces south; Kong Qiu on the south mat faces north.
        "laozi": {"pos": [3.05, 0.0, 0.06], "yaw": 1.5708, "pose": "idle"},
        "confucius": {"pos": [6.2, 0.0, 2.75], "yaw": -2.2, "pose": "idle"},
    },
    "river": {
        "laozi": {"pos": [-1.5, 0.0, 7.5], "yaw": -0.05, "pose": "idle"},
        "confucius": {"pos": [1.7, 0.0, 7.7], "yaw": 0.07, "pose": "idle"},
        "servant": {"pos": [4.0, 0.0, 10.6], "yaw": -0.31, "pose": "idle"},
    },
}

GO_SEATS: dict[str, dict[str, Any]] = {
    # Directly opposite each other across the low 19×19 floor board (same x, opposite z, yaw differs by π),
    # so they face each other while placing stones, talking or bowing. The board is a real-proportion low
    # table (grid 0.432 m, cell 0.024 m, top 0.35 m) and each seat is 0.64 m from its centre (z = 0.06 / 1.34);
    # with the 0.74 rig scale, seated bodies match the board and every point stays within 2-bone IK reach, so the
    # hand itself lowers the stone onto the crossing point; captures are picked up by hand too.
    "laozi": {"pos": [4.6, 0.06, 0.06], "yaw": 0.0},              # north mat, faces south (toward Confucius)
    "confucius": {"pos": [4.6, 0.06, 1.34], "yaw": 3.14159265},   # south mat, faces north (toward Laozi)
}

# Hand-placement choreography (act 4), in seconds:
#   rest → reach & hover above the target → lower to the intersection → release (≈0.68 s) → lift → rest = 1.45 s.
# Each captured stone adds one pick-up-and-deposit cycle (+1.10 s): move over the captured stone → lower →
# grab → carry to the capturer's stone pile on the plinth corner → release → lift.
# The other sitter reacts (nod / speak) as the stone leaves the hand (delay 0.80 s).
PLACE_GESTURE_DUR = 1.45
CAPTURE_EXTRA_DUR = 1.10
REACT_GESTURE_DELAY = 0.80
REACT_SPEAK_DUR = 0.95
REACT_NOD_DUR = 0.55

# First-person visitor anchor per act: an NPC addressing the player turns toward this point.
VISITOR_ANCHORS: dict[str, tuple[float, float]] = {
    "gate": (0.4, 17.0),
    "wilds": (0.0, 16.5),
    "archive": (0.35, -4.0),
    "go": (8.05, 0.7),
    "river": (0.0, 12.0),
}

# Safe places an agent may walk to during autonomous "auto" dialogue (never across the Go board).
AUTO_WALK_TARGETS: dict[str, dict[str, list[dict[str, Any]]]] = {
    "gate": {
        "confucius": [
            {"id": "gate_center", "x": 0.9, "z": 10.6, "yaw": 0.15, "hint": "路中候车处（面向门外）"},
            {"id": "gate_by_carriage", "x": -1.3, "z": 9.0, "yaw": -1.15, "hint": "车马旁（细看车舆）"},
            {"id": "gate_step", "x": 2.4, "z": 7.0, "yaw": -0.3, "hint": "城门阶前（望城楼）"},
        ],
    },
    "wilds": {
        "confucius": [
            {"id": "wilds_road_south", "x": 0.9, "z": 13.4, "yaw": 0.1, "hint": "路口南端（等候同行）"},
            {"id": "wilds_road_mid", "x": 0.8, "z": 7.6, "yaw": 0.3, "hint": "三岔路口（望乡校与社树）"},
            {"id": "wilds_road_north", "x": 0.6, "z": 2.4, "yaw": 0.0, "hint": "北去洛邑的土路"},
            {"id": "wilds_song_view", "x": -5.4, "z": 11.4, "yaw": -2.2, "hint": "社树前（望坛树）"},
            {"id": "wilds_zheng_view", "x": 5.3, "z": 4.9, "yaw": 2.47, "hint": "乡校阶前"},
            {"id": "wilds_ford_view", "x": 0.6, "z": -7.2, "yaw": 3.1416, "hint": "野渡桥头"},
        ],
    },
    "archive": {
        "laozi": [
            {"id": "archive_desk", "x": 0.0, "z": -8.9, "yaw": 0.0, "hint": "漆案后主位（面向来客）"},
            {"id": "archive_rack", "x": 0.0, "z": -9.85, "yaw": 3.1416, "hint": "竹简木架前（背身理简）"},
            {"id": "archive_east", "x": 1.6, "z": -8.9, "yaw": -1.1, "hint": "堂东侧（与孔丘论礼）"},
        ],
        "confucius": [
            {"id": "archive_beside_desk", "x": 1.9, "z": -8.2, "yaw": -1.92, "hint": "案侧侍立（面向老聃）"},
            {"id": "archive_center", "x": 0.2, "z": -6.9, "yaw": 0.0, "hint": "堂中（面对漆案）"},
            {"id": "archive_east", "x": 2.3, "z": -7.0, "yaw": -1.4, "hint": "堂东侧（近门）"},
        ],
    },
    "go": {"laozi": [], "confucius": []},  # while playing they stay seated at the board
    "river": {
        "laozi": [
            {"id": "river_water", "x": -0.8, "z": 5.9, "yaw": 3.1416, "hint": "水边（望洛水）"},
            {"id": "river_willow", "x": -2.6, "z": 7.4, "yaw": 0.5, "hint": "柳下"},
            {"id": "river_table", "x": -1.0, "z": 6.6, "yaw": 0.1, "hint": "赠言石案旁"},
        ],
        "confucius": [
            {"id": "river_water", "x": 1.0, "z": 5.9, "yaw": 3.1416, "hint": "水边（观水）"},
            {"id": "river_table", "x": 0.9, "z": 6.9, "yaw": 0.0, "hint": "赠言石案旁"},
            {"id": "river_east", "x": 2.8, "z": 7.8, "yaw": -0.35, "hint": "东侧岸边"},
        ],
    },
}

ACT_PLACE_INFO: dict[str, dict[str, str]] = {
    "lucheng_gate": {"name": "鲁城门外驻车场", "ambient": "鲁国城门外，夯土城墙与重檐门楼，晨光里停着鲁君所赐一乘车、两马，御车竖子执辔候着。"},
    "wilds_song": {"name": "宋之野 · 社树", "ambient": "宋国旧野，大社树下有石坛与残碑，风过草野。"},
    "wilds_zheng": {"name": "郑之野 · 乡校", "ambient": "郑国乡野，夯土台基上的白墙小堂与阶前旧简，乡人弦诵之声隐约。"},
    "wilds_ford": {"name": "野渡 · 残简", "ambient": "溪畔野渡，木桥横水，泥中半埋着几枚残简。"},
    "river_bank": {"name": "洛邑河边", "ambient": "洛水之滨，暮色四合，芦苇垂柳，渡船泊岸，对岸是洛邑城墙剪影。"},
}


def _load_elements() -> dict[str, dict[str, Any]]:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return {e["element_id"]: e for e in data["elements"]}


ELEMENTS: dict[str, dict[str, Any]] = _load_elements()


def _fresh_go() -> dict[str, Any]:
    n = IMPORTED_GAME["board_size"]
    board = [EMPTY] * (n * n)
    for s in IMPORTED_GAME["setup"]:
        board[s["y"] * n + s["x"]] = BLACK if s["color"] == "black" else WHITE
    return {
        "record": {
            "record_id": IMPORTED_GAME["record_id"],
            "board_size": n,
            "first_color": IMPORTED_GAME["first_color"],
            "total_moves": len(IMPORTED_GAME["moves"]),
            "setup_count": len(IMPORTED_GAME["setup"]),
        },
        "board": board,
        "cursor": 0,          # number of record moves already replayed (0..total)
        "total": len(IMPORTED_GAME["moves"]),
        "moves": [],          # applied record moves so far
        "last_move": None,
        "captures_black": 0,
        "captures_white": 0,
        "commentary": [],
        "finished": False,
        "inspected": False,
    }


class Journey:
    def __init__(self) -> None:
        self.lock = None  # set by server
        self.world = WorldSim()
        self.dialogue: list[dict[str, Any]] = []
        self.reset()

    # ------------------------------------------------------------------ state
    def reset(self) -> dict[str, Any]:
        self.world.reset()
        self.act = 1
        self.max_act = 1
        self.complete = False
        self.ledger: list[dict[str, Any]] = []
        self.gate = {"inspected": [], "packed": [], "departed": False}
        self.wilds = {"visited": [], "current": None, "last_echo": None}
        self.archive = {"entered": False, "asked": [], "reply": None, "silent_count": 0}
        self.go = _fresh_go()
        self.river = {"inspected": False, "chosen": None, "chosen_data": None, "ended": False}
        self.dialogue = []
        self.stage: dict[str, dict[str, dict[str, Any]]] = copy.deepcopy(STAGE_INIT)
        return self.snapshot()

    def _ledger_add(self, eid: str) -> bool:
        if any(x["id"] == eid for x in self.ledger):
            return False
        el = ELEMENTS.get(eid)
        if not el:
            return False
        self.ledger.append(
            {
                "id": eid,
                "tier": el["status"],
                "tier_zh": TIER_ZH[el["status"]],
                "label": el.get("ledger_label") or el["name"],
                "name": el["name"],
                "source": el.get("week09_source_note") or el.get("basis_quote", ""),
                "act": el.get("act", "luoyi"),
                "act_n": el.get("act_n", ""),
            }
        )
        return True

    def tally(self) -> dict[str, int]:
        t = {"evidenced": 0, "inferred": 0, "invented": 0, "total": len(self.ledger)}
        for x in self.ledger:
            t[x["tier"]] += 1
        return t

    def _card(self, eid: str) -> dict[str, Any] | None:
        el = ELEMENTS.get(eid)
        if not el:
            return None
        in_ledger = any(x["id"] == eid for x in self.ledger)
        card = {
            "element_id": eid,
            "name": el["name"],
            "english_name": el.get("english_name", ""),
            "status": el["status"],
            "tier_zh": TIER_ZH[el["status"]],
            "category": el["category"],
            "reasoning": el.get("reasoning", ""),
            "basis_quote": el.get("basis_quote", ""),
            "detail": el.get("detail", ""),
            "source_ids": el.get("source_ids", []),
            "is_ledger": bool(el.get("is_ledger")),
            "in_ledger": in_ledger,
            "act": el.get("act"),
            "act_name": el.get("act_name", ""),
            "week09_source_note": el.get("week09_source_note", ""),
            "in_world_db": not bool(el.get("is_ledger")),
        }
        for k in ("quote", "gloss", "source_label", "sayings", "you_long_quote", "you_long_source"):
            if k in el:
                card[k] = el[k]
        # which act(s) the card belongs to (for the "归属" line)
        if not card["act"]:
            card["act"] = "luoyi"
            card["act_name"] = "洛邑礼院（Week 8 原要素）"
        return card

    def _node_maps_for_state(self) -> dict[str, dict[str, dict[str, str]]]:
        return {
            "gate": ACT_NODE_MAPS["gate"],
            "wilds": ACT_NODE_MAPS["wilds"],
            "archive": ACT_NODE_MAPS["luoyi"],
            "go": ACT_NODE_MAPS["luoyi"],
            "river": ACT_NODE_MAPS["river"],
        }

    def snapshot(self) -> dict[str, Any]:
        route = []
        for i in range(1, 6):
            aid = ACT_IDS[i]
            el = next((e for e in ELEMENTS.values() if e.get("act") == aid), None)
            route.append(
                {
                    "n": f"{i:02d}",
                    "id": aid,
                    "name": el.get("act_name", aid) if el else aid,
                    "done": i < self.act or self.complete,
                    "current": i == self.act and not self.complete,
                    "unlocked": i <= self.max_act,
                }
            )
        ws = self.world.snapshot()
        go_state = dict(self.go)
        return {
            "act": self.act,
            "act_id": ACT_IDS[self.act],
            "max_act": self.max_act,
            "complete": self.complete,
            "route": route,
            "ledger": list(self.ledger),
            "tally": self.tally(),
            "gate": dict(self.gate),
            "wilds": dict(self.wilds),
            "archive": dict(self.archive),
            "go": go_state,
            "go_summary": board_summary(self.go["board"]),
            "river": dict(self.river),
            "world": ws,
            "stage": copy.deepcopy(self.stage),
            "dialogue": {
                "messages": self.dialogue[-40:],
                "agents": ACT_AGENTS[self.act],
                "agent_names": AGENT_NAMES,
            },
            "node_maps": self._node_maps_for_state(),
            "game_constants": {
                "gate_items": GATE_ITEMS,
                "wilds_stops": WILDS_STOPS,
                "slip_keys": SLIP_KEYS,
                "saying_keys": SAYING_KEYS,
                "go_n": IMPORTED_GAME["board_size"],
            },
        }

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _ev(ok: bool, message: str, card: dict[str, Any] | None = None, **extra: Any) -> dict[str, Any]:
        out = {"ok": ok, "message": message, "card": card}
        out.update(extra)
        return out

    @staticmethod
    def _episode_text(text: str) -> str:
        return text

    # ------------------------------------------------------------------ stage helpers
    def _stage_actor(self, stage_key: str, actor: str) -> dict[str, Any]:
        return self.stage[stage_key][actor]

    def _stage_walk(
        self,
        stage_key: str,
        actor: str,
        to_xz: tuple[float, float],
        yaw: float,
        pose_after: str = "idle",
        speed: float = 1.7,
        to_y: float | None = None,
    ) -> dict[str, Any]:
        """Move an actor along a straight grounded segment; return a frontend animation command."""
        st = self._stage_actor(stage_key, actor)
        cur = st["pos"]
        tx, tz = float(to_xz[0]), float(to_xz[1])
        ty = float(cur[1] if to_y is None else to_y)
        st["pos"] = [tx, ty, tz]
        st["yaw"] = float(yaw)
        st["pose"] = "sitting" if pose_after == "sitting" else "idle"
        return {
            "actor": actor,
            "op": "walk",
            "path": [[cur[0], cur[1], cur[2]], [tx, ty, tz]],
            "yaw": float(yaw),
            "pose_after": pose_after,
            "speed": speed,
        }

    def _stage_face(self, stage_key: str, actor: str, yaw: float) -> dict[str, Any]:
        st = self._stage_actor(stage_key, actor)
        st["yaw"] = float(yaw)
        return {"actor": actor, "op": "face", "yaw": float(yaw)}

    @staticmethod
    def _stage_gesture(actor: str, gesture: str, **extra: Any) -> dict[str, Any]:
        cmd: dict[str, Any] = {"actor": actor, "op": "gesture", "gesture": gesture}
        cmd.update({k: v for k, v in extra.items() if v is not None})
        return cmd

    def _stage_stand_up(self, stage_key: str, actor: str) -> list[dict[str, Any]]:
        st = self._stage_actor(stage_key, actor)
        st["pose"] = "idle"
        return [{"actor": actor, "op": "stand"}]

    @staticmethod
    def _yaw_to(fx: float, fz: float, tx: float, tz: float) -> float:
        import math

        return math.atan2(tx - fx, tz - fz)

    def _visitor_point(self, stage_key: str) -> tuple[float, float]:
        return VISITOR_ANCHORS.get(stage_key, (0.0, 12.0))

    def _face_cmd(self, stage_key: str, actor: str, tx: float, tz: float, min_delta: float = 0.03) -> dict[str, Any] | None:
        """Turn `actor` to face (tx, tz). Returns a `face` command only if the turn is noticeable."""
        import math

        st = self._stage_actor(stage_key, actor)
        yaw = self._yaw_to(st["pos"][0], st["pos"][2], tx, tz)
        diff = (yaw - st["yaw"] + math.pi) % (2 * math.pi) - math.pi
        if abs(diff) < min_delta:
            return None
        return self._stage_face(stage_key, actor, yaw)

    def _dialogue_stage(self, agent_id: str, mode: str, action: str, walk_target: str | None = None) -> tuple[list[dict[str, Any]], str | None]:
        """Translate a dialogue action into stage commands, enforcing face-to-face conduct:

        * While seated at the Go board (act 4) the two players already face each other across the
          board; every reply / autonomous line / bow keeps them seated and facing each other.
        * When two people are present (archive, Go, river) an autonomous utterance turns the
          speaker and the listener toward each other; a manual reply turns the speaker toward the
          visitor (first-person player) and the companion toward the speaker.
        * With only one NPC present (gate, wilds) the speaker turns toward the visitor.
        * Bowing always happens after facing the person bowed to (the listener / visitor).
        """
        stage_key = ACT_IDS[self.act] if self.act != 4 else "go"
        cmds: list[dict[str, Any]] = []
        # Lao Dan had turned to the rack after being asked for silence: walk back to the desk first.
        if self.act == 3 and agent_id == "laozi" and action != "walk":
            lz = self._stage_actor("archive", "laozi")
            if abs(lz["pos"][0] - 0.0) > 0.05 or abs(lz["pos"][2] + 8.9) > 0.05:
                cmds.append(self._stage_walk("archive", "laozi", (0.0, -8.9), 0.0, speed=1.4))
        if mode == "auto" and action == "walk":
            targets = AUTO_WALK_TARGETS.get(stage_key, {}).get(agent_id, [])
            tgt = next((t for t in targets if t["id"] == walk_target), None)
            if tgt:
                cmds.append(self._stage_walk(stage_key, agent_id, (tgt["x"], tgt["z"]), tgt["yaw"], speed=1.6))
                return cmds, tgt["id"]
            action = "speak"
        # Seated at the Go board: both players stay seated and keep facing each other.
        if stage_key == "go":
            cmds.append(self._stage_gesture(agent_id, {"bow": "bow", "remain_silent": "still"}.get(action, "speak")))
            return cmds, None
        others = [a for a in ACT_AGENTS[self.act] if a != agent_id and a in self.stage.get(stage_key, {})]
        if mode == "auto" and others:
            # NPC ↔ NPC: speaker and listener face each other.
            other = others[0]
            o_st = self._stage_actor(stage_key, other)
            c1 = self._face_cmd(stage_key, agent_id, o_st["pos"][0], o_st["pos"][2])
            if c1:
                cmds.append(c1)
            s_st = self._stage_actor(stage_key, agent_id)
            c2 = self._face_cmd(stage_key, other, s_st["pos"][0], s_st["pos"][2])
            if c2:
                cmds.append(c2)
        else:
            # Addressing the player: speaker faces the visitor; a companion turns toward the speaker.
            vx, vz = self._visitor_point(stage_key)
            c1 = self._face_cmd(stage_key, agent_id, vx, vz)
            if c1:
                cmds.append(c1)
            s_st = self._stage_actor(stage_key, agent_id)
            for other in others:
                c2 = self._face_cmd(stage_key, other, s_st["pos"][0], s_st["pos"][2])
                if c2:
                    cmds.append(c2)
        gesture = {"bow": "bow", "remain_silent": "still"}.get(action, "speak")
        cmds.append(self._stage_gesture(agent_id, gesture))
        return cmds, None

    # ------------------------------------------------------------------ events
    def on_scene_shown(self, act: int) -> dict[str, Any]:
        """Called by the frontend when an act's 3D scene finishes loading (idempotent)."""
        if not (1 <= act <= 5) or act != self.act:
            return self._ev(True, "")
        cmds: list[dict[str, Any]] = []
        if act == 3 and not self.archive["entered"]:
            self.archive["entered"] = True
            self._ledger_add("archive-place")
        if act == 4 and not self.go.get("started"):
            self.go["started"] = True
            self._ledger_add("go-game")
            self._ledger_add("go-style")
            self._ledger_add("go-board")
        if act == 4:
            # Walk to the mats and sit down facing each other across the 19×19 board.
            for actor in ("laozi", "confucius"):
                st = self._stage_actor("go", actor)
                seat = GO_SEATS[actor]
                if st["pose"] == "sitting" and abs(st["pos"][0] - seat["pos"][0]) < 0.05 and abs(st["pos"][2] - seat["pos"][2]) < 0.05:
                    continue
                cmds.append(
                    self._stage_walk(
                        "go", actor, (seat["pos"][0], seat["pos"][2]), seat["yaw"],
                        pose_after="sitting", speed=1.8, to_y=seat["pos"][1],
                    )
                )
        return self._ev(True, "", None, stage=cmds)

    # ------------------------------------------------------------------ click on 3D node
    def click_node(self, act_key: str, node: str) -> dict[str, Any]:
        current_key = ACT_IDS[self.act] if self.act != 4 else "go"
        if act_key == "archive" and self.act == 3:
            return self._click_luoyi(node)
        if act_key == "go" and self.act == 4:
            return self._click_luoyi(node)
        if act_key != current_key:
            return self._ev(False, "这一幕尚未开始。")
        if act_key == "gate":
            return self._click_gate(node)
        if act_key == "wilds":
            return self._click_wilds(node)
        if act_key == "river":
            return self._click_river(node)
        return self._ev(False, "未知场景。")

    # ------------------------------------------------------------------ ACT 1 gate
    def _click_gate(self, node: str) -> dict[str, Any]:
        nm = ACT_NODE_MAPS["gate"].get(node)
        if not nm:
            return self._ev(False, "这里没有可查证的器物。")
        eid = nm["element"]
        if node == "obj_pack_slips":
            return self._pack("slips", via_click=True)
        if node == "obj_pack_xiu":
            return self._pack("xiu", via_click=True)
        if node == "obj_pack_rain":
            return self._pack("rain", via_click=True)
        if eid == "gate-place":
            self._ledger_add("gate-place")
        return self._ev(True, f"查证：{nm['label']}", self._card(eid))

    def _pack(self, item: str, via_click: bool = False) -> dict[str, Any]:
        if self.act != 1:
            return self._ev(False, "装车只能在鲁城门一幕进行。")
        info = GATE_ITEMS.get(item)
        if not info:
            return self._ev(False, "没有这件行装。")
        if item in self.gate["packed"]:
            return self._ev(True, f"「{info['name']}」已在行囊中。", self._card(info["element"]))
        self.gate["packed"].append(item)
        self._ledger_add("gate-kit")  # the packing checklist itself is an invented interface item
        if item in ("carriage", "horses", "servant"):
            self._ledger_add("gate-carriage")
            msg = f"已清点并收入行囊：{info['name']}（据）。"
        else:
            msg = f"已收入行囊：{info['name']}（{info['sub']}）。"
        stage_cmds: list[dict[str, Any]] = []
        if item == "carriage":
            stage_cmds.append(self._stage_walk("gate", "servant", (-3.0, 9.8), self._yaw_to(-3.0, 9.8, -5.0, 8.6)))
            stage_cmds.append(self._stage_gesture("servant", "inspect"))
        elif item == "horses":
            stage_cmds.append(self._stage_walk("gate", "servant", (-2.5, 6.9), self._yaw_to(-2.5, 6.9, -4.8, 6.1)))
            stage_cmds.append(self._stage_gesture("servant", "inspect"))
        elif item == "servant":
            stage_cmds.append(self._stage_walk("gate", "servant", (-1.3, 10.6), 0.15))
            stage_cmds.append(self._stage_gesture("servant", "bow"))
            stage_cmds.append(self._stage_walk("gate", "confucius", (0.9, 9.3), 0.12))
            stage_cmds.append(self._stage_gesture("confucius", "nod"))
        return self._ev(True, msg, self._card(info["element"]), stage=stage_cmds)

    def _depart_gate(self) -> dict[str, Any]:
        if self.act != 1:
            return self._ev(False, "已经启程了。")
        req = [k for k, v in GATE_ITEMS.items() if v["required"]]
        missing = [GATE_ITEMS[k]["name"] for k in req if k not in self.gate["packed"]]
        if missing:
            return self._ev(False, f"有据之物尚未齐备：{'、'.join(missing)}。先查证并收入行囊，方可揖别启程。")
        self.gate["departed"] = True
        self._ledger_add("gate-place")  # passing through the gate & carriage yard completes the inferred place
        self.world.turn += 1
        self.act = 2
        self.max_act = max(self.max_act, 2)
        return self._ev(
            True,
            "南宫敬叔整冠敛袖，向孔丘与竖子一揖——车声辚辚，离开鲁城门，向宋、郑之野行去。",
            None,
            transition=2,
        )

    # ------------------------------------------------------------------ ACT 2 wilds
    def _click_wilds(self, node: str) -> dict[str, Any]:
        stop = None
        if node == "place_wilds_song":
            stop = "song"
        elif node == "place_wilds_zheng":
            stop = "zheng"
        elif node in ("place_wilds_ford", "obj_wilds_ford_slips"):
            stop = "ford"
        elif node == "char_confucius":
            return self._ev(True, "同行者：孔丘", self._card("person:confucius"))
        if not stop:
            return self._ev(False, "这里没有可记录的见闻。")
        return self._visit_stop(stop)

    def _visit_stop(self, stop: str) -> dict[str, Any]:
        if self.act != 2:
            return self._ev(False, "观风只能在宋郑之野一幕进行。")
        info = WILDS_STOPS[stop]
        first = stop not in self.wilds["visited"]
        if first:
            self.wilds["visited"].append(stop)
        self.wilds["current"] = stop
        self._ledger_add(info["element"])
        # Companion Confucius walks to the viewpoint of the stop and inspects it.
        views = {"song": ((-5.4, 11.4), -2.2), "zheng": ((5.3, 4.9), 2.47), "ford": ((0.6, -7.2), 3.1416)}
        (vx, vz), vyaw = views[stop]
        cur_c = self._stage_actor("wilds", "confucius")
        if abs(cur_c["pos"][0] - vx) > 0.05 or abs(cur_c["pos"][2] - vz) > 0.05:
            stage_cmds = [self._stage_walk("wilds", "confucius", (vx, vz), vyaw, pose_after="inspecting", speed=1.8)]
        else:
            stage_cmds = [self._stage_gesture("confucius", "inspect")]
        if info.get("later_echo"):
            self.wilds["last_echo"] = stop
            msg = (
                "【后世回响卡】“礼失而求诸野”出自东汉《汉书·艺文志》，是后世对“野中有礼”的总结，"
                "不是前518年的现场口号——不入前518年角色之口，也不进入 Agent 记忆。"
            )
            card = self._card(info["element"])
            if card:
                card = dict(card)
                card["later_echo"] = {
                    "label": "后世回响 · 不进入前518年角色之口",
                    "era": "东汉（约公元1世纪）",
                }
            return self._ev(True, msg, card, later_echo=True, stage=stage_cmds)
        msg = f"已记下见闻：{info['name']}（{TIER_ZH[info['tier']]}）。可完全核实者 0 条；所见入账，不作定论。"
        return self._ev(True, msg, self._card(info["element"]), stage=stage_cmds)

    def _leave_wilds(self) -> dict[str, Any]:
        if self.act != 2:
            return self._ev(False, "不在宋郑之野。")
        missing = [WILDS_STOPS[s]["name"] for s in ("song", "zheng", "ford") if s not in self.wilds["visited"]]
        if missing:
            return self._ev(False, f"尚有三处未停：{'、'.join(missing)}。一天只够停三处，看完了再西行洛邑。")
        self.act = 3
        self.max_act = max(self.max_act, 3)
        self._enter_luoyi(place="archive_hall")
        self.on_scene_shown(3)
        return self._ev(
            True,
            "三处观风已毕。南宫敬叔与孔丘西入洛邑，登上夯土高台，步入周守藏室——老聃正在漆案后校理竹简。",
            None,
            transition=3,
        )

    def _enter_luoyi(self, place: str) -> None:
        """Reset the Week 8 Luoyi world and gather characters for act 3 (archive) or 4 (courtyard)."""
        self.world.reset()
        self.world.turn = 1
        for cid in ("nangong", "confucius", "laozi"):
            self.world.characters[cid]["place_id"] = place
            self.world.characters[cid]["pose"] = "idle"
            self.world.characters[cid]["focus"] = None
        self.world.characters["nangong"]["pose"] = "standing"
        if place == "archive_hall":
            self.stage["archive"] = copy.deepcopy(STAGE_INIT["archive"])
            self.world.characters["confucius"]["inspected"] = ["bamboo_slips", "writing_desk"]
            self.world.characters["laozi"]["inspected"] = ["bamboo_slips"]
            nar = (
                "南宫敬叔与孔丘步入周守藏室。四枚礼案竹简摊在黑漆几案上，老聃于案后待客——"
                "问礼从具体的旧典与例外开始，而非听训。"
            )
        else:
            self.stage["go"] = copy.deepcopy(STAGE_INIT["go"])
            nar = (
                "守藏室礼问既毕，众人移步庭院。十九道棋枰设于石径旁，老聃与孔丘各入蒲席隔枰对坐；"
                "老聃执白、孔丘执黑，对弈一局十九道（四枚座子、白先、43 手），请南宫敬叔在东席观弈——"
                "弈有据，盘制与材质为推，对弈交互为设。"
            )
        self.world.events = []
        self.world._record_event("world", place, "scene_enter", True, nar, {"act": self.act})

    # ------------------------------------------------------------------ ACT 3 archive
    def _click_luoyi(self, node: str) -> dict[str, Any]:
        nm = ACT_NODE_MAPS["luoyi"].get(node)
        if not nm:
            return self._ev(False, "这里没有可查证的器物。")
        eid = nm["element"]
        slip_map = {
            "obj_slip_eclipse": "eclipse",
            "obj_slip_masters": "masters",
            "obj_slip_shiyi": "shiyi",
            "obj_slip_boqin": "boqin",
        }
        if self.act == 3 and node in slip_map:
            return self._ask_slip(slip_map[node])
        if node == "obj_go_board":
            return self._inspect_board()
        if eid == "archive-place":
            self._ledger_add("archive-place")
        elif eid == "archive-shelf":
            self._ledger_add("archive-shelf")
        elif node in ("obj_bamboo_slips", "obj_writing_desk"):
            self._ledger_add("archive-shelf")
        card = self._card(eid)
        return self._ev(True, f"查证：{nm['label']}", card)

    def _ask_slip(self, key: str) -> dict[str, Any]:
        if self.act != 3:
            return self._ev(False, "请问礼案只能在周守藏室一幕进行。")
        if key not in SLIP_KEYS:
            return self._ev(False, "案上没有这枚竹简。")
        eid = f"archive-{key}"
        el = ELEMENTS[eid]
        first = key not in self.archive["asked"]
        if first:
            self.archive["asked"].append(key)
        self._ledger_add("archive-shelf")  # taking a slip from the desk & rack presupposes the inferred furniture
        self._ledger_add(eid)
        self.archive["reply"] = {
            "key": key,
            "silent": False,
            "title": el["name"],
            "quote": el.get("quote", ""),
            "gloss": el.get("gloss", ""),
            "source_label": el.get("source_label", ""),
            "tier": el["status"],
            "first": first,
        }
        self.world.characters["laozi"]["pose"] = "speaking"
        self.world.characters["laozi"]["last_utterance"] = el.get("gloss", "")
        # Lao Dan returns to the desk if he had turned to the rack; Confucius steps up beside the desk and bows once.
        stage_cmds: list[dict[str, Any]] = []
        lz = self._stage_actor("archive", "laozi")
        if abs(lz["pos"][0] - 0.0) > 0.05 or abs(lz["pos"][2] + 8.9) > 0.05:
            stage_cmds.append(self._stage_walk("archive", "laozi", (0.0, -8.9), 0.0, speed=1.5))
        # Lao Dan turns to face the visitor before answering.
        fc = self._face_cmd("archive", "laozi", *self._visitor_point("archive"))
        if fc:
            stage_cmds.append(fc)
        stage_cmds.append(self._stage_gesture("laozi", "speak"))
        cf = self._stage_actor("archive", "confucius")
        face_lz = self._yaw_to(1.9, -8.2, lz["pos"][0], lz["pos"][2])
        if first and (abs(cf["pos"][0] - 1.9) > 0.05 or abs(cf["pos"][2] + 8.2) > 0.05):
            stage_cmds.append(self._stage_walk("archive", "confucius", (1.9, -8.2), face_lz, speed=1.5))
            stage_cmds.append(self._stage_gesture("confucius", "bow"))
        else:
            c2 = self._face_cmd("archive", "confucius", lz["pos"][0], lz["pos"][2])
            if c2:
                stage_cmds.append(c2)
            stage_cmds.append(self._stage_gesture("confucius", "nod"))
        reply_text = f"老聃取简答曰：「{el.get('quote', '')}」——{el.get('gloss', '')}（{el.get('source_label', '')}）"
        return self._ev(True, reply_text, self._card(eid), reply=self.archive["reply"], stage=stage_cmds)

    def _ask_silence(self) -> dict[str, Any]:
        if self.act != 3:
            return self._ev(False, "此刻不在守藏室。")
        self.archive["silent_count"] += 1
        self.archive["reply"] = {
            "key": None,
            "silent": True,
            "title": "请老聃默然",
            "quote": "老聃默然不语，只以手指了指案上其余竹简。",
            "gloss": "沉默也是回答：老聃有权不答，问礼不是有问必答的训诫。",
            "source_label": "设计（设）：自主沉默权",
            "tier": "invented",
            "first": False,
        }
        # Turn his back, walk to the bamboo-slip rack, and keep silent (自主沉默权).
        stage_cmds = [
            self._stage_walk("archive", "laozi", (0.0, -9.85), 3.1416, speed=1.3),
            self._stage_gesture("laozi", "still"),
            self._stage_gesture("confucius", "nod"),
        ]
        return self._ev(True, "南宫敬叔拱手请教，老聃默然不语，转身走到简架前理简，只以手指了指案上其余竹简。", None, reply=self.archive["reply"], stage=stage_cmds)

    def _leave_archive(self) -> dict[str, Any]:
        if self.act != 3:
            return self._ev(False, "不在周守藏室。")
        if not self.archive["asked"]:
            return self._ev(False, "既入守藏室，至少取一枚竹简请问老聃，再辞别入庭。")
        self.act = 4
        self.max_act = max(self.max_act, 4)
        self._enter_luoyi(place="courtyard")
        self.go["started"] = True
        self._ledger_add("go-game")
        self._ledger_add("go-style")
        self._ledger_add("go-board")
        return self._ev(
            True,
            "四枚竹简中已问「" + "」「".join(ELEMENTS[f"archive-{k}"]["name"].split("·")[-1].split("（")[0] for k in self.archive["asked"]) + "」。"
            "辞别老聃，移步中庭——十九道棋枰已设，老聃执白、孔丘执黑，一局四十三手（四枚座子、白先），请你在东席观弈、逐手落子。",
            None,
            transition=4,
        )

    # ------------------------------------------------------------------ ACT 4 go
    # 对弈：本幕呈现老聃（白）与孔丘（黑）在庭院的一局十九道对弈（43 手，终局黑 23、白 23，黑提白 1）。
    # 对局着法由 sources/processed/imported_game.json 的 43 手数据驱动（19 路、白先、四座子）；
    # 每一步由 go_engine 按棋理校验，3D 中由落子者亲手落子、亲手提子。
    def _inspect_board(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "棋枰只在庭院弈棋一幕。")
        self.go["inspected"] = True
        self._ledger_add("go-style")
        self._ledger_add("go-board")
        card = self._card("go-style")
        return self._ev(
            True,
            "观弈盘：十九道、361 点；老聃执白、孔丘执黑，四枚座子、白先、共 43 手；盘制、材质与棋风为推，对弈与落子交互为设。",
            card,
        )

    def _replay_comment(self, n: int, move: dict[str, Any]) -> str | None:
        total = self.go["total"]
        if not (n == 1 or n % 10 == 0 or n == total):
            return None
        who = "laozi" if move["color"] == "white" else "confucius"
        arr = GO_QUOTES[who]
        q = arr[(n // 10 + (1 if who == "confucius" else 0)) % len(arr)]
        label = "老聃应手曰" if who == "laozi" else "孔子落子曰"
        return f"{label}：{q['t']}——{q['s']}"

    def _replay_to(self, cursor: int) -> None:
        n = self.go["record"]["board_size"]
        board = [EMPTY] * (n * n)
        for s in IMPORTED_GAME["setup"]:
            board[s["y"] * n + s["x"]] = BLACK if s["color"] == "black" else WHITE
        captures_b = captures_w = 0
        ko: int | None = None
        applied: list[dict[str, Any]] = []
        comments: list[str] = []
        for i, mv in enumerate(IMPORTED_GAME["moves"][:cursor], start=1):
            col = BLACK if mv["color"] == "black" else WHITE
            idx = mv["y"] * n + mv["x"]
            res = try_move(board, idx, col, ko, n)
            if not res["ok"]:
                raise RuntimeError(f"Imported record move {i} is illegal: {res['reason']}")
            board = res["board"]
            ko = res["ko_point"]
            if col == BLACK:
                captures_b += res["captured"]
            else:
                captures_w += res["captured"]
            entry = {
                "n": i, "color": mv["color"], "x": mv["x"], "y": mv["y"], "idx": idx,
                "captured": res["captured"], "captured_idx": list(res.get("captured_points") or []),
            }
            applied.append(entry)
            c = self._replay_comment(i, mv)
            if c:
                comments.append(c)
        self.go["board"] = board
        self.go["cursor"] = cursor
        self.go["moves"] = applied
        self.go["captures_black"] = captures_b
        self.go["captures_white"] = captures_w
        self.go["commentary"] = comments[-12:]
        self.go["last_move"] = applied[-1] if applied else None

    def _go_next(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "对弈只在庭院弈棋一幕。")
        total = self.go["total"]
        if self.go["cursor"] >= total:
            self.go["finished"] = True
            return self._ev(False, f"此局已终：共 {total} 手。可往洛邑河边。")
        prev_comments = len(self.go["commentary"])
        nxt = self.go["cursor"] + 1
        self._replay_to(nxt)
        mv = self.go["moves"][-1]
        s = board_summary(self.go["board"])
        who = "白" if mv["color"] == "white" else "黑"
        msg = (
            f"对弈：第 {mv['n']} / {total} 手 · {who}落（{mv['x'] + 1},{mv['y'] + 1}）"
            + (f"，提 {mv['captured']} 子" if mv["captured"] else "")
            + f"。盘面：黑 {s['black']} 子、白 {s['white']} 子。"
        )
        captured_idx = list(mv.get("captured_idx") or [])
        place_dur = PLACE_GESTURE_DUR + CAPTURE_EXTRA_DUR * len(captured_idx)
        stage_cmds: list[dict[str, Any]] = []
        if mv["color"] == "white":
            stage_cmds.append(self._stage_gesture(
                "laozi", "place", idx=mv["idx"], color="white", dur=place_dur, captured=(captured_idx or None),
            ))
            other = "confucius"
        else:
            stage_cmds.append(self._stage_gesture(
                "confucius", "place", idx=mv["idx"], color="black", dur=place_dur, captured=(captured_idx or None),
            ))
            other = "laozi"
        # The other sitter watches the stone land, then reacts (a beat after the placer starts the gesture).
        if len(self.go["commentary"]) > prev_comments:
            stage_cmds.append(self._stage_gesture(other, "speak", dur=REACT_SPEAK_DUR, delay=REACT_GESTURE_DELAY))
        else:
            stage_cmds.append(self._stage_gesture(other, "nod", dur=REACT_NOD_DUR, delay=REACT_GESTURE_DELAY))
        if nxt >= total:
            self.go["finished"] = True
            msg += (
                f" 对弈已毕（共 {total} 手）：黑 {s['black']} 子、白 {s['white']} 子；"
                f"黑提白 {self.go['captures_black']}、白提黑 {self.go['captures_white']}。"
                "二人仍隔枰对坐；可往洛邑河边。"
            )
        return self._ev(True, msg, None, go_summary=s, stage=stage_cmds)

    def _go_prev(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "对弈只在庭院弈棋一幕。")
        if self.go["cursor"] <= 0:
            return self._ev(False, "已在开局（四枚座子、白先），不能继续回退。")
        self.go["finished"] = False
        self._replay_to(self.go["cursor"] - 1)
        return self._ev(True, f"回退到第 {self.go['cursor']} 手（共 {self.go['total']} 手）。", None, go_summary=board_summary(self.go["board"]))

    def _go_restart(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "对弈只在庭院弈棋一幕。")
        self.go["finished"] = False
        self._replay_to(0)
        return self._ev(True, f"已回到开局：四枚座子、白先，共 {self.go['total']} 手。", None, go_summary=board_summary(self.go["board"]))

    def _go_move(self, idx: Any) -> dict[str, Any]:
        return self._ev(False, "本幕为孔老对弈的固定进程，请用「下一手」或「自动落子」逐手推进。")

    def _go_finish(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "对弈只在庭院弈棋一幕。")
        if self.go["cursor"] < self.go["total"]:
            return self._ev(False, f"对弈尚未结束：已到第 {self.go['cursor']} / {self.go['total']} 手，请继续「下一手」或「自动落子」。")
        if self.go["finished"]:
            return self._ev(False, "此局已终。可往洛邑河边。")
        self.go["finished"] = True
        return self._ev(True, "对弈已毕。可往洛邑河边。", None, go_summary=board_summary(self.go["board"]))

    def _leave_court(self) -> dict[str, Any]:
        if self.act != 4:
            return self._ev(False, "不在庭院。")
        if not self.go["finished"]:
            return self._ev(False, f"此局尚未终了（{self.go['cursor']} / {self.go['total']} 手）。请先逐手或自动落子至最后一手。")
        self.act = 5
        self.max_act = max(self.max_act, 5)
        self._ledger_add("river-bank")
        self.stage["river"] = copy.deepcopy(STAGE_INIT["river"])
        return self._ev(
            True,
            "一局弈罢，众人出礼院南门，沿洛水行至河边。暮色四合，老聃将行——",
            None,
            transition=5,
        )

    # ------------------------------------------------------------------ ACT 5 river
    def _click_river(self, node: str) -> dict[str, Any]:
        nm = ACT_NODE_MAPS["river"].get(node)
        if not nm:
            return self._ev(False, "河边没有可查证的器物。")
        eid = nm["element"]
        if node == "place_river_bank":
            self.river["inspected"] = True
            self._ledger_add("river-bank")
            return self._ev(True, "查证：洛邑河边（推）", self._card("river-bank"))
        if node == "obj_river_sayings":
            if self.river["chosen"]:
                return self._ev(True, "三简之中，你已带走一句。", self._card("river-words"))
            return self._ev(True, "案上三枚赠言简：只能选一句带走。", self._card("river-rite"))
        return self._ev(True, f"查证：{nm['label']}", self._card(eid))

    def _choose_saying(self, key: str) -> dict[str, Any]:
        if self.act != 5:
            return self._ev(False, "赠言只能在洛邑河边选。")
        if self.river["chosen"]:
            return self._ev(False, "已经带走了一句赠言——三句只能选其一。")
        el = ELEMENTS["river-words"]
        saying = next((s for s in el.get("sayings", []) if s["key"] == key), None)
        if not saying:
            return self._ev(False, "没有这句赠言。")
        self.river["chosen"] = key
        self.river["chosen_data"] = saying
        self._ledger_add("river-words")
        self._ledger_add("river-rite")
        card = self._card("river-words")
        msg = (
            f"老聃临水赠言，南宫敬叔只取一句：「{saying['q']}」（{saying['short']}，{saying['src']}）。"
            "水面泛起涟漪，孔子望水而叹：「吾今日见老子，其犹龙邪！」"
        )
        # Lao Dan walks to the water's edge and speaks; Confucius walks to the bank and sighs at the water.
        # Both turn toward the visitor (first-person player) to speak, keeping face-to-face eye line with the addressee.
        vx, vz = self._visitor_point("river")
        yaw_l = self._yaw_to(-1.0, 6.0, vx, vz)
        yaw_c = self._yaw_to(1.1, 6.1, vx, vz)
        stage_cmds = [
            self._stage_walk("river", "laozi", (-1.0, 6.0), yaw_l, speed=1.6),
            self._stage_gesture("laozi", "speak", dur=1.6),
            self._stage_walk("river", "confucius", (1.1, 6.1), yaw_c, speed=1.6),
            self._stage_gesture("confucius", "speak", dur=1.7),
        ]
        return self._ev(True, msg, card, ripple=True, saying=saying, you_long={"quote": el.get("you_long_quote"), "source": el.get("you_long_source")}, stage=stage_cmds)

    def _finish_journey(self) -> dict[str, Any]:
        if self.act != 5:
            return self._ev(False, "尚未到河边。")
        if not self.river["chosen"]:
            return self._ev(False, "先在三句赠言中选一句带走。")
        self.river["ended"] = True
        self.complete = True
        t = self.tally()
        msg = f"五幕行旅终。行旅账本共 {t['total']} 条：据 {t['evidenced']} · 推 {t['inferred']} · 设 {t['invented']}。"
        lz = self._stage_actor("river", "laozi")
        cf = self._stage_actor("river", "confucius")
        stage_cmds = [
            self._stage_face("river", "laozi", self._yaw_to(lz["pos"][0], lz["pos"][2], cf["pos"][0], cf["pos"][2])),
            self._stage_face("river", "confucius", self._yaw_to(cf["pos"][0], cf["pos"][2], lz["pos"][0], lz["pos"][2])),
            self._stage_gesture("laozi", "bow"),
            self._stage_gesture("confucius", "bow"),
        ]
        return self._ev(True, msg, None, summary=self.summary(), stage=stage_cmds)

    def summary(self) -> dict[str, Any]:
        return {
            "ledger": list(self.ledger),
            "tally": self.tally(),
            "gate_packed": list(self.gate["packed"]),
            "wilds_visited": list(self.wilds["visited"]),
            "archive_asked": list(self.archive["asked"]),
            "go_moves": self.go["cursor"],
            "go_total": self.go["total"],
            "go_record": dict(self.go["record"]),
            "go_finished": bool(self.go["finished"]),
            "go_summary": board_summary(self.go["board"]),
            "go_captures": {"black": self.go["captures_black"], "white": self.go["captures_white"]},
            "saying": self.river["chosen_data"],
            "you_long": {
                "quote": ELEMENTS["river-words"].get("you_long_quote"),
                "source": ELEMENTS["river-words"].get("you_long_source"),
            },
        }

    # ------------------------------------------------------------------ action dispatcher
    def action(self, payload: dict[str, Any]) -> dict[str, Any]:
        typ = str(payload.get("type") or "").strip()
        if typ == "reset":
            self.reset()
            return self._ev(True, "已重置五幕行旅。", None, transition=1)
        if typ == "scene_shown":
            return self.on_scene_shown(int(payload.get("act") or self.act))
        if typ == "click":
            return self.click_node(str(payload.get("act") or ACT_IDS[self.act]), str(payload.get("node") or ""))
        if typ == "pack_item":
            return self._pack(str(payload.get("item") or ""))
        if typ == "depart_gate":
            return self._depart_gate()
        if typ == "visit_stop":
            return self._visit_stop(str(payload.get("stop") or ""))
        if typ == "leave_wilds":
            return self._leave_wilds()
        if typ == "ask_slip":
            return self._ask_slip(str(payload.get("key") or ""))
        if typ == "ask_silence":
            return self._ask_silence()
        if typ == "leave_archive":
            return self._leave_archive()
        if typ == "inspect_board":
            return self._inspect_board()
        if typ == "go_next":
            return self._go_next()
        if typ == "go_prev":
            return self._go_prev()
        if typ == "go_restart":
            return self._go_restart()
        if typ == "go_move":
            return self._go_move(payload.get("idx"))
        if typ == "go_finish":
            return self._go_finish()
        if typ == "set_go_level":
            return self._ev(False, "本幕为孔老对弈，不设棋力档位与自由选点。")
        if typ == "leave_court":
            return self._leave_court()
        if typ == "choose_saying":
            return self._choose_saying(str(payload.get("key") or ""))
        if typ == "finish_journey":
            return self._finish_journey()
        return self._ev(False, f"未知操作：{typ}")

    # ------------------------------------------------------------------ free dialogue
    def _dialogue_context(self, agent_id: str) -> dict[str, Any]:
        act = self.act
        act_key = ACT_IDS[act]
        present: list[str] = []
        recent: list[str] = []
        if act == 1:
            place_id = "lucheng_gate"
            present = ["南宫敬叔", "御车竖子"]
            state_note = (
                "行囊已备：" + ("、".join(GATE_ITEMS[k]["name"] for k in self.gate["packed"]) or "尚未装车")
                + "。三件有据之物（一乘车、两马、一竖子）齐备即可揖别启程。"
            )
        elif act == 2:
            cur = self.wilds.get("current") or "song"
            place_id = {"song": "wilds_song", "zheng": "wilds_zheng", "ford": "wilds_ford"}[cur]
            present = ["南宫敬叔"]
            state_note = (
                "已停靠：" + ("、".join(WILDS_STOPS[s]["name"] for s in self.wilds["visited"]) or "尚无")
                + "。田野只给线索，可完全核实者 0 条。"
            )
        elif act == 3:
            pid = self.world.characters[agent_id]["place_id"]
            place_id = pid
            present = [
                c["name"] for cid, c in self.world.characters.items()
                if cid != agent_id and c["place_id"] == pid and cid != "nangong"
            ] + ["南宫敬叔（来访者）"]
            state_note = (
                "已问礼案：" + ("、".join(self.archive["asked"]) or "尚未请问")
                + "。案上仍有竹简；可请问，也可请老聃默然。"
            )
        elif act == 4:
            pid = self.world.characters[agent_id]["place_id"]
            place_id = pid
            others = [
                f"{AGENT_NAMES[o]}（{'北席·与孔丘隔枰面对面' if o == 'laozi' else '南席·与老聃隔枰面对面'}）"
                for o in ("laozi", "confucius")
                if o != agent_id
            ]
            present = ["南宫敬叔（东席·观弈问难）"] + others
            s = board_summary(self.go["board"])
            tail = "、".join(
                f"第{m['n']}手{'黑' if m['color'] == 'black' else '白'}（{m['x'] + 1},{m['y'] + 1}）"
                + (f"提{m['captured']}子" if m["captured"] else "")
                for m in self.go["moves"][-6:]
            ) or "尚未落子（仅四枚座子）"
            last_comments = "；".join(c.split("——")[0] for c in self.go["commentary"][-3:]) or "尚无"
            state_note = (
                f"十九道对弈：老聃执白、孔丘执黑，正在庭院棋枰上对弈一局（19 路、四枚座子、白先、共 {self.go['total']} 手）。"
                f"已下 {self.go['cursor']} / {self.go['total']} 手{'（对弈已毕）' if self.go['finished'] else ''}；"
                f"当前盘面黑 {s['black']} 子、白 {s['white']} 子（含四座子）；黑提白 {self.go['captures_black']}、白提黑 {self.go['captures_white']}。"
                f"最近落子：{tail}。最近弈语：{last_comments}。"
                "老聃坐北席、孔丘坐南席，二人隔枰正对、面对面；老聃执白、孔丘执黑，白方落子由老聃亲手落到盘上、黑方落子由孔丘亲手落到盘上，提子时由落子者亲手把被提之子提起；南宫敬叔在东席观弈并问难。"
                "你发言时请面向对坐的对方（或来问的南宫敬叔），保持面对面。"
                "此刻请以这盘棋对局者的身份，扣住当前盘面（手数、落点、提子与形势）来谈“弈之道”：孔丘从“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”"
                "“饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已”出发；老聃从“上善若水，水善利万物而不争”“夫唯不争，故无尤”"
                "“柔弱胜刚强”“知其雄，守其雌”“多言数穷，不如守中”出发。二人可互相应答、引眼前棋局为喻、就“争与不争”温和商量或驳难。"
            )
        else:
            place_id = "river_bank"
            present = ["南宫敬叔", "老聃（若对老聃说）", "孔丘（若对孔丘说）", "御车竖子"]
            present = [p for p in present if not (agent_id == "laozi" and p.startswith("老聃")) and not (agent_id == "confucius" and p.startswith("孔丘"))]
            state_note = (
                "洛水送别。" + (
                    "已带走赠言：" + self.river["chosen_data"]["short"] if self.river["chosen"] else "三句赠言尚未选择；只能带走一句。"
                )
            )
        for m in self.dialogue[-4:]:
            recent.append(f"{m['name']}：{m['text']}")
        # add recent world events for acts 3/4
        for ev in self.world.events[-3:]:
            if ev.get("narrative"):
                recent.append(ev["narrative"][:80])
        info = ACT_PLACE_INFO.get(place_id) or PLACES.get(place_id) or {"name": place_id, "ambient": ""}
        return {
            "act_id": act_key,
            "act_name": ACT_NAMES[act],
            "place_name": info["name"],
            "place_id": place_id,
            "present": present,
            "ambient": info.get("ambient") or PLACES.get(place_id, {}).get("ambient", ""),
            "recent": recent,
            "state_note": state_note,
        }

    def say(self, agent_id: str, text: str, conn: sqlite3.Connection, mode: str = "reply", custom_model: str | None = None, api_key: str | None = None) -> dict[str, Any]:
        from agents import call_scene_dialogue

        if agent_id not in ACT_AGENTS[self.act]:
            raise ValueError(f"此刻不能与「{AGENT_NAMES.get(agent_id, agent_id)}」对话；在场可对话者：{'、'.join(AGENT_NAMES[a] for a in ACT_AGENTS[self.act])}。")
        text = (text or "").strip()
        if mode == "reply" and not text:
            raise ValueError("请输入要对先贤说的话。")
        if len(text) > 200:
            text = text[:200]
        ctx = self._dialogue_context(agent_id)
        stage_key = ctx["act_id"]  # gate / wilds / archive / go / river
        walk_targets = [dict(t) for t in AUTO_WALK_TARGETS.get(stage_key, {}).get(agent_id, [])]
        allowed = ["speak", "bow", "remain_silent"] + (["walk"] if (mode == "auto" and walk_targets) else [])
        res = call_scene_dialogue(
            agent_id,
            act_id=ctx["act_id"],
            act_name=ctx["act_name"],
            place_name=ctx["place_name"],
            place_id=ctx["place_id"],
            present=ctx["present"],
            ambient=ctx["ambient"],
            recent=ctx["recent"],
            player_utterance=text,
            state_note=ctx["state_note"],
            mode=mode,
            conn=conn,
            custom_model=custom_model,
            allowed_actions=allowed if mode == "auto" else None,
            walk_targets=walk_targets if mode == "auto" else None,
            api_key=api_key,
        )
        action = str(res.get("action") or "speak")
        walk_id = res.get("walk_to") if action == "walk" else None
        cmds, walk_id = self._dialogue_stage(agent_id, mode, action, walk_id)
        if action == "walk" and not walk_id:
            action = "speak"
            cmds, walk_id = self._dialogue_stage(agent_id, mode, action, None)
        res["action"] = action
        if walk_id:
            res["walk_target"] = walk_id
        res["stage"] = cmds
        if mode == "reply":
            self.dialogue.append({"role": "player", "name": "南宫敬叔", "text": text, "act": self.act})
        self.dialogue.append(
            {
                "role": "agent",
                "agent_id": agent_id,
                "name": AGENT_NAMES.get(agent_id, agent_id),
                "text": res["reply"],
                "mood": res.get("mood", ""),
                "action": res.get("action", "speak"),
                "thought": res.get("thought", ""),
                "walk_target": res.get("walk_target"),
                "act": self.act,
                "auto": mode == "auto",
                "telemetry": res.get("telemetry", {}),
            }
        )
        self.dialogue = self.dialogue[-60:]
        if agent_id in self.world.characters and self.act in (3, 4):
            self.world.characters[agent_id]["last_utterance"] = res["reply"][:140]
            self.world.characters[agent_id]["pose"] = "speaking" if res.get("action") != "remain_silent" else "contemplating"
        return {
            "ok": True,
            "agent_id": agent_id,
            "reply": res["reply"],
            "action": res.get("action"),
            "walk_target": res.get("walk_target"),
            "mood": res.get("mood"),
            "thought": res.get("thought", ""),
            "telemetry": res.get("telemetry", {}),
            "stage": cmds,
        }

    # ------------------------------------------------------------------ acts metadata
    def acts_meta(self) -> list[dict[str, Any]]:
        out = []
        for e in ELEMENTS.values():
            if e.get("is_ledger") and e.get("scene_node"):
                pass
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        return data.get("acts", [])
