#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate native Blockbench (.bbmodel) Minecraft/voxel-style Eastern Zhou assets
AND export them directly to standard glTF Binary (.glb) for the Three.js simulation
and Blender 5.4 Cycles rendering.

Run from this project's root (`projects/Final Project`, a copy extended from Week 8):

    python -X utf8 code/build_blockbench.py

Outputs:
  1. Native Blockbench project files (double-click to open in Desktop Blockbench 5.x):
     - research/outputs/3d/blockbench/confucius.bbmodel
     - research/outputs/3d/blockbench/laozi.bbmodel
     - research/outputs/3d/blockbench/nangong_jingshu.bbmodel
     - research/outputs/3d/blockbench/servant_boy.bbmodel
     - research/outputs/3d/blockbench/carriage_two_horses.bbmodel
     - research/outputs/3d/blockbench/golden_man.bbmodel
     - research/outputs/3d/blockbench/yiqi_vessel.bbmodel
     - research/outputs/3d/blockbench/bamboo_archive_rack.bbmodel
     - research/outputs/3d/blockbench/luoyi_ask_rites_scene.bbmodel  (full compound)
  2. Crisp pixel-art atlas PNG:
     - artifacts/3d/luoyi_pixel_atlas.png
  3. Standard glTF 2.0 binary exported directly from the .bbmodel hierarchy
     (preserving node names & evidence metadata for Three.js animation and Blender):
     - research/outputs/3d/luoyi_scene.glb
"""

from __future__ import annotations

import base64
import io
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

ROOT = Path(__file__).resolve().parents[1]
BB_DIR = ROOT / "research" / "outputs" / "3d" / "blockbench"
GLB_OUT_DIR = ROOT / "research" / "outputs" / "3d"
ART_3D_DIR = ROOT / "artifacts" / "3d"

# 16 Blockbench units = 1.0 metre in Three.js / Blender
BB_SCALE = 16.0
ATLAS_SIZE = 256  # 16x16 grid of 16x16 pixel tiles


# --------------------------------------------------------------------------- #
# 1. Pixel-art texture atlas (16x16 tiles, Minecraft / Blockbench aesthetic)
# --------------------------------------------------------------------------- #

TILE_MAP: dict[str, tuple[int, int]] = {
    "rammed_earth": (0, 0),
    "courtyard_stone": (1, 0),
    "grass_earth": (2, 0),
    "dark_tile_roof": (3, 0),
    "red_lacquer_wood": (4, 0),
    "aged_timber": (5, 0),
    "white_plaster": (6, 0),
    "bamboo_slips": (7, 0),
    "black_lacquer_desk": (8, 0),
    "woven_mat": (9, 0),
    "bronze_patina": (10, 0),
    "bronze_gold_seal": (11, 0),
    "Bronze_inscription": (12, 0),
    "water_blue": (13, 0),
    "cypress_foliage": (14, 0),
    "cypress_bark": (15, 0),
    # Row 1: Character robes, faces, murals, horse
    "robe_confucius_navy": (0, 1),
    "robe_laozi_ash": (1, 1),
    "robe_nangong_teal": (2, 1),
    "robe_servant_hemp": (3, 1),
    "skin_warm": (4, 1),
    "face_confucius": (5, 1),
    "face_laozi": (6, 1),
    "face_nangong": (7, 1),
    "face_servant": (8, 1),
    "hair_black_cap": (9, 1),
    "hair_white_bun": (10, 1),
    "horse_coat_bay": (11, 1),
    "wheel_wood": (12, 1),
    "mural_yaoshun": (13, 1),
    "mural_zhougong": (14, 1),
    "mural_jiezhou": (15, 1),
    # Row 2: Eastern Zhou 交领右衽 crossed-collar fronts, flared Shenyi hems & woven trims
    "front_confucius": (0, 2),
    "front_laozi": (1, 2),
    "front_nangong": (2, 2),
    "front_servant": (3, 2),
    "hem_confucius": (4, 2),
    "hem_laozi": (5, 2),
    "hem_nangong": (6, 2),
    "hem_servant": (7, 2),
    "trim_confucius": (8, 2),
    "trim_laozi": (9, 2),
    "trim_nangong": (10, 2),
    "trim_servant": (11, 2),
}


def _fill_noise_tile(
    draw: ImageDraw.ImageDraw,
    gx: int,
    gy: int,
    base_rgb: tuple[int, int, int],
    rng: np.random.Generator,
    variance: int = 10,
    stripe: str | None = None,
) -> None:
    x0, y0 = gx * 16, gy * 16
    for py in range(16):
        for px in range(16):
            delta = int(rng.integers(-variance, variance + 1))
            r = max(0, min(255, base_rgb[0] + delta))
            g = max(0, min(255, base_rgb[1] + delta))
            b = max(0, min(255, base_rgb[2] + delta))
            if stripe == "horizontal" and py % 4 == 0:
                r, g, b = max(0, r - 18), max(0, g - 16), max(0, b - 14)
            elif stripe == "vertical_bamboo" and px % 3 == 0:
                r, g, b = max(0, r - 28), max(0, g - 24), max(0, b - 18)
            elif stripe == "roof_tile" and (px % 4 == 0 or py % 5 == 0):
                r, g, b = max(0, r - 16), max(0, g - 16), max(0, b - 16)
            elif stripe == "stone_grid" and (px in (0, 15) or py in (0, 15)):
                r, g, b = max(0, r - 22), max(0, g - 22), max(0, b - 22)
            draw.point((x0 + px, y0 + py), fill=(r, g, b, 255))


def _paint_face(
    draw: ImageDraw.ImageDraw,
    gx: int,
    gy: int,
    skin: tuple[int, int, int],
    beard_color: tuple[int, int, int] | None,
    long_white_brows: bool = False,
) -> None:
    x0, y0 = gx * 16, gy * 16
    draw.rectangle([x0, y0, x0 + 15, y0 + 15], fill=(*skin, 255))
    # Hairline top
    top_col = (225, 225, 220, 255) if long_white_brows else (42, 36, 32, 255)
    draw.rectangle([x0, y0, x0 + 15, y0 + 2], fill=top_col)
    # Brows
    if long_white_brows:
        draw.rectangle([x0 + 2, y0 + 4, x0 + 6, y0 + 5], fill=(242, 240, 234, 255))
        draw.rectangle([x0 + 9, y0 + 4, x0 + 13, y0 + 5], fill=(242, 240, 234, 255))
    else:
        draw.rectangle([x0 + 3, y0 + 5, x0 + 6, y0 + 5], fill=(48, 38, 30, 255))
        draw.rectangle([x0 + 9, y0 + 5, x0 + 12, y0 + 5], fill=(48, 38, 30, 255))
    # Eyes
    draw.rectangle([x0 + 4, y0 + 7, x0 + 5, y0 + 8], fill=(32, 26, 22, 255))
    draw.rectangle([x0 + 10, y0 + 7, x0 + 11, y0 + 8], fill=(32, 26, 22, 255))
    # Mouth / Beard
    if beard_color:
        draw.rectangle([x0 + 5, y0 + 11, x0 + 10, y0 + 15], fill=(*beard_color, 255))
        draw.rectangle([x0 + 6, y0 + 11, x0 + 9, y0 + 12], fill=(155, 96, 82, 255))
    else:
        draw.rectangle([x0 + 6, y0 + 12, x0 + 9, y0 + 12], fill=(155, 96, 82, 255))


def _draw_thick_pixel_line(draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, color: tuple[int, int, int, int], gx: int, gy: int, width: int = 2) -> None:
    bx, by = gx * 16, gy * 16
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
    if steps <= 0:
        return
    lo = -(width // 2)
    hi = width - (width // 2)
    for i in range(int(steps) + 1):
        t = i / steps
        px = round(x0 + (x1 - x0) * t)
        py = round(y0 + (y1 - y0) * t)
        for dx in range(lo, hi):
            for dy in range(lo, hi):
                qx, qy = px + dx, py + dy
                if 0 <= qx <= 15 and 0 <= qy <= 15:
                    draw.point((bx + qx, by + qy), fill=color)


def _paint_cross_collar_front(
    draw: ImageDraw.ImageDraw,
    gx: int,
    gy: int,
    base_rgb: tuple[int, int, int],
    trim_rgb: tuple[int, int, int],
    edge_rgb: tuple[int, int, int],
    rng: np.random.Generator,
) -> None:
    """Paint an Eastern Zhou Shenyi front torso tile with 交领右衽.

    Front view (viewer's left = wearer's right):
      - Wearer's right lapel descends from viewer's top-left to chest centre;
      - Wearer's left lapel starts at viewer's top-right neck and sweeps diagonally
        down to the wearer's right waist (viewer's bottom-left), folded ON TOP (右衽).
    """
    _fill_noise_tile(draw, gx, gy, base_rgb, rng, variance=6)
    trim = (*trim_rgb, 255)
    trim_dark = tuple(max(0, c - 24) for c in trim_rgb) + (255,)
    edge = (*edge_rgb, 255)

    # Inner lapel (wearer's right panel, viewer top-left -> chest centre, tucked underneath)
    _draw_thick_pixel_line(draw, 3, 0, 4, 2, edge, gx, gy, width=4)
    _draw_thick_pixel_line(draw, 4, 2, 8, 6, edge, gx, gy, width=4)
    _draw_thick_pixel_line(draw, 3, 0, 4, 2, trim_dark, gx, gy, width=2)
    _draw_thick_pixel_line(draw, 4, 2, 8, 6, trim_dark, gx, gy, width=2)

    # Outer lapel (wearer's left panel) lying on top, sweeping from viewer's top-right to bottom-left
    pts = [(13, 0), (12, 2), (10, 4), (8, 6), (6, 8), (5, 10), (4, 12), (2, 15)]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        _draw_thick_pixel_line(draw, a, b, c, d, edge, gx, gy, width=4)
    for (a, b), (c, d) in zip(pts, pts[1:]):
        _draw_thick_pixel_line(draw, a, b, c, d, trim, gx, gy, width=2)
    # Subtle collar shadow crease & waist tie hint
    _draw_thick_pixel_line(draw, 12, 4, 7, 9, trim_dark, gx, gy, width=1)
    x0, y0 = gx * 16, gy * 16
    draw.rectangle([x0 + 1, y0 + 14, x0 + 4, y0 + 15], fill=trim_dark)


def _paint_hem_tile(
    draw: ImageDraw.ImageDraw,
    gx: int,
    gy: int,
    base_rgb: tuple[int, int, int],
    trim_rgb: tuple[int, int, int],
    edge_rgb: tuple[int, int, int],
    rng: np.random.Generator,
) -> None:
    """Painter for flared Shenyi lower hem: vertical pleats + contrasting wide border (深衣下摆缘边)."""
    _fill_noise_tile(draw, gx, gy, base_rgb, rng, variance=6)
    x0, y0 = gx * 16, gy * 16
    trim = (*trim_rgb, 255)
    trim_dark = tuple(max(0, c - 26) for c in trim_rgb) + (255,)
    edge = (*edge_rgb, 255)
    for px in range(16):
        if px % 5 == 1:
            dark = (max(0, base_rgb[0] - 14), max(0, base_rgb[1] - 14), max(0, base_rgb[2] - 14), 255)
            draw.line([(x0 + px, y0), (x0 + px, y0 + 10)], fill=dark, width=1)
    draw.rectangle([x0, y0 + 11, x0 + 15, y0 + 11], fill=edge)
    draw.rectangle([x0, y0 + 12, x0 + 15, y0 + 15], fill=trim)
    for px in range(1, 16, 4):
        draw.rectangle([x0 + px, y0 + 13, x0 + px + 1, y0 + 14], fill=trim_dark)


def _paint_trim_tile(draw: ImageDraw.ImageDraw, gx: int, gy: int, trim_rgb: tuple[int, int, int], rng: np.random.Generator) -> None:
    _fill_noise_tile(draw, gx, gy, trim_rgb, rng, variance=4)
    x0, y0 = gx * 16, gy * 16
    dark = tuple(max(0, c - 24) for c in trim_rgb) + (255,)
    for py in range(2, 16, 4):
        draw.line([(x0, y0 + py), (x0 + 15, y0 + py)], fill=dark, width=1)


def build_pixel_atlas() -> tuple[Image.Image, str]:
    rng = np.random.default_rng(518)
    img = Image.new("RGBA", (ATLAS_SIZE, ATLAS_SIZE), (220, 214, 200, 255))
    d = ImageDraw.Draw(img)

    # Row 0: Architectural & object materials
    _fill_noise_tile(d, 0, 0, (186, 152, 108), rng, 10, stripe="horizontal")       # rammed_earth
    _fill_noise_tile(d, 1, 0, (164, 160, 152), rng, 9, stripe="stone_grid")        # courtyard_stone
    _fill_noise_tile(d, 2, 0, (124, 140, 88), rng, 12)                             # grass_earth
    _fill_noise_tile(d, 3, 0, (68, 72, 78), rng, 8, stripe="roof_tile")            # dark_tile_roof
    _fill_noise_tile(d, 4, 0, (148, 48, 38), rng, 7)                               # red_lacquer_wood
    _fill_noise_tile(d, 5, 0, (126, 92, 58), rng, 9)                               # aged_timber
    _fill_noise_tile(d, 6, 0, (232, 224, 206), rng, 6)                             # white_plaster
    _fill_noise_tile(d, 7, 0, (206, 174, 112), rng, 8, stripe="vertical_bamboo")   # bamboo_slips
    # Add red binding cords across bamboo slips
    d.rectangle([7 * 16, 4, 7 * 16 + 15, 5], fill=(152, 46, 36, 255))
    d.rectangle([7 * 16, 11, 7 * 16 + 15, 12], fill=(152, 46, 36, 255))

    _fill_noise_tile(d, 8, 0, (44, 38, 36), rng, 5)                                # black_lacquer_desk
    d.rectangle([8 * 16 + 1, 1, 8 * 16 + 14, 2], fill=(164, 52, 40, 255))
    _fill_noise_tile(d, 9, 0, (198, 178, 124), rng, 7, stripe="horizontal")        # woven_mat
    _fill_noise_tile(d, 10, 0, (92, 124, 102), rng, 9)                             # bronze_patina

    # Triple-sealed mouth bronze face tile (11, 0)
    _fill_noise_tile(d, 11, 0, (106, 132, 106), rng, 6)
    x0 = 11 * 16
    d.rectangle([x0 + 4, 5, x0 + 5, 6], fill=(42, 56, 44, 255))
    d.rectangle([x0 + 10, 5, x0 + 11, 6], fill=(42, 56, 44, 255))
    # Three golden/copper horizontal seals across mouth ("三缄其口")
    for sy in (10, 12, 14):
        d.rectangle([x0 + 3, sy, x0 + 12, sy], fill=(214, 172, 74, 255))

    # Bronze back inscription tile (12, 0)
    _fill_noise_tile(d, 12, 0, (82, 112, 92), rng, 5)
    x0 = 12 * 16
    for col_x in (3, 6, 9, 12):
        for row_y in range(2, 14, 2):
            d.point((x0 + col_x, row_y), fill=(212, 184, 104, 255))

    _fill_noise_tile(d, 13, 0, (74, 138, 176), rng, 10)                            # water_blue
    _fill_noise_tile(d, 14, 0, (58, 98, 62), rng, 12)                              # cypress_foliage
    _fill_noise_tile(d, 15, 0, (98, 76, 56), rng, 9, stripe="vertical_bamboo")     # cypress_bark

    # Row 1: Character robes & faces
    _fill_noise_tile(d, 0, 1, (72, 110, 158), rng, 6)                             # robe_confucius_indigo (bright for visibility)
    _fill_noise_tile(d, 1, 1, (132, 128, 118), rng, 6)                             # robe_laozi_ash
    _fill_noise_tile(d, 2, 1, (64, 112, 104), rng, 6)                              # robe_nangong_teal
    _fill_noise_tile(d, 3, 1, (158, 138, 106), rng, 8)                             # robe_servant_hemp
    _fill_noise_tile(d, 4, 1, (226, 190, 154), rng, 4)                             # skin_warm

    _paint_face(d, 5, 1, (224, 188, 150), beard_color=(46, 40, 36), long_white_brows=False)   # Confucius (34 yrs)
    _paint_face(d, 6, 1, (218, 184, 150), beard_color=(236, 234, 226), long_white_brows=True) # Lao Dan (elder archivist)
    _paint_face(d, 7, 1, (228, 194, 158), beard_color=None, long_white_brows=False)           # Nangong Jingshu (young noble)
    _paint_face(d, 8, 1, (220, 182, 144), beard_color=None, long_white_brows=False)           # Servant boy

    _fill_noise_tile(d, 9, 1, (38, 36, 38), rng, 4)                                # hair_black_cap
    _fill_noise_tile(d, 10, 1, (228, 226, 218), rng, 5)                            # hair_white_bun
    _fill_noise_tile(d, 11, 1, (132, 78, 46), rng, 8)                              # horse_coat_bay
    _fill_noise_tile(d, 12, 1, (112, 72, 42), rng, 7, stripe="stone_grid")         # wheel_wood

    # Three Mingtang mural tiles (13,1), (14,1), (15,1)
    # 13,1: Yao & Shun benevolent rulers (ochre + vermilion)
    _fill_noise_tile(d, 13, 1, (228, 216, 192), rng, 4)
    mx, my = 13 * 16, 16
    d.rectangle([mx + 1, my + 1, mx + 14, my + 14], outline=(156, 52, 38, 255))
    d.rectangle([mx + 4, my + 4, mx + 6, my + 12], fill=(58, 78, 106, 255))
    d.rectangle([mx + 9, my + 4, mx + 11, my + 12], fill=(166, 98, 46, 255))

    # 14,1: Duke of Zhou holding young King Cheng in front of Axe-Screen (斧扆)
    _fill_noise_tile(d, 14, 1, (228, 216, 192), rng, 4)
    mx, my = 14 * 16, 16
    d.rectangle([mx + 2, my + 2, mx + 13, my + 12], fill=(158, 46, 36, 255))       # Red axe-screen
    d.rectangle([mx + 5, my + 5, mx + 7, my + 13], fill=(46, 58, 86, 255))         # Zhou Gong
    d.rectangle([mx + 8, my + 7, mx + 10, my + 13], fill=(208, 164, 68, 255))      # Young King Cheng

    # 15,1: Jie & Zhou cautionary warning (dark charcoal & crimson)
    _fill_noise_tile(d, 15, 1, (222, 208, 186), rng, 4)
    mx, my = 15 * 16, 16
    d.rectangle([mx + 1, my + 1, mx + 14, my + 14], outline=(76, 38, 36, 255))
    d.line([mx + 3, my + 12, mx + 12, my + 4], fill=(138, 38, 32, 255), width=2)

    # Row 2: Eastern Zhou Shenyi crossed-collar right-lapel fronts, flared hems & woven trims
    cloth_specs = [
        ("confucius", (72, 110, 158), (228, 206, 146), (150, 120, 66)),
        ("laozi",     (132, 128, 118), (230, 224, 208), (146, 138, 124)),
        ("nangong",   (64, 112, 104), (224, 214, 186), (116, 136, 108)),
        ("servant",   (158, 138, 106), (208, 194, 160), (124, 106, 76)),
    ]
    for idx, (_who, base_rgb, trim_rgb, edge_rgb) in enumerate(cloth_specs):
        _paint_cross_collar_front(d, idx, 2, base_rgb, trim_rgb, edge_rgb, rng)      # front_* at (0..3, 2)
        _paint_hem_tile(d, 4 + idx, 2, base_rgb, trim_rgb, edge_rgb, rng)            # hem_*   at (4..7, 2)
        _paint_trim_tile(d, 8 + idx, 2, trim_rgb, rng)                                # trim_*  at (8..11, 2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return img, b64


def tile_uv_rect(tile_name: str) -> list[float]:
    gx, gy = TILE_MAP[tile_name]
    # Inset by 0.25 px to prevent UV seam bleeding at grazing angles
    return [gx * 16 + 0.25, gy * 16 + 0.25, (gx + 1) * 16 - 0.25, (gy + 1) * 16 - 0.25]


# --------------------------------------------------------------------------- #
# 2. Blockbench (.bbmodel) data structures
# --------------------------------------------------------------------------- #

@dataclass
class BBCube:
    name: str
    from_pos: list[float]
    to_pos: list[float]
    tiles: dict[str, str]  # default or per-face ("north","south","east","west","up","down")
    origin: list[float] | None = None
    rotation: list[float] | None = None
    uid: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_bb_dict(self) -> dict[str, Any]:
        default_tile = self.tiles.get("all", "aged_timber")
        faces = {}
        for f in ("north", "east", "south", "west", "up", "down"):
            tname = self.tiles.get(f, default_tile)
            faces[f] = {"uv": tile_uv_rect(tname), "texture": 0}
        d: dict[str, Any] = {
            "name": self.name,
            "box_uv": False,
            "rescale": False,
            "locked": False,
            "from": self.from_pos,
            "to": self.to_pos,
            "autouv": 0,
            "color": 0,
            "origin": self.origin or [
                (self.from_pos[0] + self.to_pos[0]) * 0.5,
                self.from_pos[1],
                (self.from_pos[2] + self.to_pos[2]) * 0.5,
            ],
            "faces": faces,
            "type": "cube",
            "uuid": self.uid,
        }
        if self.rotation:
            d["rotation"] = self.rotation
        return d


@dataclass
class BBGroup:
    name: str
    origin: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    rotation: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    cubes: list[BBCube] = field(default_factory=list)
    children: list["BBGroup"] = field(default_factory=list)
    uid: str = field(default_factory=lambda: str(uuid.uuid4()))
    evidence_id: str = ""
    evidence_status: str = ""

    def collect_elements(self, out: list[BBCube]) -> dict[str, Any]:
        outliner_children: list[Any] = []
        for c in self.cubes:
            out.append(c)
            outliner_children.append(c.uid)
        for ch in self.children:
            outliner_children.append(ch.collect_elements(out))
        return {
            "name": self.name,
            "origin": self.origin,
            "rotation": self.rotation,
            "color": 0,
            "uuid": self.uid,
            "export": True,
            "mirror_uv": False,
            "isOpen": True,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "children": outliner_children,
        }


def save_bbmodel(
    filename: str,
    model_id: str,
    root_groups: list[BBGroup],
    atlas_b64: str,
    animations: list[dict[str, Any]] | None = None,
) -> Path:
    BB_DIR.mkdir(parents=True, exist_ok=True)
    all_cubes: list[BBCube] = []
    outliner = [g.collect_elements(all_cubes) for g in root_groups]

    bb_json: dict[str, Any] = {
        "meta": {
            "format_version": "4.10",
            "model_format": "free",
            "box_uv": False,
        },
        "name": model_id,
        "model_identifier": model_id,
        "visible_box": [2, 2, 0],
        "variable_placeholders": "",
        "resolution": {"width": ATLAS_SIZE, "height": ATLAS_SIZE},
        "elements": [c.to_bb_dict() for c in all_cubes],
        "outliner": outliner,
        "textures": [
            {
                "path": "",
                "name": "luoyi_pixel_atlas.png",
                "folder": "",
                "namespace": "",
                "id": "0",
                "particle": False,
                "render_mode": "default",
                "render_sides": "auto",
                "frame_time": 1,
                "frame_order_type": "loop",
                "frame_interpolate": False,
                "visible": True,
                "mode": "bitmap",
                "saved": True,
                "uuid": str(uuid.uuid4()),
                "source": atlas_b64,
            }
        ],
    }
    if animations:
        bb_json["animations"] = animations

    dest = BB_DIR / filename
    dest.write_text(json.dumps(bb_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest


# --------------------------------------------------------------------------- #
# 3. Asset Builders (Characters, Objects, Eastern Zhou Architecture)
# --------------------------------------------------------------------------- #

def make_character_group(
    group_name: str,
    robe_tile: str,
    face_tile: str,
    cap_tile: str,
    tall_crown: bool = True,
    holding_scroll: bool = False,
    scale_h: float = 1.0,
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    evidence_id: str = "",
    evidence_status: str = "evidenced",
    front_tile: str | None = None,
    hem_tile: str | None = None,
    trim_tile: str | None = None,
) -> tuple[BBGroup, list[dict[str, Any]]]:
    """Build an articulated Eastern Zhou Shenyi figure (深衣: 交领右衽、宽袖、大带、下摆缘边) in BB units (16 = 1m)."""
    ox, oy, oz = offset
    h = scale_h
    front = front_tile or robe_tile
    hem = hem_tile or robe_tile
    trim = trim_tile or "woven_mat"

    root = BBGroup(
        name=group_name,
        origin=[ox, oy, oz],
        rotation=[0.0, yaw_deg, 0.0],
        evidence_id=evidence_id,
        evidence_status=evidence_status,
    )

    # Lower body: shenyi skirt (pivots at waist so it sways while walking) with flared hem + hanging sash end (垂绅)
    legs = BBGroup(name=f"{group_name}_legs", origin=[ox, oy + 11 * h, oz])
    legs.cubes.append(
        BBCube(
            "skirt_upper",
            [ox - 4.5 * h, oy + 5.2 * h, oz - 2.8 * h],
            [ox + 4.5 * h, oy + 11.4 * h, oz + 2.8 * h],
            {"all": robe_tile},
        )
    )
    legs.cubes.append(
        BBCube(
            "skirt_hem_flared",
            [ox - 5.1 * h, oy + 0.0, oz - 3.35 * h],
            [ox + 5.1 * h, oy + 5.6 * h, oz + 3.35 * h],
            {"all": hem},
        )
    )
    # Hanging front sash strip (大带垂绅) from waist down over the skirt
    legs.cubes.append(
        BBCube(
            "hanging_sash",
            [ox - 0.85 * h, oy + 6.6 * h, oz + 3.05 * h],
            [ox + 0.85 * h, oy + 14.2 * h, oz + 3.42 * h],
            {"all": trim},
        )
    )

    # Torso: crossed-collar right-lapel front (交领右衽) + woven sash belt + neck collar band (领缘)
    torso = BBGroup(name=f"{group_name}_torso", origin=[ox, oy + 11 * h, oz])
    torso.cubes.append(
        BBCube(
            "shenyi_torso",
            [ox - 4.5 * h, oy + 11 * h, oz - 2.8 * h],
            [ox + 4.5 * h, oy + 23 * h, oz + 2.8 * h],
            {"all": robe_tile, "south": front},
        )
    )
    torso.cubes.append(
        BBCube(
            "sash_belt",
            [ox - 4.76 * h, oy + 13.4 * h, oz - 3.05 * h],
            [ox + 4.76 * h, oy + 15.5 * h, oz + 3.05 * h],
            {"all": trim},
        )
    )
    torso.cubes.append(
        BBCube(
            "neck_collar_band",
            [ox - 4.78 * h, oy + 22.1 * h, oz - 3.08 * h],
            [ox + 4.78 * h, oy + 23.15 * h, oz + 3.08 * h],
            {"all": trim},
        )
    )

    # Head + Zhou cap/topknot (front faces +Z in glTF/Three.js, "south" in Blockbench)
    head = BBGroup(name=f"{group_name}_head", origin=[ox, oy + 23 * h, oz])
    head.cubes.append(
        BBCube(
            "head_cube",
            [ox - 4.0 * h, oy + 23 * h, oz - 4.0 * h],
            [ox + 4.0 * h, oy + 31 * h, oz + 4.0 * h],
            {
                "all": "skin_warm",
                "south": face_tile,
                "up": cap_tile,
                "north": cap_tile,
            },
        )
    )
    if tall_crown:
        # Zhangfu / Eastern Zhou formal cap (章甫/委貌) with lateral hairpin (簪)
        head.cubes.append(
            BBCube(
                "crown_base",
                [ox - 4.3 * h, oy + 30.4 * h, oz - 4.3 * h],
                [ox + 4.3 * h, oy + 32.4 * h, oz + 4.3 * h],
                {"all": cap_tile},
            )
        )
        head.cubes.append(
            BBCube(
                "crown_top",
                [ox - 2.5 * h, oy + 32.4 * h, oz - 3.0 * h],
                [ox + 2.5 * h, oy + 35.6 * h, oz + 3.0 * h],
                {"all": cap_tile},
            )
        )
        head.cubes.append(
            BBCube(
                "crown_hairpin",
                [ox - 5.7 * h, oy + 31.2 * h, oz - 0.45 * h],
                [ox + 5.7 * h, oy + 31.9 * h, oz + 0.45 * h],
                {"all": trim},
            )
        )
    else:
        head.cubes.append(
            BBCube(
                "topknot",
                [ox - 2.2 * h, oy + 31.0 * h, oz - 2.2 * h],
                [ox + 2.2 * h, oy + 34.0 * h, oz + 2.2 * h],
                {"all": cap_tile},
            )
        )
        head.cubes.append(
            BBCube(
                "topknot_band",
                [ox - 2.6 * h, oy + 30.8 * h, oz - 2.6 * h],
                [ox + 2.6 * h, oy + 31.7 * h, oz + 2.6 * h],
                {"all": trim},
            )
        )

    # Wide Eastern Zhou sleeves (广袖深衣) with contrasting cuffs (袖缘) & peeking hands.
    # Each arm has two segments so the courtyard "place a stone" gesture can bend at the elbow:
    #   arm_L/R      (shoulder pivot, oy + 22h)   -> upper sleeve + elbow cap
    #   forearm_L/R  (elbow pivot, oy + 16.2h)    -> lower sleeve + cuff + hand (+ held scroll for Laozi)
    elbow_y = 16.2
    arm_l = BBGroup(name=f"{group_name}_arm_L", origin=[ox + 5.2 * h, oy + 22 * h, oz])
    arm_l.cubes.append(
        BBCube(
            "sleeve_upper_L",
            [ox + 4.35 * h, oy + elbow_y * h, oz - 1.75 * h],
            [ox + 7.1 * h, oy + 22.9 * h, oz + 1.75 * h],
            {"all": robe_tile},
        )
    )
    arm_l.cubes.append(
        BBCube(
            "elbow_L",
            [ox + 4.5 * h, oy + (elbow_y - 0.65) * h, oz - 1.65 * h],
            [ox + 6.95 * h, oy + (elbow_y + 0.4) * h, oz + 1.65 * h],
            {"all": robe_tile},
        )
    )
    forearm_l = BBGroup(name=f"{group_name}_forearm_L", origin=[ox + 5.2 * h, oy + elbow_y * h, oz])
    forearm_l.cubes.append(
        BBCube(
            "sleeve_lower_L",
            [ox + 4.35 * h, oy + 10.8 * h, oz - 1.75 * h],
            [ox + 7.1 * h, oy + (elbow_y + 0.05) * h, oz + 1.75 * h],
            {"all": robe_tile},
        )
    )
    forearm_l.cubes.append(
        BBCube(
            "cuff_L",
            [ox + 4.2 * h, oy + 10.0 * h, oz - 1.95 * h],
            [ox + 7.25 * h, oy + 11.4 * h, oz + 1.95 * h],
            {"all": trim},
        )
    )
    forearm_l.cubes.append(
        BBCube(
            "hand_L",
            [ox + 4.75 * h, oy + 8.9 * h, oz - 1.05 * h],
            [ox + 6.85 * h, oy + 10.2 * h, oz + 1.05 * h],
            {"all": "skin_warm"},
        )
    )
    arm_l.children.append(forearm_l)

    arm_r = BBGroup(name=f"{group_name}_arm_R", origin=[ox - 5.2 * h, oy + 22 * h, oz])
    arm_r.cubes.append(
        BBCube(
            "sleeve_upper_R",
            [ox - 7.1 * h, oy + elbow_y * h, oz - 1.75 * h],
            [ox - 4.35 * h, oy + 22.9 * h, oz + 1.75 * h],
            {"all": robe_tile},
        )
    )
    arm_r.cubes.append(
        BBCube(
            "elbow_R",
            [ox - 6.95 * h, oy + (elbow_y - 0.65) * h, oz - 1.65 * h],
            [ox - 4.5 * h, oy + (elbow_y + 0.4) * h, oz + 1.65 * h],
            {"all": robe_tile},
        )
    )
    forearm_r = BBGroup(name=f"{group_name}_forearm_R", origin=[ox - 5.2 * h, oy + elbow_y * h, oz])
    forearm_r.cubes.append(
        BBCube(
            "sleeve_lower_R",
            [ox - 7.1 * h, oy + 10.8 * h, oz - 1.75 * h],
            [ox - 4.35 * h, oy + (elbow_y + 0.05) * h, oz + 1.75 * h],
            {"all": robe_tile},
        )
    )
    forearm_r.cubes.append(
        BBCube(
            "cuff_R",
            [ox - 7.25 * h, oy + 10.0 * h, oz - 1.95 * h],
            [ox - 4.2 * h, oy + 11.4 * h, oz + 1.95 * h],
            {"all": trim},
        )
    )
    forearm_r.cubes.append(
        BBCube(
            "hand_R",
            [ox - 6.85 * h, oy + 8.9 * h, oz - 1.05 * h],
            [ox - 4.75 * h, oy + 10.2 * h, oz + 1.05 * h],
            {"all": "skin_warm"},
        )
    )
    arm_r.children.append(forearm_r)
    if holding_scroll:
        # Own child group (parented to the right forearm) so a scene can hide it when the hand must be free,
        # e.g. while placing Go stones in the courtyard. It still follows the hand when visible.
        scroll = BBGroup(name=f"{group_name}_scroll", origin=[ox - 5.2 * h, oy + elbow_y * h, oz])
        scroll.cubes.append(
            BBCube(
                "bamboo_scroll_held",
                [ox - 6.9 * h, oy + 8.7 * h, oz + 0.8 * h],
                [ox - 4.6 * h, oy + 11.5 * h, oz + 5.2 * h],
                {"all": "bamboo_slips"},
            )
        )
        forearm_r.children.append(scroll)

    torso.children.extend([head, arm_l, arm_r])
    root.children.extend([legs, torso])

    # Native Blockbench keyframe animation ("ritual_bow" - Zhou greeting bow 揖礼)
    anim = [
        {
            "uuid": str(uuid.uuid4()),
            "name": "ritual_bow",
            "loop": "once",
            "override": False,
            "length": 1.6,
            "snapping": 24,
            "selected": True,
            "animators": {
                torso.uid: {
                    "name": torso.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.7, "data_points": [{"x": 28, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.6, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
                arm_l.uid: {
                    "name": arm_l.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.6, "data_points": [{"x": -55, "y": -25, "z": -18}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.6, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
                arm_r.uid: {
                    "name": arm_r.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.6, "data_points": [{"x": -55, "y": 25, "z": 18}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.6, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
            },
        },
        {
            "uuid": str(uuid.uuid4()),
            "name": "walk_cycle",
            "loop": "loop",
            "override": False,
            "length": 1.0,
            "snapping": 24,
            "selected": False,
            "animators": {
                torso.uid: {
                    "name": torso.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 4, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.25, "data_points": [{"x": 4, "y": 5, "z": 1.5}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.5, "data_points": [{"x": 4, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.75, "data_points": [{"x": 4, "y": -5, "z": -1.5}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.0, "data_points": [{"x": 4, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
                arm_l.uid: {
                    "name": arm_l.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.25, "data_points": [{"x": 34, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.5, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.75, "data_points": [{"x": -34, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
                arm_r.uid: {
                    "name": arm_r.name,
                    "type": "bone",
                    "keyframes": [
                        {"channel": "rotation", "time": 0.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.25, "data_points": [{"x": -34, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.5, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 0.75, "data_points": [{"x": 34, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                        {"channel": "rotation", "time": 1.0, "data_points": [{"x": 0, "y": 0, "z": 0}], "interpolation": "catmullrom"},
                    ],
                },
            },
        },
    ]
    return root, anim


def make_golden_man_group(offset: tuple[float, float, float] = (0.0, 0.0, 0.0), yaw_deg: float = 0.0) -> BBGroup:
    """Triple-Sealed Bronze Man (三缄其口金人) with back inscription."""
    ox, oy, oz = offset
    g = BBGroup(
        name="obj_golden_man",
        origin=[ox, oy, oz],
        rotation=[0.0, yaw_deg, 0.0],
        evidence_id="object:golden_man",
        evidence_status="evidenced",
    )
    # Stone pedestal
    g.cubes.append(BBCube("pedestal_base", [ox - 8, oy + 0, oz - 8], [ox + 8, oy + 5, oz + 8], {"all": "courtyard_stone"}))
    g.cubes.append(BBCube("pedestal_top", [ox - 6.5, oy + 5, oz - 6.5], [ox + 6.5, oy + 8, oz + 6.5], {"all": " bronze_patina".strip()}))
    # Bronze statue body with back inscription ("north" is back)
    g.cubes.append(
        BBCube(
            "bronze_robe",
            [ox - 5, oy + 8, oz - 3.5],
            [ox + 5, oy + 28, oz + 3.5],
            {"all": "bronze_patina", "north": "Bronze_inscription"},
        )
    )
    # Folded bronze hands clasping in front ("执雌持下")
    g.cubes.append(
        BBCube("clasped_hands", [ox - 4.5, oy + 17, oz + 3.2], [ox + 4.5, oy + 22, oz + 5.6], {"all": "bronze_patina"})
    )
    # Bronze head with triple-sealed mouth ("三缄其口") on front ("south")
    g.cubes.append(
        BBCube(
            "bronze_head_sealed",
            [ox - 4.2, oy + 28, oz - 4.2],
            [ox + 4.2, oy + 36.5, oz + 4.2],
            {"all": "bronze_patina", "south": "bronze_gold_seal"},
        )
    )
    g.cubes.append(
        BBCube("bronze_cap", [ox - 3.0, oy + 36.5, oz - 3.0], [ox + 3.0, oy + 40.5, oz + 3.0], {"all": "bronze_patina"})
    )
    return g


def make_yiqi_vessel_group(offset: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> BBGroup:
    """Tilting Warning Vessel (宥坐欹器): frame + pivotable `yiqi_pivoting_body` + water basin."""
    ox, oy, oz = offset
    g = BBGroup(
        name="obj_yiqi_vessel",
        origin=[ox, oy, oz],
        evidence_id="object:yiqi_vessel",
        evidence_status="inferred",
    )
    # Stand base & two upright bronze/wood posts
    g.cubes.append(BBCube("stand_base", [ox - 8, oy + 0, oz - 6], [ox + 8, oy + 2.5, oz + 6], {"all": "aged_timber"}))
    g.cubes.append(BBCube("post_L", [ox - 7, oy + 2.5, oz - 1.2], [ox - 5.2, oy + 20, oz + 1.2], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("post_R", [ox + 5.2, oy + 2.5, oz - 1.2], [ox + 7, oy + 20, oz + 1.2], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("cross_axle", [ox - 6.5, oy + 15.5, oz - 0.6], [ox + 6.5, oy + 16.7, oz + 0.6], {"all": "bronze_patina"}))

    # Pivoting vessel body (default empty state: tilted +26 deg around X)
    body = BBGroup(name="yiqi_pivoting_body", origin=[ox, oy + 16.0, oz], rotation=[26.0, 0.0, 0.0])
    body.cubes.append(BBCube("vessel_belly", [ox - 4.0, oy + 11.0, oz - 4.0], [ox + 4.0, oy + 19.5, oz + 4.0], {"all": "bronze_patina"}))
    body.cubes.append(BBCube("vessel_pointed_bottom", [ox - 2.2, oy + 7.5, oz - 2.2], [ox + 2.2, oy + 11.0, oz + 2.2], {"all": "bronze_patina"}))
    body.cubes.append(BBCube("vessel_rim", [ox - 3.4, oy + 19.5, oz - 3.4], [ox + 3.4, oy + 21.2, oz + 3.4], {"all": "bronze_gold_seal", "up": "water_blue"}))
    g.children.append(body)

    # Adjacent bronze water basin & ladle
    g.cubes.append(BBCube("water_basin", [ox + 9.5, oy + 0, oz - 4.5], [ox + 17.5, oy + 6.5, oz + 4.5], {"all": "bronze_patina", "up": "water_blue"}))
    g.cubes.append(BBCube("ladle_handle", [ox + 12.5, oy + 6.5, oz - 1.0], [ox + 19.5, oy + 7.8, oz + 0.5], {"all": "aged_timber"}))
    return g


def make_bamboo_archive_group(offset: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> BBGroup:
    """Royal Zhou bamboo-slip archive rack & lacquer low desk."""
    ox, oy, oz = offset
    g = BBGroup(
        name="obj_bamboo_slips",
        origin=[ox, oy, oz],
        evidence_id="object:bamboo_slips",
        evidence_status="inferred",
    )
    # Multi-tier wooden shelf behind the archivist
    for px in (-22, -1, 20):
        g.cubes.append(BBCube(f"rack_post_{px}", [ox + px, oy + 0, oz - 6], [ox + px + 2, oy + 34, oz + 4], {"all": "red_lacquer_wood"}))
    for sy in (4, 14, 24, 32):
        g.cubes.append(BBCube(f"rack_shelf_{sy}", [ox - 23, oy + sy, oz - 6.5], [ox + 23, oy + sy + 1.8, oz + 4.5], {"all": "aged_timber"}))
    # Rolled & stacked bamboo slip bundles on shelves
    for sy in (5.8, 15.8, 25.8):
        for bx in (-18, -11, 3, 11):
            g.cubes.append(
                BBCube(
                    f"slip_bundle_{int(sy)}_{bx}",
                    [ox + bx, oy + sy, oz - 5.0],
                    [ox + bx + 5.5, oy + sy + 6.2, oz + 3.5],
                    {"all": "bamboo_slips"},
                )
            )
    return g


def make_desk_and_mats_group(offset: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> BBGroup:
    ox, oy, oz = offset
    g = BBGroup(
        name="obj_writing_desk",
        origin=[ox, oy, oz],
        evidence_id="object:writing_desk",
        evidence_status="inferred",
    )
    # Black-and-red lacquer low table
    g.cubes.append(BBCube("desk_top", [ox - 14, oy + 7.5, oz - 6], [ox + 14, oy + 9.5, oz + 6], {"all": "black_lacquer_desk"}))
    g.cubes.append(BBCube("desk_leg_L", [ox - 12.5, oy + 0.5, oz - 5], [ox - 10.5, oy + 7.5, oz + 5], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("desk_leg_R", [ox + 10.5, oy + 0.5, oz - 5], [ox + 12.5, oy + 7.5, oz + 5], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("open_bamboo_scroll", [ox - 7, oy + 9.5, oz - 3.5], [ox + 5, oy + 10.3, oz + 3.5], {"all": "bamboo_slips"}))
    # Two woven mats (host north of desk, guest south of desk)
    g.cubes.append(BBCube("host_mat", [ox - 12, oy + 0, oz - 22], [ox + 12, oy + 0.7, oz - 9], {"all": "woven_mat"}))
    g.cubes.append(BBCube("guest_mat", [ox - 12, oy + 0, oz + 10], [ox + 12, oy + 0.7, oz + 23], {"all": "woven_mat"}))
    return g


def make_carriage_two_horses_group(offset: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> BBGroup:
    """One Carriage and Two Horses granted by Duke Zhao of Lu (鲁君赐一乘车、两马)."""
    ox, oy, oz = offset
    g = BBGroup(
        name="obj_lu_carriage",
        origin=[ox, oy, oz],
        evidence_id="object:lu_carriage",
        evidence_status="evidenced",
    )
    # Axle & two spoked wooden wheels (carriage faces -Z towards the compound gate)
    g.cubes.append(BBCube("axle", [ox - 16, oy + 8.5, oz + 6], [ox + 16, oy + 10.5, oz + 8], {"all": "aged_timber"}))
    for side, wx in (("L", -16.5), ("R", 14.5)):
        g.cubes.append(BBCube(f"wheel_{side}", [ox + wx, oy + 0, oz - 1], [ox + wx + 2.2, oy + 19, oz + 15], {"all": "wheel_wood"}))
    # Chariot box (舆)
    g.cubes.append(BBCube("chariot_floor", [ox - 12, oy + 10, oz - 2], [ox + 12, oy + 12, oz + 16], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("rail_front", [ox - 12, oy + 12, oz - 2], [ox + 12, oy + 21, oz + 0], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("rail_L", [ox - 12, oy + 12, oz + 0], [ox - 10, oy + 20, oz + 14], {"all": "red_lacquer_wood"}))
    g.cubes.append(BBCube("rail_R", [ox + 10, oy + 12, oz + 0], [ox + 12, oy + 20, oz + 14], {"all": "red_lacquer_wood"}))
    # Central pole (独辀) & yoke (衡)
    g.cubes.append(BBCube("central_pole", [ox - 1.2, oy + 10.5, oz - 34], [ox + 1.2, oy + 12.5, oz - 2], {"all": "aged_timber"}))
    g.cubes.append(BBCube("yoke_bar", [ox - 15, oy + 17.5, oz - 32], [ox + 15, oy + 19.5, oz - 30], {"all": "red_lacquer_wood"}))
    # Canopy umbrella
    g.cubes.append(BBCube("canopy_pole", [ox - 0.8, oy + 12, oz + 5], [ox + 0.8, oy + 38, oz + 6.6], {"all": "aged_timber"}))
    g.cubes.append(BBCube("canopy_top", [ox - 13, oy + 37, oz - 6], [ox + 13, oy + 40, oz + 18], {"all": "woven_mat"}))

    # Two bay horses ("两马")
    for idx, hx in enumerate((-9.5, 9.5)):
        h = BBGroup(name=f"horse_{idx+1}", origin=[ox + hx, oy, oz - 26])
        h.cubes.append(BBCube(f"h{idx}_body", [ox + hx - 4.2, oy + 10, oz - 36], [ox + hx + 4.2, oy + 19, oz - 16], {"all": "horse_coat_bay"}))
        h.cubes.append(BBCube(f"h{idx}_neck", [ox + hx - 2.4, oy + 17, oz - 40], [ox + hx + 2.4, oy + 26, oz - 33], {"all": "horse_coat_bay"}))
        h.cubes.append(BBCube(f"h{idx}_head", [ox + hx - 2.6, oy + 22, oz - 46], [ox + hx + 2.6, oy + 27.5, oz - 39], {"all": "horse_coat_bay"}))
        h.cubes.append(BBCube(f"h{idx}_mane", [ox + hx - 1.0, oy + 19, oz - 39.5], [ox + hx + 1.0, oy + 28, oz - 32.5], {"all": "hair_black_cap"}))
        h.cubes.append(BBCube(f"h{idx}_tail", [ox + hx - 1.0, oy + 11, oz - 16], [ox + hx + 1.0, oy + 18, oz - 13.5], {"all": "hair_black_cap"}))
        for lx, lz in ((-3.2, -34), (1.4, -34), (-3.2, -19), (1.4, -19)):
            h.cubes.append(BBCube(f"h{idx}_leg_{lx}_{lz}", [ox + hx + lx, oy + 0, oz + lz], [ox + hx + lx + 2.0, oy + 10, oz + lz + 2.2], {"all": "horse_coat_bay"}))
        g.children.append(h)
    return g


def build_full_compound_groups() -> list[BBGroup]:
    """Assemble the entire Eastern Zhou Luoyi compound in Blockbench units (16 u = 1 m)."""
    S = BB_SCALE
    groups: list[BBGroup] = []

    # --- PLACE 1: Courtyard & Compound Ground (invented layout connecting evidenced halls) ---
    courtyard = BBGroup(
        name="place_courtyard",
        origin=[0, 0, 0],
        evidence_id="place:courtyard",
        evidence_status="invented",
    )
    # Outer earthen ground (-16m..+16m X, -15m..+16m Z)
    courtyard.cubes.append(BBCube("earth_ground", [-16 * S, -3, -15 * S], [16 * S, 0, 16 * S], {"all": "grass_earth"}))
    # Central stone cross-walkway (split EW walkway around NS walkway to prevent coplanar Cycles z-fighting)
    courtyard.cubes.append(BBCube("north_south_walk", [-2.4 * S, 0, -5.0 * S], [2.4 * S, 0.6, 12.5 * S], {"all": "courtyard_stone"}))
    courtyard.cubes.append(BBCube("west_walk_arm", [-7.5 * S, 0, -1.2 * S], [-2.4 * S, 0.6, 2.6 * S], {"all": "courtyard_stone"}))
    courtyard.cubes.append(BBCube("east_walk_arm", [2.4 * S, 0, -1.2 * S], [7.2 * S, 0.6, 2.6 * S], {"all": "courtyard_stone"}))
    # Rammed-earth perimeter walls (non-overlapping corners to prevent Cycles z-fighting)
    courtyard.cubes.append(BBCube("wall_north", [-15 * S, 0, -13.5 * S], [15 * S, 2.6 * S, -12.8 * S], {"all": "rammed_earth"}))
    courtyard.cubes.append(BBCube("wall_east", [14.3 * S, 0, -12.8 * S], [15 * S, 2.6 * S, 7.5 * S], {"all": "rammed_earth"}))
    courtyard.cubes.append(BBCube("wall_west", [-15 * S, 0, -12.8 * S], [-14.3 * S, 2.6 * S, 7.5 * S], {"all": "rammed_earth"}))
    courtyard.cubes.append(BBCube("wall_south_W", [-15 * S, 0, 7.5 * S], [-3.2 * S, 2.5 * S, 8.2 * S], {"all": "rammed_earth"}))
    courtyard.cubes.append(BBCube("wall_south_E", [3.2 * S, 0, 7.5 * S], [15 * S, 2.5 * S, 8.2 * S], {"all": "rammed_earth"}))
    groups.append(courtyard)

    # Courtyard Cypress & Stone Marker (object:courtyard_pine, placed slightly NW of center)
    pine = BBGroup(
        name="obj_courtyard_pine",
        origin=[-3.4 * S, 0, 3.6 * S],
        evidence_id="object:courtyard_pine",
        evidence_status="invented",
    )
    px, pz = -3.4 * S, 3.6 * S
    pine.cubes.append(BBCube("pine_curb", [px - 10, 0, pz - 10], [px + 10, 4, pz + 10], {"all": "courtyard_stone"}))
    pine.cubes.append(BBCube("pine_trunk", [px - 4, 4, pz - 4], [px + 4, 44, pz + 4], {"all": "cypress_bark"}))
    pine.cubes.append(BBCube("pine_crown_1", [px - 18, 34, pz - 18], [px + 18, 52, pz + 18], {"all": "cypress_foliage"}))
    pine.cubes.append(BBCube("pine_crown_2", [px - 13, 52, pz - 13], [px + 13, 68, pz + 13], {"all": "cypress_foliage"}))
    pine.cubes.append(BBCube("pine_crown_3", [px - 7, 68, pz - 7], [px + 7, 80, pz + 7], {"all": "cypress_foliage"}))
    pine.cubes.append(BBCube("stone_lantern_marker", [2.6 * S - 4, 0, 3.4 * S - 4], [2.6 * S + 4, 18, 3.4 * S + 4], {"all": "courtyard_stone"}))
    groups.append(pine)

    # --- PLACE 2: Compound Gate & Carriage Area (place:gate_carriage, South Z=+10.5m) ---
    gate = BBGroup(
        name="place_gate_carriage",
        origin=[0, 0, 10.5 * S],
        evidence_id="place:gate_carriage",
        evidence_status="inferred",
    )
    for gx in (-3.0 * S, 2.4 * S):
        gate.cubes.append(BBCube(f"gate_pillar_{int(gx)}", [gx, 0, 7.3 * S], [gx + 0.6 * S, 3.8 * S, 8.4 * S], {"all": "red_lacquer_wood"}))
    gate.cubes.append(BBCube("gate_lintel", [-3.4 * S, 3.4 * S, 7.2 * S], [3.4 * S, 3.9 * S, 8.5 * S], {"all": "aged_timber"}))
    gate.cubes.append(BBCube("gate_roof_1", [-4.2 * S, 3.9 * S, 6.6 * S], [4.2 * S, 4.5 * S, 9.1 * S], {"all": "dark_tile_roof"}))
    gate.cubes.append(BBCube("gate_roof_2", [-3.0 * S, 4.5 * S, 7.1 * S], [3.0 * S, 5.0 * S, 8.6 * S], {"all": "dark_tile_roof"}))
    groups.append(gate)

    # Lu Carriage & Two Horses parked outside SW of gate (Z=+11.5m, X=-4.2m)
    groups.append(make_carriage_two_horses_group(offset=(-4.2 * S, 0, 12.2 * S)))

    # --- PLACE 3: Royal Archive Hall / 周守藏室 (place:archive_hall, North Z=-7.5m) ---
    archive = BBGroup(
        name="place_archive_hall",
        origin=[0, 0, -8.2 * S],
        evidence_id="place:archive_hall",
        evidence_status="evidenced",
    )
    # Rammed-earth terrace + front stone steps
    archive.cubes.append(BBCube("archive_terrace", [-5.8 * S, 0, -11.6 * S], [5.8 * S, 0.75 * S, -5.0 * S], {"all": "rammed_earth", "up": "courtyard_stone"}))
    archive.cubes.append(BBCube("archive_step_1", [-2.2 * S, 0, -5.0 * S], [2.2 * S, 0.38 * S, -4.4 * S], {"all": "courtyard_stone"}))
    archive.cubes.append(BBCube("archive_step_2", [-2.2 * S, 0.38 * S, -5.2 * S], [2.2 * S, 0.75 * S, -4.8 * S], {"all": "courtyard_stone"}))
    # Rear & side walls (open south colonnade so camera & player can see Lao Dan inside!)
    archive.cubes.append(BBCube("archive_back_wall", [-5.2 * S, 0.75 * S, -11.2 * S], [5.2 * S, 4.2 * S, -10.7 * S], {"all": "white_plaster"}))
    archive.cubes.append(BBCube("archive_west_wall", [-5.2 * S, 0.75 * S, -10.7 * S], [-4.8 * S, 4.2 * S, -5.6 * S], {"all": "white_plaster"}))
    archive.cubes.append(BBCube("archive_east_wall", [4.8 * S, 0.75 * S, -10.7 * S], [5.2 * S, 4.2 * S, -5.6 * S], {"all": "white_plaster"}))
    # Red lacquer columns across the front
    for cx in (-4.8 * S, -2.2 * S, 2.2 * S, 4.8 * S):
        archive.cubes.append(BBCube(f"archive_col_{int(cx)}", [cx - 3, 0.75 * S, -5.6 * S - 3], [cx + 3, 4.2 * S, -5.6 * S + 3], {"all": "red_lacquer_wood"}))
    # Stepped voxel hipped roof (四阿顶)
    for tier, (rx, rz0, rz1, ry0, ry1) in enumerate(
        [
            (6.5 * S, -12.2 * S, -4.5 * S, 4.2 * S, 4.75 * S),
            (5.4 * S, -11.4 * S, -5.3 * S, 4.75 * S, 5.3 * S),
            (4.1 * S, -10.6 * S, -6.1 * S, 5.3 * S, 5.85 * S),
            (2.8 * S, -9.9 * S, -6.8 * S, 5.85 * S, 6.35 * S),
        ]
    ):
        archive.cubes.append(BBCube(f"archive_roof_{tier}", [-rx, ry0, rz0], [rx, ry1, rz1], {"all": "dark_tile_roof"}))
    groups.append(archive)

    # Archive interior furnishings (on terrace y = 0.75 * S = 12 u)
    groups.append(make_bamboo_archive_group(offset=(0.0, 0.75 * S, -10.1 * S)))
    groups.append(make_desk_and_mats_group(offset=(0.0, 0.75 * S, -8.0 * S)))

    # --- PLACE 4: Steps of Houji Ancestral Temple (place:ancestral_yard, East X=+8.5m) ---
    temple = BBGroup(
        name="place_ancestral_yard",
        origin=[10.2 * S, 0, 0.5 * S],
        evidence_id="place:ancestral_yard",
        evidence_status="evidenced",
    )
    temple.cubes.append(BBCube("temple_terrace_low", [7.2 * S, 0, -3.5 * S], [13.8 * S, 0.5 * S, 4.5 * S], {"all": "courtyard_stone"}))
    temple.cubes.append(BBCube("temple_terrace_high", [10.4 * S, 0.5 * S, -3.2 * S], [13.8 * S, 1.2 * S, 4.2 * S], {"all": "rammed_earth", "up": "courtyard_stone"}))
    temple.cubes.append(BBCube("temple_facade_wall", [12.8 * S, 1.2 * S, -2.8 * S], [13.4 * S, 4.5 * S, 3.8 * S], {"all": "red_lacquer_wood"}))
    for tz in (-2.6 * S, -0.8 * S, 1.8 * S, 3.6 * S):
        temple.cubes.append(BBCube(f"temple_col_{int(tz)}", [10.7 * S, 1.2 * S, tz - 3], [11.1 * S, 4.5 * S, tz + 3], {"all": "red_lacquer_wood"}))
    temple.cubes.append(BBCube("temple_roof_1", [9.9 * S, 4.5 * S, -3.6 * S], [14.1 * S, 5.1 * S, 4.6 * S], {"all": "dark_tile_roof"}))
    temple.cubes.append(BBCube("temple_roof_2", [10.7 * S, 5.1 * S, -2.8 * S], [13.7 * S, 5.7 * S, 3.8 * S], {"all": "dark_tile_roof"}))
    groups.append(temple)

    # Right steps of Houji Temple: Golden Man (facing West -X towards visitors) & Yiqi Vessel
    groups.append(make_golden_man_group(offset=(9.4 * S, 0.5 * S, -1.5 * S), yaw_deg=-90.0))
    groups.append(make_yiqi_vessel_group(offset=(9.2 * S, 0.5 * S, 2.0 * S)))

    # --- PLACE 5: Mingtang Mural Gallery (place:mingtang_wall, West X=-8.5m) ---
    mingtang = BBGroup(
        name="place_mingtang_wall",
        origin=[-10.2 * S, 0, 0.5 * S],
        evidence_id="place:mingtang_wall",
        evidence_status="evidenced",
    )
    mingtang.cubes.append(BBCube("gallery_floor", [-13.2 * S, 0, -4.0 * S], [-7.5 * S, 0.4 * S, 5.0 * S], {"all": "courtyard_stone"}))
    mingtang.cubes.append(BBCube("gallery_backing_wall", [-12.6 * S, 0.4 * S, -3.8 * S], [-12.0 * S, 3.8 * S, 4.8 * S], {"all": "white_plaster"}))
    for gz in (-3.6 * S, 0.5 * S, 4.6 * S):
        mingtang.cubes.append(BBCube(f"gallery_col_{int(gz)}", [-8.4 * S, 0.4 * S, gz - 2.5], [-8.0 * S, 3.6 * S, gz + 2.5], {"all": "red_lacquer_wood"}))
    mingtang.cubes.append(BBCube("gallery_roof_1", [-13.3 * S, 3.6 * S, -4.4 * S], [-7.4 * S, 4.15 * S, 5.4 * S], {"all": "dark_tile_roof"}))
    mingtang.cubes.append(BBCube("gallery_roof_2", [-12.5 * S, 4.15 * S, -3.6 * S], [-8.2 * S, 4.65 * S, 4.6 * S], {"all": "dark_tile_roof"}))
    groups.append(mingtang)

    # Mingtang Wall Paintings (object:mingtang_murals) facing East (+X)
    murals = BBGroup(
        name="obj_mingtang_murals",
        origin=[-11.9 * S, 1.1 * S, 0.5 * S],
        evidence_id="object:mingtang_murals",
        evidence_status="evidenced",
    )
    murals.cubes.append(
        BBCube(
            "panel_yaoshun",
            [-12.0 * S, 1.1 * S, -3.1 * S],
            [-11.8 * S, 3.1 * S, -1.0 * S],
            {"all": "red_lacquer_wood", "east": "mural_yaoshun"},
        )
    )
    murals.cubes.append(
        BBCube(
            "panel_zhougong_chengwang",
            [-12.0 * S, 1.0 * S, -0.6 * S],
            [-11.8 * S, 3.25 * S, 1.7 * S],
            {"all": "red_lacquer_wood", "east": "mural_zhougong"},
        )
    )
    murals.cubes.append(
        BBCube(
            "panel_jiezhou",
            [-12.0 * S, 1.1 * S, 2.1 * S],
            [-11.8 * S, 3.1 * S, 4.2 * S],
            {"all": "red_lacquer_wood", "east": "mural_jiezhou"},
        )
    )
    groups.append(murals)

    # --- 4 CHARACTERS at their initial historical stations ---
    # Gate positions are deliberately spread so all three figures are clearly visible from the overview camera.
    confucius_grp, _ = make_character_group(
        "char_confucius",
        robe_tile="robe_confucius_navy",
        face_tile="face_confucius",
        cap_tile="hair_black_cap",
        tall_crown=True,
        offset=(-0.2 * S, 0.0, 9.6 * S),
        yaw_deg=30.0,
        evidence_id="person:confucius",
        evidence_status="evidenced",
        front_tile="front_confucius",
        hem_tile="hem_confucius",
        trim_tile="trim_confucius",
    )
    laozi_grp, _ = make_character_group(
        "char_laozi",
        robe_tile="robe_laozi_ash",
        face_tile="face_laozi",
        cap_tile="hair_white_bun",
        tall_crown=False,
        holding_scroll=True,
        offset=(0.0, 0.79375 * S, -8.9 * S),
        yaw_deg=0.0,
        evidence_id="person:laozi",
        evidence_status="evidenced",
        front_tile="front_laozi",
        hem_tile="hem_laozi",
        trim_tile="trim_laozi",
    )
    nangong_grp, _ = make_character_group(
        "char_nangong",
        robe_tile="robe_nangong_teal",
        face_tile="face_nangong",
        cap_tile="hair_black_cap",
        tall_crown=True,
        scale_h=0.96,
        offset=(1.9 * S, 0.0, 10.3 * S),
        yaw_deg=-30.0,
        evidence_id="person:nangong",
        evidence_status="evidenced",
        front_tile="front_nangong",
        hem_tile="hem_nangong",
        trim_tile="trim_nangong",
    )
    servant_grp, _ = make_character_group(
        "char_servant",
        robe_tile="robe_servant_hemp",
        face_tile="face_servant",
        cap_tile="hair_black_cap",
        tall_crown=False,
        scale_h=0.84,
        offset=(-2.9 * S, 0.0, 12.6 * S),
        yaw_deg=-90.0,
        evidence_id="person:servant",
        evidence_status="evidenced",
        front_tile="front_servant",
        hem_tile="hem_servant",
        trim_tile="trim_servant",
    )
    groups.extend([confucius_grp, laozi_grp, nangong_grp, servant_grp])
    return groups


# --------------------------------------------------------------------------- #
# 4. Direct .bbmodel -> glTF 2.0 (.glb) exporter (preserving node hierarchy)
# --------------------------------------------------------------------------- #

def _rot_matrix_xyz_deg(rx: float, ry: float, rz: float, origin_m: np.ndarray) -> np.ndarray:
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))

    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    R = Rz @ Ry @ Rx

    M = np.eye(4, dtype=np.float64)
    M[:3, :3] = R
    M[:3, 3] = origin_m - R @ origin_m
    return M


def _cube_to_arrays(cube: BBCube, parent_world: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x0, y0, z0 = [v / BB_SCALE for v in cube.from_pos]
    x1, y1, z1 = [v / BB_SCALE for v in cube.to_pos]

    local_M = parent_world
    if cube.rotation and any(abs(a) > 1e-6 for a in cube.rotation):
        orig = np.array(
            cube.origin
            or [(cube.from_pos[0] + cube.to_pos[0]) * 0.5, cube.from_pos[1], (cube.from_pos[2] + cube.to_pos[2]) * 0.5],
            dtype=np.float64,
        ) / BB_SCALE
        local_M = parent_world @ _rot_matrix_xyz_deg(cube.rotation[0], cube.rotation[1], cube.rotation[2], orig)

    # 6 faces, CCW winding outward in right-handed Y-up coordinates
    default_tile = cube.tiles.get("all", "aged_timber")
    face_defs = [
        ("south", [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]),  # +Z front
        ("north", [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]]),  # -Z back
        ("east", [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]]),   # +X right
        ("west", [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]]),   # -X left
        ("up", [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]]),     # +Y top
        ("down", [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]]),   # -Y bottom
    ]

    verts = []
    uvs = []
    faces = []
    for idx, (fname, corners) in enumerate(face_defs):
        pts = np.array(corners, dtype=np.float64)
        ones = np.ones((4, 1), dtype=np.float64)
        pts_w = (local_M @ np.hstack([pts, ones]).T).T[:, :3]
        verts.append(pts_w)

        u0, v0, u1, v1 = tile_uv_rect(cube.tiles.get(fname, default_tile))
        # Image UV: v=1 is top of image, v=0 is bottom
        uu0, uu1 = u0 / ATLAS_SIZE, u1 / ATLAS_SIZE
        vv_top = 1.0 - (v0 / ATLAS_SIZE)
        vv_bot = 1.0 - (v1 / ATLAS_SIZE)
        uvs.append(
            np.array(
                [
                    [uu0, vv_bot],
                    [uu1, vv_bot],
                    [uu1, vv_top],
                    [uu0, vv_top],
                ],
                dtype=np.float64,
            )
        )
        base = idx * 4
        faces.append([[base + 0, base + 1, base + 2], [base + 0, base + 2, base + 3]])

    return (
        np.vstack(verts),
        np.vstack(faces).astype(np.int64),
        np.vstack(uvs),
    )


def _merge_group_Static(group: BBGroup, parent_M: np.ndarray, out_v: list, out_f: list, out_uv: list, skip_names: set[str]) -> None:
    orig_m = np.array(group.origin, dtype=np.float64) / BB_SCALE
    M = parent_M
    if any(abs(a) > 1e-6 for a in group.rotation):
        M = parent_M @ _rot_matrix_xyz_deg(group.rotation[0], group.rotation[1], group.rotation[2], orig_m)

    v_offset_holder = [sum(len(v) for v in out_v)]
    for c in group.cubes:
        v, f, uv = _cube_to_arrays(c, M)
        out_v.append(v)
        out_f.append(f + v_offset_holder[0])
        out_uv.append(uv)
        v_offset_holder[0] += len(v)

    for ch in group.children:
        if ch.name in skip_names:
            continue
        _merge_group_Static(ch, M, out_v, out_f, out_uv, skip_names)


def _build_trimesh_from_group(group: BBGroup, atlas_img: Image.Image, local_centered: bool = False, skip_children: set[str] | None = None) -> trimesh.Trimesh:
    skip = skip_children or set()
    out_v: list[np.ndarray] = []
    out_f: list[np.ndarray] = []
    out_uv: list[np.ndarray] = []

    if local_centered:
        # Bake geometry relative to `group.origin` so Three.js can position/rotate the node cleanly around (0,0,0)!
        orig_m = np.array(group.origin, dtype=np.float64) / BB_SCALE
        T = np.eye(4, dtype=np.float64)
        T[:3, 3] = -orig_m
        # Ignore root rotation when centering so Three.js node transform holds position + rotation
        saved_rot = list(group.rotation)
        group.rotation = [0.0, 0.0, 0.0]
        _merge_group_Static(group, T, out_v, out_f, out_uv, skip)
        group.rotation = saved_rot
    else:
        _merge_group_Static(group, np.eye(4, dtype=np.float64), out_v, out_f, out_uv, skip)

    V = np.vstack(out_v)
    F = np.vstack(out_f)
    UV = np.vstack(out_uv)

    mat = PBRMaterial(
        name="luoyi_voxel_mat",
        baseColorTexture=atlas_img,
        metallicFactor=0.05,
        roughnessFactor=0.88,
    )
    vis = TextureVisuals(uv=UV, image=atlas_img, material=mat)
    mesh = trimesh.Trimesh(vertices=V, faces=F, visual=vis, process=False)
    return mesh


def export_compound_to_glb(groups: list[BBGroup], atlas_img: Image.Image, dest_glb: Path) -> dict[str, Any]:
    """Export top-level historical places, objects, characters (and the pivoting Yiqi body)
    as distinct named glTF nodes so Three.js can raycast-click every element for
    its `evidenced / inferred / invented` badge AND animate characters + the Yiqi vessel!
    """
    scene = trimesh.Scene()
    node_metadata: list[dict[str, Any]] = []

    for g in groups:
        is_dynamic_char = g.name.startswith("char_")
        has_yiqi_pivot = g.name == "obj_yiqi_vessel"

        if is_dynamic_char:
            # Export each character as an articulated hierarchy:
            #   char_<id> (feet origin, yaw)
            #     ├─ char_<id>_legs  (waist pivot: flared Shenyi skirt & hanging sash)
            #     └─ char_<id>_torso (waist pivot: crossed-collar torso + sash + collar)
            #           ├─ char_<id>_head
            #           ├─ char_<id>_arm_L (shoulder pivot: wide sleeve)
            #           └─ char_<id>_arm_R (shoulder pivot: wide sleeve)
            orig_m = np.array(g.origin, dtype=np.float64) / BB_SCALE
            yaw = math.radians(g.rotation[1])
            cy, sy = math.cos(yaw), math.sin(yaw)
            Mroot = np.array(
                [
                    [cy, 0.0, sy, orig_m[0]],
                    [0.0, 1.0, 0.0, orig_m[1]],
                    [-sy, 0.0, cy, orig_m[2]],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                dtype=np.float64,
            )
            scene.graph.update(frame_to=g.name, frame_from=scene.graph.base_frame, matrix=Mroot)
            legs_g = next(ch for ch in g.children if ch.name.endswith("_legs"))
            torso_g = next(ch for ch in g.children if ch.name.endswith("_torso"))
            sub_groups = [ch for ch in torso_g.children if ch.name.endswith(("_head", "_arm_L", "_arm_R"))]

            legs_mesh = _build_trimesh_from_group(legs_g, atlas_img, local_centered=True)
            legs_local = np.eye(4, dtype=np.float64)
            legs_local[:3, 3] = (np.array(legs_g.origin, dtype=np.float64) - np.array(g.origin, dtype=np.float64)) / BB_SCALE
            scene.add_geometry(
                legs_mesh,
                node_name=legs_g.name,
                geom_name=f"{legs_g.name}_geom",
                parent_node_name=g.name,
                transform=legs_local,
            )

            torso_mesh = _build_trimesh_from_group(
                torso_g, atlas_img, local_centered=True, skip_children={s.name for s in sub_groups}
            )
            torso_local = np.eye(4, dtype=np.float64)
            torso_local[:3, 3] = (np.array(torso_g.origin, dtype=np.float64) - np.array(g.origin, dtype=np.float64)) / BB_SCALE
            scene.add_geometry(
                torso_mesh,
                node_name=torso_g.name,
                geom_name=f"{torso_g.name}_geom",
                parent_node_name=g.name,
                transform=torso_local,
            )

            def add_child_nodes(parent_group: BBGroup, parent_node: str) -> None:
                """Export nested child groups (forearm_L/R under the arms, the held scroll under a forearm) as nodes."""
                for ch in parent_group.children:
                    ch_mesh = _build_trimesh_from_group(
                        ch, atlas_img, local_centered=True, skip_children={c.name for c in ch.children}
                    )
                    ch_local = np.eye(4, dtype=np.float64)
                    ch_local[:3, 3] = (np.array(ch.origin, dtype=np.float64) - np.array(parent_group.origin, dtype=np.float64)) / BB_SCALE
                    scene.add_geometry(
                        ch_mesh,
                        node_name=ch.name,
                        geom_name=f"{ch.name}_geom",
                        parent_node_name=parent_node,
                        transform=ch_local,
                    )
                    add_child_nodes(ch, ch.name)

            for sg in sub_groups:
                sg_mesh = _build_trimesh_from_group(
                    sg, atlas_img, local_centered=True, skip_children={c.name for c in sg.children}
                )
                sg_local = np.eye(4, dtype=np.float64)
                sg_local[:3, 3] = (np.array(sg.origin, dtype=np.float64) - np.array(torso_g.origin, dtype=np.float64)) / BB_SCALE
                scene.add_geometry(
                    sg_mesh,
                    node_name=sg.name,
                    geom_name=f"{sg.name}_geom",
                    parent_node_name=torso_g.name,
                    transform=sg_local,
                )
                add_child_nodes(sg, sg.name)
        elif has_yiqi_pivot:
            # Export static frame + separate pivoting vessel body node (`yiqi_pivoting_body`)
            frame_mesh = _build_trimesh_from_group(
                g, atlas_img, local_centered=False, skip_children={"yiqi_pivoting_body"}
            )
            scene.add_geometry(frame_mesh, node_name=g.name, geom_name=f"{g.name}_geom")

            pivot_grp = next(ch for ch in g.children if ch.name == "yiqi_pivoting_body")
            body_mesh = _build_trimesh_from_group(pivot_grp, atlas_img, local_centered=True)
            porig = np.array(pivot_grp.origin, dtype=np.float64) / BB_SCALE
            rx = math.radians(pivot_grp.rotation[0])
            cx, sx = math.cos(rx), math.sin(rx)
            PM = np.array(
                [
                    [1.0, 0.0, 0.0, porig[0]],
                    [0.0, cx, -sx, porig[1]],
                    [0.0, sx, cx, porig[2]],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                dtype=np.float64,
            )
            scene.add_geometry(
                body_mesh,
                node_name="yiqi_pivoting_body",
                geom_name="yiqi_pivoting_body_geom",
                transform=PM,
            )
        else:
            mesh = _build_trimesh_from_group(g, atlas_img, local_centered=False)
            scene.add_geometry(mesh, node_name=g.name, geom_name=f"{g.name}_geom")

        node_metadata.append(
            {
                "node_name": g.name,
                "evidence_id": g.evidence_id,
                "evidence_status": g.evidence_status,
            }
        )

    dest_glb.parent.mkdir(parents=True, exist_ok=True)
    glb_bytes = scene.export(file_type="glb")
    dest_glb.write_bytes(glb_bytes)
    return {
        "glb_path": str(dest_glb.relative_to(ROOT)),
        "glb_bytes": len(glb_bytes),
        "nodes": node_metadata,
    }


def main() -> int:
    ART_3D_DIR.mkdir(parents=True, exist_ok=True)
    BB_DIR.mkdir(parents=True, exist_ok=True)
    GLB_OUT_DIR.mkdir(parents=True, exist_ok=True)

    atlas_img, atlas_b64 = build_pixel_atlas()
    atlas_path = ART_3D_DIR / "luoyi_pixel_atlas.png"
    atlas_img.save(atlas_path)
    print(f"[atlas] saved {atlas_path.relative_to(ROOT)} ({ATLAS_SIZE}x{ATLAS_SIZE} px)")

    # 1. Save standalone Blockbench (.bbmodel) asset files for desktop editing
    c_grp, c_anim = make_character_group(
        "confucius", "robe_confucius_navy", "face_confucius", "hair_black_cap",
        tall_crown=True, front_tile="front_confucius", hem_tile="hem_confucius", trim_tile="trim_confucius",
    )
    save_bbmodel("confucius.bbmodel", "confucius_kong_qiu", [c_grp], atlas_b64, animations=c_anim)

    l_grp, l_anim = make_character_group(
        "laozi", "robe_laozi_ash", "face_laozi", "hair_white_bun",
        tall_crown=False, holding_scroll=True, front_tile="front_laozi", hem_tile="hem_laozi", trim_tile="trim_laozi",
    )
    save_bbmodel("laozi.bbmodel", "lao_dan_archivist", [l_grp], atlas_b64, animations=l_anim)

    n_grp, n_anim = make_character_group(
        "nangong_jingshu", "robe_nangong_teal", "face_nangong", "hair_black_cap",
        tall_crown=True, scale_h=0.96, front_tile="front_nangong", hem_tile="hem_nangong", trim_tile="trim_nangong",
    )
    save_bbmodel("nangong_jingshu.bbmodel", "nangong_jingshu", [n_grp], atlas_b64, animations=n_anim)

    s_grp, s_anim = make_character_group(
        "servant_boy", "robe_servant_hemp", "face_servant", "hair_black_cap",
        tall_crown=False, scale_h=0.84, front_tile="front_servant", hem_tile="hem_servant", trim_tile="trim_servant",
    )
    save_bbmodel("servant_boy.bbmodel", "chariot_servant_boy", [s_grp], atlas_b64, animations=s_anim)

    save_bbmodel("carriage_two_horses.bbmodel", "lu_carriage_two_horses", [make_carriage_two_horses_group()], atlas_b64)
    save_bbmodel("golden_man.bbmodel", "triple_sealed_golden_man", [make_golden_man_group()], atlas_b64)
    save_bbmodel("yiqi_vessel.bbmodel", "youzuo_yiqi_vessel", [make_yiqi_vessel_group()], atlas_b64)
    save_bbmodel(
        "bamboo_archive_rack.bbmodel",
        "shoucangshi_archive_rack",
        [make_bamboo_archive_group(offset=(0, 0, -24)), make_desk_and_mats_group(offset=(0, 0, 12))],
        atlas_b64,
    )

    # 2. Save full Eastern Zhou compound scene .bbmodel
    compound_groups = build_full_compound_groups()
    full_bb = save_bbmodel("luoyi_ask_rites_scene.bbmodel", "luoyi_ask_rites_scene", compound_groups, atlas_b64)
    print(f"[bbmodel] saved 9 native Blockbench files in {BB_DIR.relative_to(ROOT)} (full scene: {full_bb.stat().st_size // 1024} KB)")

    # 3. Export GLB directly from the Blockbench hierarchy
    glb_dest = GLB_OUT_DIR / "luoyi_scene.glb"
    meta = export_compound_to_glb(compound_groups, atlas_img, glb_dest)
    meta_path = GLB_OUT_DIR / "scene_nodes.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[glb] exported {meta['glb_path']} ({meta['glb_bytes'] // 1024} KB, {len(meta['nodes'])} interactive nodes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
