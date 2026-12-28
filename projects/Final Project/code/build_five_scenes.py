#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the five-act Blockbench (.bbmodel) scenes & props and export GLBs.

Reuses Week 8's `build_blockbench.py` (atlas, BBCube/BBGroup, articulated characters,
glTF exporter) without touching its 9 original models or luoyi_scene.glb.

New native Blockbench files (saved to research/outputs/3d/blockbench/):
  - gate_scene.bbmodel        鲁城门 · 装车与辞行 (act 1)
  - wilds_scene.bbmodel       宋郑之野 · 观风与问道 (act 2)
  - river_scene.bbmodel       洛邑河边 · 临水赠言 (act 5)
  - luoyi_five_scenes.bbmodel 洛邑礼院 + 四枚礼案竹简 + 十七道棋枰 (acts 3 & 4)
  - go_board.bbmodel          standalone 17×17 board & bowls
  - ritual_slips.bbmodel      standalone four ritual-case bamboo slips
  - travel_items.bbmodel      standalone travel-kit props (礼简/束脩/蓑衣)

New GLBs (research/outputs/3d/):
  - gate_scene.glb, wilds_scene.glb, luoyi_five_scenes.glb, river_scene.glb
  - plus *_nodes.json node→evidence maps

Run from the project root:

    python -X utf8 code/build_five_scenes.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build_blockbench as B
from build_blockbench import BBCube, BBGroup, save_bbmodel

S = B.BB_SCALE
ROOT = B.ROOT
GLB_DIR = B.GLB_OUT_DIR


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #

def box(group: BBGroup, name: str, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, tile: str | dict[str, str]) -> None:
    """Add a cube in METRES (converted to Blockbench units)."""
    tiles = tile if isinstance(tile, dict) else {"all": tile}
    group.cubes.append(
        BBCube(name, [x0 * S, y0 * S, z0 * S], [x1 * S, y1 * S, z1 * S], tiles)
    )


def tree(group: BBGroup, name: str, x: float, z: float, h: float = 5.0, crown: float = 1.8, foliage: str = "cypress_foliage", trunk: str = "cypress_bark") -> None:
    box(group, f"{name}_trunk", x - 0.22, 0, z - 0.22, x + 0.22, h * 0.62, z + 0.22, trunk)
    box(group, f"{name}_crown1", x - crown, h * 0.45, z - crown, x + crown, h * 0.8, z + crown, foliage)
    box(group, f"{name}_crown2", x - crown * 0.72, h * 0.72, z - crown * 0.72, x + crown * 0.72, h, z + crown * 0.72, foliage)


def make_pack_groups() -> list[BBGroup]:
    """Travel-kit options (invented objects) on a woven mat near the Lu gate."""
    groups: list[BBGroup] = []

    # 礼简 bundle
    g1 = BBGroup(name="obj_pack_slips", origin=[2.4 * S, 0, 11.4 * S], evidence_id="gate-kit", evidence_status="invented")
    box(g1, "pack_mat_slips", 1.85, 0, 10.9, 2.95, 0.04, 11.95, "woven_mat")
    box(g1, "slips_bundle_body", 2.22, 0.04, 11.22, 2.58, 0.42, 11.38, "bamboo_slips")
    box(g1, "slips_band_top", 2.20, 0.34, 11.20, 2.60, 0.40, 11.40, "red_lacquer_wood")
    box(g1, "slips_band_bottom", 2.20, 0.08, 11.20, 2.60, 0.14, 11.40, "red_lacquer_wood")
    box(g1, "slips_roll", 2.62, 0.04, 11.28, 2.84, 0.10, 11.36, "bamboo_slips")
    groups.append(g1)

    # 束脩 bundle
    g2 = BBGroup(name="obj_pack_xiu", origin=[3.4 * S, 0, 11.4 * S], evidence_id="gate-kit", evidence_status="invented")
    box(g2, "xiu_package", 3.14, 0.0, 11.14, 3.66, 0.30, 11.66, "woven_mat")
    box(g2, "xiu_tie_a", 3.11, 0.02, 11.34, 3.69, 0.32, 11.42, "red_lacquer_wood")
    box(g2, "xiu_tie_b", 3.34, 0.02, 11.11, 3.42, 0.32, 11.69, "red_lacquer_wood")
    groups.append(g2)

    # 蓑衣 (straw raincoat leaning in three tiers)
    g3 = BBGroup(name="obj_pack_rain", origin=[4.4 * S, 0, 11.4 * S], evidence_id="gate-kit", evidence_status="invented")
    box(g3, "raincoat_stand", 4.36, 0.0, 11.36, 4.44, 0.95, 11.44, "aged_timber")
    box(g3, "raincoat_tier_low", 4.02, 0.25, 11.20, 4.78, 0.62, 11.58, "woven_mat")
    box(g3, "raincoat_tier_mid", 4.10, 0.60, 11.24, 4.70, 0.90, 11.54, "woven_mat")
    box(g3, "raincoat_tier_top", 4.20, 0.88, 11.28, 4.60, 1.12, 11.50, "aged_timber")
    groups.append(g3)
    return groups


# --------------------------------------------------------------------------- #
# 1. Act 1 — 鲁城门 (Lu city gate, dawn)
# --------------------------------------------------------------------------- #

def build_gate_scene() -> list[BBGroup]:
    groups: list[BBGroup] = []

    ground = BBGroup(name="scene_gate_ground", origin=[0, 0, 0])
    # Earth ground & road (road runs south from the gate)
    box(ground, "ground_earth", -24, -0.4, -16, 24, 0, 24, "grass_earth")
    box(ground, "road_ns", -2.6, 0, -5.4, 2.6, 0.06, 24, "rammed_earth")
    box(ground, "road_cross", -12, 0, 12.0, 12, 0.055, 14.6, "rammed_earth")
    box(ground, "road_apron_w", -9, 0, -5.4, -2.6, 0.05, -3.2, "rammed_earth")
    box(ground, "road_apron_e", 2.6, 0, -5.4, 9, 0.05, -3.2, "rammed_earth")
    # Grass verges
    box(ground, "verge_w1", -16, 0, 2, -3.0, 0.03, 9, "grass_earth")
    box(ground, "verge_e1", 3.0, 0, 1, 17, 0.03, 8, "cypress_foliage")
    # Trees & scattered stones around the gate yard
    for i, (tx, tz, th, tc) in enumerate([(-13.5, 15.5, 5.6, 2.0), (-17, 4, 4.8, 1.7), (13.2, 16.5, 5.2, 1.9), (16.5, 3.5, 5.4, 1.8), (-9.5, 20, 4.4, 1.5), (9.0, 21, 4.8, 1.6)]):
        tree(ground, f"gate_tree_{i}", tx, tz, th, tc)
    box(ground, "milestone", 3.4, 0, 15.2, 3.9, 0.9, 15.7, "courtyard_stone")
    # Low stone well/curb left of the carriage
    box(ground, "yard_curb", -7.8, 0, 12.0, -5.4, 0.22, 13.4, "courtyard_stone")
    groups.append(ground)

    # Lu city wall, gate opening, tower & flags (inferred place)
    wall = BBGroup(name="place_lucheng_gate", origin=[0, 0, -6.8 * S], evidence_id="gate-place", evidence_status="inferred")
    # Wall body left / right of gate opening (opening x -2.4..2.4), z -8.4..-5.4
    box(wall, "wall_west", -24, 0, -8.4, -2.4, 8.2, -5.4, {"all": "rammed_earth", "up": "courtyard_stone"})
    box(wall, "wall_east", 2.4, 0, -8.4, 24, 8.2, -5.4, {"all": "rammed_earth", "up": "courtyard_stone"})
    box(wall, "wall_lintel", -2.4, 4.6, -8.4, 2.4, 8.2, -5.4, {"all": "rammed_earth", "up": "courtyard_stone"})
    box(wall, "wall_base_w", -24, 0, -8.6, -2.4, 1.1, -5.2, "courtyard_stone")
    box(wall, "wall_base_e", 2.4, 0, -8.6, 24, 1.1, -5.2, "courtyard_stone")
    # Gate jambs & open red doors
    box(wall, "jamb_w", -2.8, 0, -6.0, -2.4, 4.6, -5.2, "red_lacquer_wood")
    box(wall, "jamb_e", 2.4, 0, -6.0, 2.8, 4.6, -5.2, "red_lacquer_wood")
    box(wall, "door_leaf_w", -2.35, 0.05, -8.2, -1.95, 4.3, -6.4, "red_lacquer_wood")
    box(wall, "door_leaf_e", 1.95, 0.05, -8.2, 2.35, 4.3, -6.4, "red_lacquer_wood")
    for i, sx in enumerate([-9.5, -5.5, 5.5, 9.5]):
        # wall-top battlements
        box(wall, f"battlement_{i}", sx - 0.9, 8.2, -8.4, sx + 0.9, 9.1, -7.6, "rammed_earth")
    for i, sx in enumerate([-16.5, -13, 13, 16.5]):
        box(wall, f"battlement_far_{i}", sx - 0.9, 8.2, -8.4, sx + 0.9, 9.1, -7.6, "rammed_earth")
    # Gate tower (城楼) above the opening: terrace + red columns + double-eave roof
    box(wall, "tower_terrace", -8.0, 8.2, -10.4, 8.0, 8.9, -5.0, {"all": "rammed_earth", "up": "courtyard_stone"})
    for i, (tx, tz) in enumerate([(-7.2, -9.6), (-7.2, -5.8), (-2.6, -9.6), (-2.6, -5.8), (2.6, -9.6), (2.6, -5.8), (7.2, -9.6), (7.2, -5.8)]):
        box(wall, f"tower_col_{i}", tx - 0.22, 8.9, tz - 0.22, tx + 0.22, 12.2, tz + 0.22, "red_lacquer_wood")
    box(wall, "tower_hall_wall", -6.6, 8.9, -9.0, 6.6, 12.0, -6.4, "white_plaster")
    box(wall, "tower_door", -1.2, 8.9, -6.4, 1.2, 10.9, -6.25, "red_lacquer_wood")
    box(wall, "tower_roof_low", -8.8, 12.2, -10.8, 8.8, 12.85, -4.6, "dark_tile_roof")
    box(wall, "tower_roof_mid", -7.4, 12.85, -10.2, 7.4, 13.55, -5.2, "dark_tile_roof")
    box(wall, "tower_roof_high", -5.6, 13.55, -9.4, 5.6, 14.35, -6.0, "dark_tile_roof")
    box(wall, "tower_ridge", -6.0, 14.35, -8.0, 6.0, 14.75, -7.4, "dark_tile_roof")
    # Flag poles & banners on the wall (鲁 / 周 colors)
    for i, fx in enumerate([-11.5, 11.5]):
        box(wall, f"flag_pole_{i}", fx - 0.09, 8.2, -6.9, fx + 0.09, 13.6, -6.72, "aged_timber")
        box(wall, f"flag_banner_{i}", fx - 0.9, 11.2, -6.80, fx + 0.9, 13.3, -6.70, "red_lacquer_wood" if i == 0 else "woven_mat")
    # Stone bollards marking the road
    for i, (bx, bz) in enumerate([(-3.0, 2.5), (3.0, 2.5), (-3.0, 8.0), (3.0, 8.0)]):
        box(wall, f"road_bollard_{i}", bx - 0.2, 0, bz - 0.2, bx + 0.2, 0.85, bz + 0.2, "courtyard_stone")
    groups.append(wall)

    # Lu carriage & two horses (evidenced; reuses Week 8 builder)
    groups.append(B.make_carriage_two_horses_group(offset=(-5.0 * S, 0, 8.4 * S)))

    # Travel-kit check items
    groups.extend(make_pack_groups())

    # Characters: Confucius, servant boy (Nangong is first-person and never shown)
    conf, _ = B.make_character_group(
        "char_confucius", "robe_confucius_navy", "face_confucius", "hair_black_cap",
        tall_crown=True, offset=(1.5 * S, 0, 8.0 * S), yaw_deg=8.0,
        evidence_id="person:confucius", evidence_status="evidenced",
        front_tile="front_confucius", hem_tile="hem_confucius", trim_tile="trim_confucius",
    )
    serv, _ = B.make_character_group(
        "char_servant", "robe_servant_hemp", "face_servant", "hair_black_cap",
        tall_crown=False, scale_h=0.84, offset=(-1.5 * S, 0, 11.0 * S), yaw_deg=-38.0,
        evidence_id="person:servant", evidence_status="evidenced",
        front_tile="front_servant", hem_tile="hem_servant", trim_tile="trim_servant",
    )
    groups.extend([conf, serv])
    return groups


# --------------------------------------------------------------------------- #
# 2. Act 2 — 宋郑之野 (Song & Zheng wilds, overcast)
# --------------------------------------------------------------------------- #

def build_wilds_scene() -> list[BBGroup]:
    groups: list[BBGroup] = []

    ground = BBGroup(name="scene_wilds_ground", origin=[0, 0, 0])
    box(ground, "wilds_earth", -26, -0.4, -20, 26, 0, 20, "grass_earth")
    # Main road (north-south) & spurs to Song tree / Zheng school
    box(ground, "road_main", -1.4, 0, -18, 1.4, 0.06, 20, "rammed_earth")
    box(ground, "road_to_song", -9.5, 0, 7.2, -1.4, 0.055, 9.4, "rammed_earth")
    box(ground, "road_to_zheng", 1.4, 0, 0.0, 9.4, 0.055, 2.2, "rammed_earth")
    # Patchy grass mounds & rocks
    for i, (mx, mz, mw, md, mh) in enumerate([(-14, 14, 5, 3, 0.35), (12, 12, 6, 3, 0.3), (-17, -4, 4, 5, 0.4), (16, -6, 5, 4, 0.35), (13, -14, 4, 3, 0.3)]):
        box(ground, f"grass_mound_{i}", mx - mw / 2, 0, mz - md / 2, mx + mw / 2, mh, mz + md / 2, "cypress_foliage")
    for i, (rx, rz, rw) in enumerate([(4.2, 12.4, 0.7), (-4.6, 13.6, 0.5), (3.0, 5.2, 0.45), (-10.6, 12.6, 0.6), (11.2, -4.2, 0.8), (-6.2, -8.4, 0.55), (5.4, -8.2, 0.5)]):
        box(ground, f"rock_{i}", rx - rw / 2, 0, rz - rw / 2, rx + rw / 2, rw * 0.7, rz + rw / 2, "courtyard_stone")
    # Distant stepped hills along the north edge (conceptual backdrop)
    for i, (hx, hw, hh) in enumerate([(-19, 13, 3.4), (-8, 14, 4.2), (5, 15, 3.8), (19, 12, 3.2)]):
        tile = "cypress_foliage" if i % 2 else "rammed_earth"
        for j, (wf, hf, z0, z1) in enumerate([(1.0, 0.42, -25.6, -19.6), (0.72, 0.72, -25.0, -20.4), (0.44, 1.0, -24.4, -21.2)]):
            box(ground, f"hill_{i}_{j}", hx - hw * wf / 2, -0.4, z0, hx + hw * wf / 2, hh * hf, z1, tile)
    # Scattered trees (none blocking the three landmarks)
    for i, (tx, tz, th, tc) in enumerate([(-14.5, 4.0, 5.2, 2.0), (-16.5, 15.5, 4.6, 1.7), (15.5, 6.5, 5.6, 2.1), (17.5, -11.5, 4.8, 1.8), (-13.0, -9.0, 5.0, 1.9), (11.5, -15.5, 4.4, 1.6), (-5.6, 1.0, 4.4, 1.6), (-14.0, -15.0, 5.4, 2.0)]):
        tree(ground, f"wilds_tree_{i}", tx, tz, th, tc)
    groups.append(ground)

    # ---- Stop 1: 宋之野 · 社树 ------------------------------------------------
    song = BBGroup(name="place_wilds_song", origin=[-9.5 * S, 0, 8.4 * S], evidence_id="wilds-song", evidence_status="inferred")
    box(song, "song_altar_low", -11.4, 0, 7.5, -7.6, 0.35, 9.3, "courtyard_stone")
    box(song, "song_altar_top", -10.9, 0.35, 7.9, -8.1, 0.62, 8.9, "rammed_earth")
    box(song, "song_stele", -8.0, 0, 5.7, -7.35, 1.25, 6.15, "courtyard_stone")
    box(song, "song_stele_plaque", -7.97, 0.55, 5.68, -7.38, 1.0, 6.17, "bronze_gold_seal")
    box(song, "song_incense_bronze", -9.15, 0.62, 8.15, -8.65, 0.95, 8.65, "bronze_patina")
    # Great altar tree
    box(song, "song_trunk", -9.95, 0, 7.8, -9.05, 5.2, 8.7, "aged_timber")
    box(song, "song_branch_w", -11.2, 4.1, 8.0, -9.9, 4.6, 8.5, "aged_timber")
    box(song, "song_branch_e", -9.1, 4.3, 8.0, -7.8, 4.8, 8.5, "aged_timber")
    box(song, "song_crown_low", -12.2, 4.9, 5.8, -6.8, 7.1, 10.6, "cypress_foliage")
    box(song, "song_crown_mid", -11.4, 7.1, 6.4, -7.6, 8.7, 10.0, "cypress_foliage")
    box(song, "song_crown_high", -10.6, 8.7, 7.2, -8.4, 9.8, 9.2, "cypress_foliage")
    for i, (rx, rz, rh) in enumerate([(-11.6, 8.05, 1.7), (-11.6, 8.55, 2.3), (-10.2, 6.35, 1.4), (-7.6, 9.5, 2.0), (-7.4, 9.7, 1.5)]):
        box(song, f"song_votive_ribbon_{i}", rx - 0.03, 3.4, rz - 0.03, rx + 0.03, 3.4 + rh, rz + 0.03, "red_lacquer_wood")
    groups.append(song)

    # ---- Stop 2: 郑之野 · 乡校 -------------------------------------------------
    zheng = BBGroup(name="place_wilds_zheng", origin=[8.4 * S, 0, 1.0 * S], evidence_id="wilds-zheng", evidence_status="inferred")
    box(zheng, "school_terrace", 5.2, 0, -2.6, 11.6, 0.48, 4.6, {"all": "rammed_earth", "up": "courtyard_stone"})
    box(zheng, "school_step", 7.4, 0, 4.6, 9.4, 0.24, 5.3, "courtyard_stone")
    box(zheng, "school_back_wall", 5.8, 0.48, -2.2, 11.0, 3.6, -1.75, "white_plaster")
    box(zheng, "school_wall_w", 5.8, 0.48, -2.2, 6.25, 3.6, 4.0, "white_plaster")
    box(zheng, "school_wall_e", 10.55, 0.48, -2.2, 11.0, 3.6, 4.0, "white_plaster")
    for i, cx in enumerate([6.2, 8.4, 10.6]):
        box(zheng, f"school_col_{i}", cx - 0.17, 0.48, 3.8, cx + 0.17, 3.6, 4.14, "red_lacquer_wood")
    box(zheng, "school_lintel", 5.7, 3.25, 3.6, 11.1, 3.62, 4.3, "red_lacquer_wood")
    box(zheng, "school_roof_low", 5.0, 3.6, -2.9, 11.8, 4.22, 4.9, "dark_tile_roof")
    box(zheng, "school_roof_mid", 5.8, 4.22, -2.3, 11.0, 4.86, 4.3, "dark_tile_roof")
    box(zheng, "school_roof_high", 6.6, 4.86, -1.7, 10.2, 5.4, 3.7, "dark_tile_roof")
    box(zheng, "school_ridge", 6.5, 5.4, 0.55, 10.3, 5.72, 1.45, "dark_tile_roof")
    # Interior: low desks with slips and hanging scrolls visible from the front
    box(zheng, "school_desk_1", 7.0, 0.48, 0.2, 9.8, 0.86, 1.1, "black_lacquer_desk")
    box(zheng, "school_desk_1_slips", 7.5, 0.86, 0.45, 9.3, 0.92, 0.85, "bamboo_slips")
    box(zheng, "school_desk_2", 7.0, 0.48, -1.2, 9.8, 0.86, -0.3, "black_lacquer_desk")
    box(zheng, "school_pedestal", 8.0, 0.48, 2.3, 8.8, 0.95, 3.1, "bronze_patina")
    box(zheng, "school_court_bench", 6.0, 0.48, 2.0, 7.2, 0.86, 2.9, "aged_timber")
    box(zheng, "school_court_scroll", 6.25, 0.86, 2.15, 6.95, 0.92, 2.75, "bamboo_slips")
    # Reading stones / steles at the entry
    box(zheng, "school_notice_stone", 10.4, 0, 5.2, 11.0, 1.35, 5.6, "courtyard_stone")
    box(zheng, "school_notice_tablet", 10.46, 0.42, 5.18, 10.94, 1.15, 5.62, "bamboo_slips")
    groups.append(zheng)

    # ---- Stop 3: 野渡 · 残简 ---------------------------------------------------
    ford = BBGroup(name="place_wilds_ford", origin=[0.6 * S, 0, -12.0 * S], evidence_id="wilds-ford", evidence_status="invented")
    box(ford, "ford_stream", -26, -0.5, -17.2, 26, 0.02, -11.2, {"all": "water_blue", "up": "water_blue"})
    # south & north bank lips
    box(ford, "ford_bank_s", -26, 0, -11.66, 26, 0.18, -10.4, "rammed_earth")
    box(ford, "ford_bank_s2", -26, 0, -11.1, 26, 0.24, -10.8, "courtyard_stone")
    box(ford, "ford_bank_n", -26, 0, -18.4, 26, 0.2, -16.8, "rammed_earth")
    for i, (sx, sz, sw) in enumerate([(-9.5, -11.0, 1.2), (-6.2, -11.3, 0.8), (-3.4, -10.9, 0.9), (4.8, -11.0, 1.1), (8.2, -11.3, 0.8), (12.5, -11.0, 1.0)]):
        box(ford, f"bank_stone_{i}", sx - sw / 2, 0, sz - sw / 3, sx + sw / 2, 0.42, sz + sw / 3, "courtyard_stone")
    # wooden plank bridge across the stream
    for i in range(9):
        pz = -17.0 + i * 0.72
        box(ford, f"bridge_plank_{i}", 0.0, 0.32 + (0.0 if 2 <= i <= 6 else 0.03), pz, 2.6, 0.42, pz + 0.62, "aged_timber")
    for i, (px, pz) in enumerate([(0.15, -16.7), (2.45, -16.7), (0.15, -11.3), (2.45, -11.3)]):
        box(ford, f"bridge_post_{i}", px - 0.1, 0.0, pz - 0.1, px + 0.1, 0.98, pz + 0.1, "aged_timber")
    box(ford, "bridge_rail_l", 0.08, 0.82, -16.8, 0.2, 0.92, -11.2, "aged_timber")
    box(ford, "bridge_rail_r", 2.4, 0.82, -16.8, 2.52, 0.92, -11.2, "aged_timber")
    # broken bamboo slips half buried on the south bank (clickable separate node too)
    slips = BBGroup(name="obj_wilds_ford_slips", origin=[0.6 * S, 0, -9.6 * S], evidence_id="wilds-ford", evidence_status="invented")
    box(slips, "ford_slips_mud", -0.7, 0.0, 9.1, 1.9, 0.12, 10.2, "rammed_earth") if False else None
    # (absolute coords in BB units via helper below — group sits in world coords)
    def fbox(name: str, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, tile: str) -> None:
        box(slips, name, x0, y0, z0, x1, y1, z1, tile)
    fbox("slip_mud_patch", -0.9, 0.0, -10.1, 2.0, 0.10, -9.1, "rammed_earth")
    fbox("broken_slip_1", -0.35, 0.10, -9.75, 0.10, 0.15, -9.60, "bamboo_slips")
    fbox("broken_slip_2", 0.20, 0.10, -9.85, 0.95, 0.15, -9.68, "bamboo_slips")
    fbox("broken_slip_3", -0.10, 0.10, -9.42, 0.32, 0.15, -9.28, "bamboo_slips")
    fbox("broken_slip_4", 1.15, 0.10, -9.52, 1.75, 0.15, -9.36, "bamboo_slips")
    fbox("broken_slip_binding", 0.28, 0.10, -9.86, 0.38, 0.17, -9.66, "red_lacquer_wood")
    fbox("broken_slip_post", -1.15, 0.0, -9.85, -0.85, 0.95, -9.55, "aged_timber")
    groups.append(ford)
    groups.append(slips)

    # Companion: Confucius walking with Nangong
    conf, _ = B.make_character_group(
        "char_confucius", "robe_confucius_navy", "face_confucius", "hair_black_cap",
        tall_crown=True, offset=(2.6 * S, 0, 11.6 * S), yaw_deg=12.0,
        evidence_id="person:confucius", evidence_status="evidenced",
        front_tile="front_confucius", hem_tile="hem_confucius", trim_tile="trim_confucius",
    )
    groups.append(conf)
    return groups


# --------------------------------------------------------------------------- #
# 3. Acts 3 & 4 — Luoyi compound + ritual slips + 17×17 Go board
# --------------------------------------------------------------------------- #

def make_go_board_group(offset: tuple[float, float, float] = (4.6 * S, 0.0, 0.7 * S)) -> BBGroup:
    # Low floor board in real Go proportions so seated players match the board and reach every intersection by hand:
    #   grid 0.432 m square (19 lines, cell 0.024 m), board slab 0.54 m, board top 0.255 m, stone plinth 1.28 x 0.70 m
    #   (wide side strips at 0.22 m hold the captured-stone piles).
    # Heights (metres): stone plinth 0..0.22, lacquer collar 0.22..0.23, board slab 0.23..0.255,
    # grid lines 0.255..0.268, star inlays 0.268..0.274; 3D stones rest at 0.2755 (see web/app.js GO3D).
    ox, oy, oz = [v / S for v in offset]  # metres
    g = BBGroup(name="obj_go_board", origin=list(offset), evidence_id="go-style", evidence_status="inferred")
    box(g, "go_plinth", ox - 0.64, 0, oz - 0.35, ox + 0.64, 0.22, oz + 0.35, "courtyard_stone")
    box(g, "go_table_body", ox - 0.29, 0.22, oz - 0.29, ox + 0.29, 0.23, oz + 0.29, "red_lacquer_wood")
    box(g, "go_board_top", ox - 0.26, 0.23, oz - 0.26, ox + 0.26, 0.255, oz + 0.26, {"all": "aged_timber", "up": "black_lacquer_desk"})
    # 19 grid lines each way — thin bamboo inlays
    span = 0.432
    start_x = ox - span / 2
    start_z = oz - span / 2
    for i in range(19):
        px = start_x + span * i / 18.0
        pz = start_z + span * i / 18.0
        box(g, f"grid_v_{i:02d}", px - 0.0022, 0.255, start_z - 0.004, px + 0.0022, 0.268, start_z + span + 0.004, "bamboo_slips")
        box(g, f"grid_h_{i:02d}", start_x - 0.004, 0.255, pz - 0.0022, start_x + span + 0.004, 0.268, pz + 0.0022, "bamboo_slips")
    # Star points (nine hoshi on a 19×19 board: lines 4/10/16) — thin inlays flush with the grid
    for i, dz in enumerate((-0.144, 0.0, 0.144)):
        for j, dx in enumerate((-0.144, 0.0, 0.144)):
            box(g, f"go_star_{i}_{j}", ox + dx - 0.010, 0.268, oz + dz - 0.010, ox + dx + 0.010, 0.274, oz + dz + 0.010, "bronze_gold_seal")
    # Stone bowls on the ground beside each sitter's right hand:
    #   west (north-west of Lao Dan's mat) = white stones for Lao Dan;  east (south-east of Kong Qiu's mat) = black stones.
    for prefix, bx, bz, body_tile, top_tile, stone_tile in (
        ("go_bowl_white_west", ox - 0.54, oz - 1.04, "white_plaster", "courtyard_stone", "white_plaster"),
        ("go_bowl_black_east", ox + 0.57, oz + 0.75, "black_lacquer_desk", "bamboo_slips", "black_lacquer_desk"),
    ):
        box(g, f"{prefix}_body", bx - 0.06, 0.0, bz - 0.06, bx + 0.06, 0.10, bz + 0.06, {"all": body_tile, "up": top_tile})
        for k, (dx, dz) in enumerate(((-0.030, -0.018), (0.004, -0.006), (-0.012, 0.014))):
            box(g, f"{prefix}_stone_{k}", bx + dx - 0.013, 0.10, bz + dz - 0.013, bx + dx + 0.013, 0.122, bz + dz + 0.013, stone_tile)
    # Woven mats: north for Lao Dan (seat z = oz-0.70), south for Kong Qiu (seat z = oz+0.70), east for the visitor.
    # Inner mat edges sit 0.045 m outside the stone base, so robes never touch the table.
    box(g, "go_mat_north", ox - 0.44, 0, oz - 1.03, ox + 0.44, 0.06, oz - 0.39, "woven_mat")
    box(g, "go_mat_south", ox - 0.44, 0, oz + 0.39, ox + 0.44, 0.06, oz + 1.03, "woven_mat")
    box(g, "go_mat_east", ox + 0.82, 0, oz - 0.50, ox + 1.82, 0.06, oz + 0.50, "woven_mat")  # visitor's east mat (first-person)
    return g


def make_ritual_slip_group(key: str, index: int) -> BBGroup:
    """Four ritual-case bamboo slips standing on the lacquer desk inside the archive (周守藏室)."""
    # Desk: make_desk_and_mats_group(offset=(0, 0.75*S, -8.0*S)); top surface y = 0.75 + 9.5/16 = 1.34375 m
    xs = (-0.50, -0.17, 0.17, 0.50)
    x = xs[index]
    # Desk top surface y = 0.75 + 9.5/16 = 1.34375 m; place the slips in front of the open scroll
    y = 0.75 + 9.5 / 16.0 + 0.008
    z = -7.70
    g = BBGroup(name=f"obj_slip_{key}", origin=[x * S, y * S, z * S], evidence_id=f"archive-{key}", evidence_status="evidenced")
    box(g, f"slip_{key}_body", x - 0.085, y, z - 0.014, x + 0.085, y + 0.52, z + 0.014, "bamboo_slips")
    box(g, f"slip_{key}_band_top", x - 0.095, y + 0.43, z - 0.019, x + 0.095, y + 0.47, z + 0.019, "red_lacquer_wood")
    box(g, f"slip_{key}_band_bottom", x - 0.095, y + 0.07, z - 0.019, x + 0.095, y + 0.11, z + 0.019, "red_lacquer_wood")
    box(g, f"slip_{key}_stand", x - 0.13, y - 0.008, z - 0.055, x + 0.13, y + 0.022, z + 0.04, "black_lacquer_desk")
    return g


def build_luoyi_groups() -> list[BBGroup]:
    groups = list(B.build_full_compound_groups())
    groups.append(make_go_board_group())
    for i, key in enumerate(["eclipse", "masters", "shiyi", "boqin"]):
        groups.append(make_ritual_slip_group(key, i))
    return groups


# --------------------------------------------------------------------------- #
# 4. Act 5 — 洛邑河边 (Luoyi riverside, dusk/moonlit)
# --------------------------------------------------------------------------- #

def build_river_scene() -> list[BBGroup]:
    groups: list[BBGroup] = []

    # South bank is the clickable inferred place "river-bank" (everything you can walk on / touch)
    bank = BBGroup(name="place_river_bank", origin=[0, 0, -2.0 * S], evidence_id="river-bank", evidence_status="inferred")
    box(bank, "bank_earth", -26, -0.5, -5.6, 26, 0, 20, "grass_earth")
    box(bank, "bank_lip", -26, -0.9, -6.3, 26, 0.06, -5.4, "rammed_earth")
    box(bank, "bank_revetment", -26, 0, -5.7, 26, 0.16, -5.2, "courtyard_stone")
    box(bank, "bank_sand_path", -1.6, 0, 4.0, 1.6, 0.05, 20, "rammed_earth")
    box(bank, "bank_side_path_w", -8.5, 0, 5.6, -1.6, 0.045, 7.6, "rammed_earth")
    # Reeds along the waterline (thin green stalks)
    reed_x = [-13.5, -12.9, -12.3, -11.7, -10.4, -9.8, -8.8, -8.3, -7.1, -6.4, -5.9, 4.6, 5.2, 5.8, 6.4, 7.0, 7.9, 8.5, 9.4, 10.2, 11.5, 12.3, 13.0, 13.7, 14.6]
    for i, rx in enumerate(reed_x):
        rz = -5.35 - (i % 3) * 0.28
        rh = 0.75 + (i % 4) * 0.22
        box(bank, f"reed_{i}", rx - 0.045, 0.0, rz - 0.045, rx + 0.045, rh, rz + 0.045, "cypress_foliage" if i % 2 else "bamboo_slips")
        if i % 3 == 0:
            box(bank, f"reed_head_{i}", rx - 0.07, rh - 0.05, rz - 0.07, rx + 0.07, rh + 0.16, rz + 0.07, "woven_mat")
    # Willow trees on the bank
    for i, (tx, tz, th, tc) in enumerate([(-8.4, 1.8, 5.8, 2.3), (8.0, 2.4, 5.4, 2.1), (13.8, 8.0, 5.0, 1.9), (-14.2, 10.5, 5.2, 2.0), (-19.0, 4.0, 4.6, 1.7), (18.5, 11.5, 4.8, 1.8)]):
        tree(bank, f"river_willow_{i}", tx, tz, th, tc)
        # hanging willow strands
        for j, (dx, dz) in enumerate([(-tc * 0.85, 0.0), (tc * 0.85, 0.1), (0.1, tc * 0.85), (-0.1, -tc * 0.85)]):
            box(bank, f"river_willow_{i}_strand_{j}", tx + dx - 0.05, th * 0.42, tz + dz - 0.05, tx + dx + 0.05, th * 0.78, tz + dz + 0.05, "cypress_foliage")
    # Ferry boat (渡船) moored on the river
    boat_x, boat_z = -5.4, -8.2
    box(bank, "ferry_hull_bottom", boat_x - 2.3, -0.42, boat_z - 0.62, boat_x + 2.3, -0.02, boat_z + 0.62, "aged_timber")
    box(bank, "ferry_hull_strip_w", boat_x - 2.3, -0.02, boat_z + 0.40, boat_x + 2.3, 0.22, boat_z + 0.62, "red_lacquer_wood")
    box(bank, "ferry_hull_strip_e", boat_x - 2.3, -0.02, boat_z - 0.62, boat_x + 2.3, 0.22, boat_z - 0.40, "red_lacquer_wood")
    box(bank, "ferry_bow", boat_x + 2.25, -0.02, boat_z - 0.2, boat_x + 2.65, 0.30, boat_z + 0.2, "aged_timber")
    box(bank, "ferry_stern", boat_x - 2.65, -0.02, boat_z - 0.2, boat_x - 2.25, 0.30, boat_z + 0.2, "aged_timber")
    for i, (px, pz) in enumerate([(boat_x - 0.9, boat_z - 0.42), (boat_x - 0.9, boat_z + 0.42), (boat_x + 0.6, boat_z - 0.42), (boat_x + 0.6, boat_z + 0.42)]):
        box(bank, f"ferry_canopy_post_{i}", px - 0.05, 0.22, pz - 0.05, px + 0.05, 1.55, pz + 0.05, "aged_timber")
    box(bank, "ferry_canopy", boat_x - 1.15, 1.55, boat_z - 0.62, boat_x + 0.85, 1.72, boat_z + 0.62, "woven_mat")
    box(bank, "ferry_pole_rest", boat_x + 0.2, 0.24, boat_z + 0.48, boat_x + 2.7, 0.30, boat_z + 0.56, "aged_timber")
    # Low stone landing stage
    box(bank, "landing_stage", -7.0, -0.6, -7.2, -3.6, 0.06, -5.3, "courtyard_stone")
    # Distant tree line along the bank sides
    for i, (tx, tz) in enumerate([(-19.5, 15), (-16.5, 18), (17.5, 17), (20.0, 14), (-22.0, 8), (22.5, 6)]):
        tree(bank, f"river_far_tree_{i}", tx, tz, 5.0 + (i % 3) * 0.5, 2.0)
    groups.append(bank)

    # River water (static)
    water = BBGroup(name="scene_river_water", origin=[0, 0, -15 * S])
    box(water, "river_water_body", -34, -1.4, -28, 34, -0.08, -5.6, {"all": "water_blue", "up": "water_blue"})
    box(water, "river_shoal_1", -16, -0.08, -14.5, -10, -0.04, -9.5, "water_blue")
    box(water, "river_shoal_2", 7, -0.08, -17.0, 15, -0.04, -11.0, "water_blue")
    groups.append(water)

    # Far bank & Luoyi city-wall silhouette across the river
    far = BBGroup(name="scene_river_far", origin=[0, 0, -27 * S])
    box(far, "far_bank_ground", -34, -0.5, -44, 34, 0.4, -27.6, "grass_earth")
    box(far, "far_bank_lip", -34, -0.9, -28.4, 34, 0.3, -27.4, "rammed_earth")
    box(far, "far_wall_body", -26, 0.4, -36.0, 26, 7.2, -33.0, {"all": "rammed_earth", "up": "courtyard_stone"})
    for i in range(-6, 7):
        box(far, f"far_wall_merlon_{i}", i * 4.0 - 1.0, 7.2, -36.0, i * 4.0 + 1.0, 8.1, -35.2, "rammed_earth")
    for i, tx in enumerate([-14.0, 6.0]):
        box(far, f"far_tower_body_{i}", tx - 3.4, 7.2, -37.6, tx + 3.4, 10.4, -32.4, "red_lacquer_wood")
        box(far, f"far_tower_roof_low_{i}", tx - 4.4, 10.4, -38.4, tx + 4.4, 11.0, -31.6, "dark_tile_roof")
        box(far, f"far_tower_roof_high_{i}", tx - 3.0, 11.0, -37.6, tx + 3.0, 11.7, -32.4, "dark_tile_roof")
        box(far, f"far_tower_ridge_{i}", tx - 3.2, 11.7, -35.4, tx + 3.2, 12.1, -34.6, "dark_tile_roof")
    for i, (tx, tz) in enumerate([(-20, -30.5), (-17.5, -30.0), (16.5, -30.2), (20.5, -30.8), (23.0, -29.8)]):
        tree(far, f"far_bank_tree_{i}", tx, tz, 4.8 + (i % 2) * 0.6, 1.9)
    groups.append(far)

    # Three saying tablets on a low stone/lacquer table (interactive choice)
    sag = BBGroup(name="obj_river_sayings", origin=[0, 0, 4.8 * S], evidence_id="river-words", evidence_status="evidenced")
    box(sag, "sayings_table_base", -1.7, 0, 4.25, 1.7, 0.34, 5.35, "courtyard_stone")
    box(sag, "sayings_table_top", -1.85, 0.34, 4.15, 1.85, 0.46, 5.45, {"all": "red_lacquer_wood", "up": "black_lacquer_desk"})
    for i, sx in enumerate([-1.0, 0.0, 1.0]):
        box(sag, f"saying_tablet_{i}_body", sx - 0.19, 0.46, 4.78, sx + 0.19, 1.18, 4.82, "bamboo_slips")
        box(sag, f"saying_tablet_{i}_band_top", sx - 0.21, 1.08, 4.76, sx + 0.21, 1.13, 4.84, "bronze_gold_seal")
        box(sag, f"saying_tablet_{i}_band_low", sx - 0.21, 0.54, 4.76, sx + 0.21, 0.59, 4.84, "bronze_gold_seal")
        box(sag, f"saying_tablet_{i}_stand", sx - 0.26, 0.46, 4.68, sx + 0.26, 0.52, 4.92, "black_lacquer_desk")
    groups.append(sag)

    # Characters at the river: Confucius, Lao Dan, servant boy
    conf, _ = B.make_character_group(
        "char_confucius", "robe_confucius_navy", "face_confucius", "hair_black_cap",
        tall_crown=True, offset=(1.7 * S, 0, 7.7 * S), yaw_deg=4.0,
        evidence_id="person:confucius", evidence_status="evidenced",
        front_tile="front_confucius", hem_tile="hem_confucius", trim_tile="trim_confucius",
    )
    lao, _ = B.make_character_group(
        "char_laozi", "robe_laozi_ash", "face_laozi", "hair_white_bun",
        tall_crown=False, holding_scroll=True, offset=(-1.5 * S, 0, 7.5 * S), yaw_deg=-3.0,
        evidence_id="person:laozi", evidence_status="evidenced",
        front_tile="front_laozi", hem_tile="hem_laozi", trim_tile="trim_laozi",
    )
    serv, _ = B.make_character_group(
        "char_servant", "robe_servant_hemp", "face_servant", "hair_black_cap",
        tall_crown=False, scale_h=0.84, offset=(4.0 * S, 0, 10.6 * S), yaw_deg=-18.0,
        evidence_id="person:servant", evidence_status="evidenced",
        front_tile="front_servant", hem_tile="hem_servant", trim_tile="trim_servant",
    )
    groups.extend([conf, lao, serv])
    return groups


# --------------------------------------------------------------------------- #
# Build & export
# --------------------------------------------------------------------------- #

NODE_LABELS = {
    "gate_scene.glb": {"place_lucheng_gate": "鲁城门", "obj_lu_carriage": "一乘车两马", "char_servant": "竖子", "char_confucius": "孔丘"},
    "wilds_scene.glb": {"place_wilds_song": "社树", "place_wilds_zheng": "乡校", "place_wilds_ford": "野渡", "obj_wilds_ford_slips": "残简", "char_confucius": "孔丘"},
    "luoyi_five_scenes.glb": {"place_archive_hall": "守藏室", "obj_go_board": "十七道棋枰", "obj_slip_eclipse": "礼案·日食"},
    "river_scene.glb": {"place_river_bank": "洛邑河边", "obj_river_sayings": "赠言三简", "char_laozi": "老聃", "char_confucius": "孔丘"},
}


def main() -> int:
    atlas_img, atlas_b64 = B.build_pixel_atlas()
    B.ART_3D_DIR.mkdir(parents=True, exist_ok=True)
    atlas_img.save(B.ART_3D_DIR / "luoyi_pixel_atlas.png")
    GLB_DIR.mkdir(parents=True, exist_ok=True)

    # ---- native Blockbench files -------------------------------------------
    gate_groups = build_gate_scene()
    save_bbmodel("gate_scene.bbmodel", "lucheng_gate_scene", gate_groups, atlas_b64)

    wilds_groups = build_wilds_scene()
    save_bbmodel("wilds_scene.bbmodel", "songzheng_wilds_scene", wilds_groups, atlas_b64)

    luoyi_groups = build_luoyi_groups()
    save_bbmodel("luoyi_five_scenes.bbmodel", "luoyi_five_scenes", luoyi_groups, atlas_b64)

    river_groups = build_river_scene()
    save_bbmodel("river_scene.bbmodel", "luoyi_river_scene", river_groups, atlas_b64)

    # standalone editable prop models
    save_bbmodel("go_board.bbmodel", "go_board_19x19", [make_go_board_group(offset=(0.0, 0.0, 0.0))], atlas_b64)
    save_bbmodel(
        "ritual_slips.bbmodel",
        "four_ritual_case_slips",
        [make_ritual_slip_group(k, i) for i, k in enumerate(["eclipse", "masters", "shiyi", "boqin"])],
        atlas_b64,
    )
    save_bbmodel("travel_items.bbmodel", "travel_kit_items", make_pack_groups(), atlas_b64)

    # ---- export each act GLB & node map -------------------------------------
    all_meta: dict[str, Any] = {}
    for fname, model_id, groups in [
        ("gate_scene.glb", "lucheng_gate_scene", gate_groups),
        ("wilds_scene.glb", "songzheng_wilds_scene", wilds_groups),
        ("luoyi_five_scenes.glb", "luoyi_five_scenes", luoyi_groups),
        ("river_scene.glb", "luoyi_river_scene", river_groups),
    ]:
        meta = B.export_compound_to_glb(groups, atlas_img, GLB_DIR / fname)
        meta["scene"] = fname.replace("_scene.glb", "").replace(".glb", "")
        meta["node_labels"] = NODE_LABELS.get(fname, {})
        (GLB_DIR / fname.replace(".glb", "_nodes.json")).write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        all_meta[fname] = meta
        print(f"[glb] {fname}: {meta['glb_bytes'] // 1024} KB, {len(meta['nodes'])} nodes")

    (GLB_DIR / "scene_nodes_five.json").write_text(
        json.dumps(all_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[bbmodel] saved {len(list(B.BB_DIR.glob('*.bbmodel')))} native Blockbench files in {B.BB_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
