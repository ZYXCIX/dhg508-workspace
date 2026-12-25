"""
Build Blockbench (.bbmodel) source models for the Week 09 cast.

Run:
  python code/blockbench/build_models.py

Outputs:
  code/blockbench/cast_texture.png
  code/blockbench/kongzi.bbmodel
  code/blockbench/laozi.bbmodel
  code/blockbench/shu.bbmodel
  code/blockbench/cast.bbmodel
  code/blockbench/gate.bbmodel      # 一 · 鲁城门
  code/blockbench/road.bbmodel      # 二 · 宋郑之野
  code/blockbench/archive.bbmodel   # 三 · 守藏室
  code/blockbench/court.bbmodel     # 四 · 庭院弈棋
  code/blockbench/river.bbmodel     # 五 · 洛邑河边

The .bbmodel files are native Blockbench projects with an embedded 64x64
texture atlas. Open cast.bbmodel first to see the three characters together,
then gate/road/archive/court/river for the five sets.
"""

from __future__ import annotations

import base64
import io
import json
import random
import uuid
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TEXTURE = HERE / "cast_texture.png"

# 8 x 8 patches in a 64 x 64 atlas.
PATCHES = [
    "#c99668",  # 0 skin
    "#b07f52",  # 1 skin shadow
    "#1c1a18",  # 2 hair / ink
    "#2a2622",  # 3 hair highlight
    "#2f4256",  # 4 kong robe
    "#263646",  # 5 kong robe dark
    "#9e3d2f",  # 6 kong trim
    "#7a5a3c",  # 7 lao robe
    "#654a32",  # 8 lao robe dark
    "#3a2f26",  # 9 lao trim
    "#e8e0cc",  # 10 white beard / paper
    "#cfc6b0",  # 11 white shadow
    "#5a5a50",  # 12 shu robe
    "#4a4a42",  # 13 shu robe dark
    "#3a3a32",  # 14 shu trim
    "#d8b45a",  # 15 gold
    "#6f9a6a",  # 16 jade
    "#17130f",  # 17 ink / eyes
    "#7a6a3a",  # 18 bronze
    "#d9a066",  # 19 skin light
    "#b04a38",  # 20 red highlight
    "#f0e8d8",  # 21 paper highlight
    "#8a6440",  # 22 wood
    "#c8a566",  # 23 board
    # --- environment palette (added for the five-scene sets) ---
    "#7c7464",  # 24 stone
    "#655e50",  # 25 stone dark
    "#948b78",  # 26 stone light
    "#8a6a4a",  # 27 earth
    "#6e5238",  # 28 earth dark
    "#66744a",  # 29 grass
    "#4c5a36",  # 30 grass dark
    "#3a5a68",  # 31 water
    "#5a7c88",  # 32 water light
    "#243c48",  # 33 water deep
    "#4a4a52",  # 34 roof tile
    "#5e5e68",  # 35 roof tile light
    "#cbbd9e",  # 36 plaster
    "#b0a184",  # 37 plaster dark
    "#4a3524",  # 38 timber
    "#60482f",  # 39 timber light
    "#b39a66",  # 40 bamboo slip
    "#8f7a4a",  # 41 bamboo dark
    "#a8905e",  # 42 mat
    "#8a7448",  # 43 mat dark
    "#d98a3a",  # 44 lantern paper
    "#ffd27a",  # 45 flame
    "#8f3b2e",  # 46 red cloth
    "#dfe6d8",  # 47 moon
    "#6a4a30",  # 48 horse
    "#523720",  # 49 horse dark
    "#2e2a26",  # 50 ink wash
    "#3a3a42",  # 51 roof ridge
    "#8a8a5a",  # 52 reed
    "#66703c",  # 53 reed dark
    "#7e9aa4",  # 54 water glow
]


def rgb(hex_value: str) -> tuple[int, int, int]:
    h = hex_value.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(hex_value: str, factor: float) -> tuple[int, int, int]:
    r, g, b = rgb(hex_value)
    return tuple(max(0, min(255, round(v * (1 + factor)))) for v in (r, g, b))


def make_texture() -> str:
    """Draw a 64x64 pixel atlas and return it as a data URL."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rnd = random.Random(1909)

    for i, base in enumerate(PATCHES):
        x = (i % 8) * 8
        y = (i // 8) * 8
        d.rectangle([x, y, x + 7, y + 7], fill=base)

        if i in (0, 1, 19):  # skin
            for _ in range(5):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, -0.10) + (255,))
        elif i in (4, 5, 7, 8, 12, 13):  # robes
            for yy in range(1, 8, 3):
                d.line([x, y + yy, x + 7, y + yy], fill=shade(base, -0.08) + (255,))
            for xx in range(2, 8, 4):
                d.line([x + xx, y, x + xx, y + 7], fill=shade(base, 0.06) + (255,))
        elif i in (2, 3):  # hair
            for xx in range(1, 8, 2):
                d.line([x + xx, y + 1, x + xx, y + 6], fill=shade(base, 0.14) + (255,))
        elif i in (10, 11):  # beard / paper
            for yy in range(2, 8, 3):
                d.line([x + 1, y + yy, x + 6, y + yy], fill=shade(base, -0.07) + (255,))
        elif i in (6, 9, 14, 20):  # trim
            d.line([x, y + 1, x + 7, y + 1], fill=shade(base, 0.14) + (255,))
            d.line([x, y + 6, x + 7, y + 6], fill=shade(base, -0.12) + (255,))
        elif i == 15:  # gold
            d.point((x + 2, y + 2), fill=(255, 238, 170, 255))
            d.point((x + 5, y + 5), fill=(150, 110, 40, 255))
        elif i == 16:  # jade
            d.point((x + 3, y + 3), fill=(210, 245, 210, 255))
        elif i in (24, 25, 26):  # stone / paving
            for _ in range(14):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, rnd.choice([-0.16, -0.08, 0.09])) + (255,))
            d.line([x, y + 7, x + 7, y + 7], fill=shade(base, -0.2) + (255,))
        elif i in (27, 28):  # earth / mud
            for _ in range(18):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, rnd.choice([-0.18, 0.10, 0.04])) + (255,))
        elif i in (29, 30):  # grass
            for _ in range(16):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, rnd.choice([-0.18, 0.14])) + (255,))
            for xx in (1, 4, 6):
                d.line([x + xx, y + 7, x + xx, y + 5], fill=shade(base, 0.16) + (255,))
        elif i in (31, 32, 33, 54):  # water
            for yy in range(0, 8, 2):
                d.line([x, y + yy + 1, x + 7, y + yy + 1], fill=shade(base, 0.12) + (255,))
            for _ in range(6):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, -0.14) + (255,))
        elif i in (34, 35):  # roof tiles
            for yy in range(0, 8, 2):
                d.line([x, y + yy, x + 7, y + yy], fill=shade(base, -0.22) + (255,))
            for xx in range(0, 8, 2):
                d.point((x + xx, y + 1), fill=shade(base, 0.16) + (255,))
        elif i in (36, 37):  # plaster
            for _ in range(12):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, rnd.choice([-0.07, 0.06])) + (255,))
            d.line([x, y + 5, x + 7, y + 5], fill=shade(base, -0.10) + (255,))
        elif i in (38, 39):  # timber grain
            for yy in (1, 4, 6):
                d.line([x, y + yy, x + 7, y + yy], fill=shade(base, rnd.choice([-0.14, 0.12])) + (255,))
        elif i in (40, 41):  # bamboo slips
            for xx in (0, 3, 6):
                d.line([x + xx, y, x + xx, y + 7], fill=shade(base, -0.14) + (255,))
            d.line([x, y + 3, x + 7, y + 3], fill=shade(base, 0.10) + (255,))
        elif i in (42, 43):  # woven mat
            for xx in range(0, 8, 3):
                d.line([x + xx, y, x + xx, y + 7], fill=shade(base, -0.12) + (255,))
            for yy in range(1, 8, 3):
                d.line([x, y + yy, x + 7, y + yy], fill=shade(base, 0.10) + (255,))
        elif i == 44:  # lantern paper
            for _ in range(10):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=(255, 210, 140, 255))
        elif i == 45:  # flame
            d.rectangle([x + 2, y + 1, x + 5, y + 6], fill=(255, 236, 170, 255))
            d.rectangle([x + 3, y + 4, x + 4, y + 7], fill=(255, 168, 70, 255))
        elif i == 46:  # red cloth
            d.line([x, y + 2, x + 7, y + 2], fill=shade(base, 0.16) + (255,))
            d.line([x, y + 6, x + 7, y + 6], fill=shade(base, -0.16) + (255,))
        elif i == 47:  # moon
            for _ in range(4):
                px, py = x + 1 + rnd.randrange(6), y + 1 + rnd.randrange(6)
                d.point((px, py), fill=shade(base, -0.06) + (255,))
        elif i in (48, 49):  # horse coat
            for _ in range(16):
                px, py = x + rnd.randrange(8), y + rnd.randrange(8)
                d.point((px, py), fill=shade(base, rnd.choice([-0.16, 0.12])) + (255,))
        elif i == 50:  # ink wash
            for yy in (2, 5):
                d.line([x, y + yy, x + 7, y + yy], fill=shade(base, -0.10) + (255,))
        elif i == 51:  # roof ridge
            d.line([x, y, x + 7, y + 7], fill=shade(base, 0.12) + (255,))
        elif i in (52, 53):  # reeds
            for xx in (1, 3, 5, 7):
                d.line([x + xx, y + 7, x + xx, y + 2], fill=shade(base, 0.14) + (255,))

    img.save(TEXTURE)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def patch_uv(index: int) -> list[int]:
    x = (index % 8) * 8
    y = (index // 8) * 8
    return [x, y, x + 8, y + 8]


def uid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "week09/blockbench/" + key))


PALETTES = {
    "kongzi": {"robe": 4, "dark": 5, "trim": 6, "hair": 2, "beard": 2, "brow": 2, "cap": "kong", "long": True},
    "laozi": {"robe": 7, "dark": 8, "trim": 9, "hair": 10, "beard": 10, "brow": 11, "cap": "lao", "long": True},
    "shu": {"robe": 12, "dark": 13, "trim": 14, "hair": 2, "beard": None, "brow": 2, "cap": "shu", "long": False},
}


def make_character(kind: str, ox: float = 0.0, combined: bool = False) -> tuple[list[dict], list[dict]]:
    P = PALETTES[kind]
    skin, skin_shadow = 0, 1
    gold, jade, ink, paper = 15, 16, 17, 21
    elements: list[dict] = []
    groups: dict[str, list[str]] = {"legs": [], "body": [], "armL": [], "armR": [], "head": []}

    def cube(name: str, f, t, patch: int, group: str):
        key = f"{kind}/{name}" if not combined else f"cast/{kind}/{name}"
        u = uid(key)
        display_name = f"{kind}/{name}" if combined else name
        faces = {
            face: {"uv": patch_uv(patch), "texture": 0}
            for face in ("north", "east", "south", "west", "up", "down")
        }
        elements.append({
            "name": display_name,
            "box_uv": False,
            "rescale": False,
            "locked": False,
            "light_emission": 0,
            "render_order": "default",
            "allow_mirror_modeling": True,
            "from": [round(f[0] + ox, 3), f[1], f[2]],
            "to": [round(t[0] + ox, 3), t[1], t[2]],
            "autouv": 0,
            "color": 0,
            "origin": [round(ox, 3), 0, 0],
            "faces": faces,
            "type": "cube",
            "uuid": u,
            "inflate": 0,
        })
        groups[group].append(u)

    # legs and feet
    cube("leg_l", (-4, 0, -2), (0, 12, 2), P["dark"], "legs")
    cube("leg_r", (0, 0, -2), (4, 12, 2), P["robe"], "legs")
    cube("foot_l", (-4, 0, -3), (0, 2, 3), ink, "legs")
    cube("foot_r", (0, 0, -3), (4, 2, 3), ink, "legs")

    # robe / tunic
    if P["long"]:
        cube("skirt", (-5, 2, -3), (5, 12, 3), P["robe"], "body")
        cube("bixi", (-1.5, 4, -3.6), (1.5, 13, -3.1), P["trim"], "body")
    else:
        cube("tunic", (-4.5, 6, -2.8), (4.5, 12, 2.8), P["robe"], "body")

    cube("body", (-5, 12, -3), (5, 24, 3), P["robe"], "body")
    cube("sash", (-5.2, 11.4, -3.2), (5.2, 13.4, 3.2), P["trim"], "body")
    cube("buckle", (-1.2, 12.0, -3.55), (1.2, 13.2, -3.15), gold, "body")
    cube("collar_l", (-3.5, 21, -3.2), (-1, 24, -2.9), paper, "body")
    cube("collar_r", (1, 21, -3.2), (3.5, 24, -2.9), P["trim"], "body")
    if P["long"]:
        cube("jade", (3.6, 11, -3.55), (4.4, 12.8, -3.1), jade, "body")

    # arms, cuffs, hands
    cube("arm_l", (-8, 12, -2.5), (-5, 24, 2.5), P["dark"], "armL")
    cube("cuff_l", (-8.2, 12, -2.7), (-4.8, 14, 2.7), P["trim"], "armL")
    cube("hand_l", (-7.5, 10, -2), (-5.5, 13, 2), skin, "armL")
    cube("arm_r", (5, 12, -2.5), (8, 24, 2.5), P["robe"], "armR")
    cube("cuff_r", (4.8, 12, -2.7), (8.2, 14, 2.7), P["trim"], "armR")
    cube("hand_r", (5.5, 10, -2), (7.5, 13, 2), skin, "armR")

    # head, hair, face
    cube("head", (-4, 24, -4), (4, 32, 4), skin, "head")
    cube("hair_top", (-4.2, 31, -4.2), (4.2, 32.6, 4.2), P["hair"], "head")
    cube("hair_back", (-4.2, 24, -4.4), (4.2, 31, -3.6), P["hair"], "head")
    cube("ear_l", (-4.4, 26, -1), (-4, 28, 1), skin_shadow, "head")
    cube("ear_r", (4, 26, -1), (4.4, 28, 1), skin_shadow, "head")
    # Minecraft 8x8 head grid: 2x1 eyes (outer white, inner 1x1 pupil), 2x1 nose & blocky mouth
    cube("eye_l", (-3.0, 27.5, 3.92), (-1.0, 28.5, 4.18), paper, "head")
    cube("eye_r", (1.0, 27.5, 3.92), (3.0, 28.5, 4.18), paper, "head")
    cube("pupil_l", (-2.0, 27.5, 4.16), (-1.0, 28.5, 4.28), ink, "head")
    cube("pupil_r", (1.0, 27.5, 4.16), (2.0, 28.5, 4.28), ink, "head")
    cube("nose", (-1.0, 26.5, 3.92), (1.0, 27.5, 4.28), skin_shadow, "head")
    cube("mouth", (-1.0, 25.4, 3.92), (1.0, 26.3, 4.20), ink, "head")
    # mouth corners lift or drop to make smiles and frowns readable
    cube("mouth_corner_l", (-1.6, 25.4, 3.95), (-1.0, 26.0, 4.18), ink, "head")
    cube("mouth_corner_r", (1.0, 25.4, 3.95), (1.6, 26.0, 4.18), ink, "head")
    # eyebrows: the only face parts meant to move for expressions
    cube("brow_l", (-3.1, 28.8, 4.02), (-1.0, 29.4, 4.28), P["brow"], "head")
    cube("brow_r", (1.0, 28.8, 4.02), (3.1, 29.4, 4.28), P["brow"], "head")

    if kind != "shu":
        cube("moustache_l", (-2.5, 26.4, 3.9), (-0.5, 27.2, 4.4), P["beard"], "head")
        cube("moustache_r", (0.5, 26.4, 3.9), (2.5, 27.2, 4.4), P["beard"], "head")

    if P["beard"] is not None:
        if kind == "laozi":
            cube("beard_main", (-2.5, 18.5, 3.7), (2.5, 25.5, 4.6), P["beard"], "head")
            cube("beard_low", (-1.5, 15.5, 3.8), (1.5, 19, 4.4), 11, "head")
        else:
            cube("beard", (-2, 22.5, 3.8), (2, 25.2, 4.4), P["beard"], "head")

    # caps
    if P["cap"] == "kong":
        cube("cap_base", (-4.5, 32, -4.5), (4.5, 35, 4.5), ink, "head")
        cube("cap_top", (-3.5, 35, -3.5), (3.5, 36, 3.5), ink, "head")
        cube("cap_brim", (-5.5, 32, -5.5), (5.5, 33, 5.5), ink, "head")
        cube("cap_pin", (-0.3, 33.1, 4.6), (0.3, 33.8, 5.0), gold, "head")
    elif P["cap"] == "lao":
        cube("cap_base", (-4.5, 32, -4.5), (4.5, 34, 4.5), P["trim"], "head")
        cube("cap_flap_l", (-5, 30.5, -4), (-4.5, 34, 4), P["trim"], "head")
        cube("cap_flap_r", (4.5, 30.5, -4), (5, 34, 4), P["trim"], "head")
        # back flap: covers the white hair panel from behind, leaving the nape hair visible
        cube("cap_back", (-4.6, 27.5, -5.0), (4.6, 33.5, -4.3), P["trim"], "head")
        cube("cap_pin", (-0.3, 34.1, 4.6), (0.3, 34.8, 5.0), gold, "head")
    else:
        cube("cloth", (-4.2, 32.4, -4.2), (4.2, 34, 4.2), P["trim"], "head")
        cube("cloth_knot", (-1, 31.5, -4.8), (1, 33, -4.2), P["trim"], "head")

    group_order = [
        ("legs", (0, 0, 0)),
        ("body", (0, 12, 0)),
        ("armL", (-6, 24, 0)),
        ("armR", (6, 24, 0)),
        ("head", (0, 24, 0)),
    ]
    outliner = []
    for name, origin in group_order:
        outliner.append({
            "name": name,
            "origin": [round(origin[0] + ox, 3), origin[1], origin[2]],
            "color": 0,
            "uuid": uid(f"{kind}/group/{name}" + ("/cast" if combined else "")),
            "export": True,
            "mirror_uv": False,
            "isOpen": True,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "children": groups[name],
        })
    return elements, outliner


def make_seated(kind: str) -> tuple[list[dict], list[dict]]:
    """Turn the standing model into a simple cross-legged seated variant."""
    P = PALETTES[kind]
    elements, outliner = make_character(kind)
    removed = {"leg_l", "leg_r", "foot_l", "foot_r", "skirt", "tunic", "bixi"}
    elements = [e for e in elements if e["name"] not in removed]
    for e in elements:
        e["from"][1] -= 4
        e["to"][1] -= 4

    live = {e["uuid"] for e in elements}
    groups = {g["name"]: g for g in outliner}
    for g in outliner:
        g["children"] = [u for u in g["children"] if u in live]
        if g["name"] in ("body", "head", "armL", "armR"):
            g["origin"][1] -= 4
        if g["name"] == "legs":
            g["origin"][1] = 0

    def new_cube(name: str, f, t, patch: int, group: str):
        u = uid(f"seated/{kind}/{name}")
        faces = {
            face: {"uv": patch_uv(patch), "texture": 0}
            for face in ("north", "east", "south", "west", "up", "down")
        }
        elements.append({
            "name": f"seated/{name}",
            "box_uv": False,
            "rescale": False,
            "locked": False,
            "light_emission": 0,
            "render_order": "default",
            "allow_mirror_modeling": True,
            "from": list(f),
            "to": list(t),
            "autouv": 0,
            "color": 0,
            "origin": [0, 0, 0],
            "faces": faces,
            "type": "cube",
            "uuid": u,
            "inflate": 0,
        })
        groups[group]["children"].append(u)

    # folded lap, knees and hem
    new_cube("lap", (-6, 0, -3.5), (6, 8, 3.5), P["robe"], "body")
    new_cube("knee_l", (-9, 0, -2.5), (-3, 6, 5), P["dark"], "legs")
    new_cube("knee_r", (3, 0, -2.5), (9, 6, 5), P["robe"], "legs")
    new_cube("hem", (-8, 0, -3), (8, 2, 3), P["trim"], "body")
    return elements, outliner


# ---------------------------------------------------------------------------
# Environment sets for the five scenes of 适周.
# One unit = one pixel of the cast models; a standing figure is ~32 units tall.
# Each set is its own .bbmodel so it can be opened and edited in Blockbench.
# ---------------------------------------------------------------------------

def B(cubes, name, f, t, patch, group="architecture"):
    lo = [min(a, b) for a, b in zip(f, t)]
    hi = [max(a, b) for a, b in zip(f, t)]
    cubes.append((name, lo, hi, patch, group))


def tree(c, x, z, height=54, spread=18):
    B(c, "trunk", (x - 3, 0, z - 3), (x + 3, height * 0.6, z + 3), 38, "plants")
    B(c, "trunk_top", (x - 2, height * 0.6, z - 2), (x + 2, height * 0.72, z + 2), 39, "plants")
    layers = [
        (height * 0.58, height * 0.78, spread, 30),
        (height * 0.72, height * 0.90, spread * 0.78, 29),
        (height * 0.84, height, spread * 0.52, 30),
    ]
    for i, (y0, y1, s, patch) in enumerate(layers):
        B(c, f"canopy_{i}", (x - s, y0, z - s), (x + s, y1, z + s), patch, "plants")


def wheel(c, x, z):
    B(c, "wheel_rim", (x - 1.4, 1, z - 8), (x + 1.4, 17, z + 8), 38, "props")
    B(c, "wheel_spoke", (x - 1.6, 5, z - 4), (x + 1.6, 13, z + 4), 39, "props")
    B(c, "wheel_hub", (x - 2.0, 8, z - 1.5), (x + 2.0, 11, z + 1.5), 18, "props")


def cart(c, x, z, broken=False, canopy=True):
    B(c, "cart_bed", (x - 12, 12, z - 14), (x + 12, 16, z + 14), 38, "props")
    B(c, "cart_rail_l", (x - 12, 16, z - 14), (x - 10, 21, z + 14), 39, "props")
    B(c, "cart_rail_r", (x + 10, 16, z - 14), (x + 12, 21, z + 14), 39, "props")
    B(c, "cart_back", (x - 12, 16, z + 12), (x + 12, 21, z + 14), 38, "props")
    wheel(c, x - 13.5, z)
    if broken:
        # the left wheel has come off and leans against the roadside
        B(c, "wheel_off", (x + 20, 0, z + 16), (x + 23, 15, z + 31), 38, "props")
        B(c, "axle_stub", (x - 15, 12, z - 1.5), (x - 12, 14, z + 1.5), 39, "props")
        B(c, "cart_prop", (x - 14, 12, z - 2), (x - 12, 30, z + 2), 38, "props")
    else:
        wheel(c, x + 13.5, z)
        B(c, "shaft_l", (x - 9, 14, z - 32), (x - 7, 16, z - 14), 39, "props")
        B(c, "shaft_r", (x + 7, 14, z - 32), (x + 9, 16, z - 14), 39, "props")
    if canopy:
        for dx in (-12, 10):
            for dz in (-13, 11):
                B(c, "canopy_post", (x + dx, 12, z + dz), (x + dx + 2, 27, z + dz + 2), 38, "props")
        B(c, "canopy_roof", (x - 14, 27, z - 16), (x + 14, 30, z + 16), 46, "props")
        B(c, "canopy_top", (x - 10, 30, z - 12), (x + 10, 32, z + 12), 46, "props")


def horse(c, x, z):
    B(c, "horse_body", (x - 5, 14, z - 9), (x + 5, 24, z + 9), 48, "props")
    B(c, "horse_neck", (x - 3, 22, z - 16), (x + 3, 31, z - 8), 48, "props")
    B(c, "horse_head", (x - 3, 26, z - 23), (x + 3, 33, z - 15), 48, "props")
    B(c, "horse_muzzle", (x - 2, 26, z - 26), (x + 2, 30, z - 22), 49, "props")
    B(c, "horse_mane", (x - 1, 30, z - 16), (x + 1, 33, z - 8), 49, "props")
    B(c, "horse_tail", (x - 1, 16, z + 9), (x + 1, 27, z + 13), 49, "props")
    for dx, dz in ((-4, -6), (4, -6), (-4, 6), (4, 6)):
        B(c, "horse_leg", (x + dx - 1.2, 0, z + dz - 1.5), (x + dx + 1.2, 15, z + dz + 1.5), 49, "props")


def gate_cubes():
    c = []
    B(c, "ground", (-150, -2, -60), (150, 0, 160), 27, "ground")
    B(c, "street", (-34, 0, -34), (34, 0.8, 160), 26, "ground")
    B(c, "rut_l", (-13, 0.8, -34), (-11, 0.95, 160), 28, "ground")
    B(c, "rut_r", (11, 0.8, -34), (13, 0.95, 160), 28, "ground")

    # city wall with a gate opening
    for x0, x1 in ((-150, -18), (18, 150)):
        B(c, "wall", (x0, 0, -58), (x1, 46, -34), 24, "architecture")
        x = x0 + 4
        while x < x1 - 6:
            B(c, "merlon", (x, 46, -56), (x + 6, 52, -36), 25, "architecture")
            x += 12
    B(c, "gate_lintel", (-18, 38, -58), (18, 46, -34), 24, "architecture")
    B(c, "gate_trim", (-20, 36, -60), (20, 40, -32), 26, "architecture")
    B(c, "gate_post_l", (-20, 0, -60), (-16, 40, -32), 38, "architecture")
    B(c, "gate_post_r", (16, 0, -60), (20, 40, -32), 38, "architecture")

    # gate tower
    B(c, "tower_floor", (-32, 46, -64), (32, 50, -28), 38, "architecture")
    for x in (-28, -10, 10, 28):
        for z in (-60, -32):
            B(c, "tower_post", (x - 1.5, 50, z - 1.5), (x + 1.5, 70, z + 1.5), 39, "architecture")
    B(c, "tower_panel", (-26, 50, -60), (26, 64, -58), 36, "architecture")
    B(c, "tower_panel_f", (-26, 50, -34), (26, 64, -32), 36, "architecture")
    B(c, "tower_panel_l", (-28, 50, -58), (-26, 64, -34), 37, "architecture")
    B(c, "tower_panel_r", (26, 50, -58), (28, 64, -34), 37, "architecture")
    B(c, "tower_rail", (-30, 64, -62), (30, 66, -30), 38, "architecture")
    B(c, "roof_low", (-40, 70, -70), (40, 74, -22), 34, "architecture")
    B(c, "roof_high", (-34, 74, -64), (34, 78, -28), 35, "architecture")
    B(c, "roof_ridge", (-4, 78, -66), (4, 81, -26), 51, "architecture")

    # banners
    for x in (-48, 48):
        B(c, "pole", (x - 1, 0, -22), (x + 1, 38, -20), 38, "props")
        B(c, "flag", (x + 1, 28, -21), (x + 11, 37, -19), 46, "props")

    tree(c, -58, 32, 58, 20)
    tree(c, 56, 40, 52, 17)

    cart(c, -30, 52)
    horse(c, -38, 18)
    horse(c, -22, 18)
    return c


def road_cubes():
    c = []
    B(c, "ground", (-130, -2, -150), (130, 0, 130), 27, "ground")
    B(c, "road", (-17, 0, -150), (17, 0.6, 130), 28, "ground")
    B(c, "rut_l", (-10, 0.6, -150), (-8, 0.75, 130), 27, "ground")
    B(c, "rut_r", (8, 0.6, -150), (10, 0.75, 130), 27, "ground")
    for x, z in ((13, 34), (-12, 16), (19, -8), (-6, -34), (-20, -62)):
        B(c, "puddle", (x - 5, 0.1, z - 3), (x + 5, 0.35, z + 3), 32, "ground")

    tree(c, 38, -14, 74, 26)
    tree(c, -46, -46, 48, 16)
    B(c, "branch", (18, 0, -8), (34, 4, -2), 38, "plants")

    cart(c, -24, 16, broken=True)
    B(c, "rock_1", (-4, 0, -10), (2, 5, -4), 25, "props")
    B(c, "rock_2", (26, 0, 20), (31, 4, 25), 24, "props")
    B(c, "rock_3", (-30, 0, 44), (-25, 6, 39), 26, "props")

    # low pixel hills closing the horizon
    for x0, x1, h in ((-130, -48, 26), (-52, 4, 40), (8, 66, 30), (70, 130, 22)):
        B(c, "hill", (x0, -2, -138), (x1, h, -112), 30, "ground")
        B(c, "hill_top", (x0 + 8, h - 2, -136), (x1 - 8, h + 4, -116), 29, "ground")

    B(c, "milestone", (22, 0, -52), (26, 12, -48), 26, "props")
    return c


def archive_cubes():
    c = []
    W, Z0, Z1, H = 40, -60, 100, 52
    B(c, "floor", (-W, -0.6, Z0 - 2), (W, 0, Z1 + 2), 38, "ground")
    B(c, "rug", (-18, 0, -11), (18, 0.25, 11), 42, "ground")

    # back wall around a large paper window
    B(c, "wall_l", (-W, 0, Z0 - 2), (-10, H, Z0), 36, "architecture")
    B(c, "wall_r", (10, 0, Z0 - 2), (W, H, Z0), 36, "architecture")
    B(c, "wall_low", (-10, 0, Z0 - 2), (10, 20, Z0), 36, "architecture")
    B(c, "wall_high", (-10, 42, Z0 - 2), (10, H, Z0), 36, "architecture")
    B(c, "window_paper", (-10, 20, Z0 - 1.4), (10, 42, Z0 - 1), 21, "architecture")
    for i in range(-9, 10, 2):
        B(c, "lattice_v", (i - 0.3, 20, Z0 - 1.2), (i + 0.3, 42, Z0 - 0.9), 38, "architecture")
    for j in range(21, 42, 2):
        B(c, "lattice_h", (-10, j - 0.3, Z0 - 1.2), (10, j + 0.3, Z0 - 0.9), 38, "architecture")

    B(c, "side_l", (-W, 0, Z0), (-W + 2, H, Z1), 36, "architecture")
    B(c, "side_r", (W - 2, 0, Z0), (W, H, Z1), 36, "architecture")
    B(c, "ceiling", (-W, H, Z0 - 2), (W, H + 1, Z1 + 2), 38, "architecture")
    for z in range(Z0, Z1, 12):
        B(c, "beam_z", (-W, H - 1, z), (W, H, z + 1), 39, "architecture")
    for x in range(-W + 4, W, 12):
        B(c, "beam_x", (x, H - 1, Z0), (x + 1, H, Z1), 39, "architecture")

    # timber pillars with stone bases
    for x in (-26, 26):
        for z in (-44, 44):
            B(c, "pillar_base", (x - 4.5, 0, z - 4.5), (x + 4.5, 2, z + 4.5), 24, "architecture")
            B(c, "pillar", (x - 1.5, 2, z - 1.5), (x + 1.5, H - 1, z + 1.5), 38, "architecture")

    # shelves: two long bays on each side wall
    def shelf(cx, z0, z1):
        side = 1 if cx < 0 else -1
        B(c, "shelf_back", (cx - 1, 0, z0), (cx + 1, 40, z1), 38, "props")
        for y in (5, 12, 19, 26, 33):
            B(c, "shelf_board", (cx - 1.6, y, z0 - 0.5), (cx + 1.6, y + 0.6, z1 + 0.5), 39, "props")
            for i in range(12):
                z = z0 + 1 + i * 2.0
                h = 2 + ((i * 5) % 4) * 0.4
                x0 = cx + side * 0.4
                x1 = cx + side * 1.6
                B(c, "slip", (min(x0, x1), y + 0.6, z), (max(x0, x1), y + 0.6 + h, z + 1.4),
                  10 if i % 4 == 0 else 40, "props")

    shelf(-36, -50, -24)
    shelf(-36, -6, 20)
    shelf(36, -50, -24)
    shelf(36, -6, 20)

    # hanging scrolls on the side walls and above the window
    for x, z in ((-39.6, -2), (39.6, 28)):
        B(c, "scroll_rod", (x - 0.4, 36, z - 4), (x + 0.4, 37, z + 4), 38, "props")
        B(c, "scroll", (x - 0.3, 25, z - 3.5), (x + 0.3, 36, z + 3.5), 21, "props")
    B(c, "scroll_back", (-4, 44, Z0 + 0.4), (4, 51, Z0 + 0.7), 21, "props")

    # low cabinet under the window
    B(c, "cabinet", (-10, 0, Z0 + 1), (10, 7, Z0 + 4.5), 38, "props")
    B(c, "cabinet_top", (-10.5, 7, Z0 + 0.6), (10.5, 7.8, Z0 + 5), 39, "props")
    B(c, "cabinet_door_l", (-9.4, 1, Z0 + 4.5), (-0.6, 6, Z0 + 4.9), 22, "props")
    B(c, "cabinet_door_r", (0.6, 1, Z0 + 4.5), (9.4, 6, Z0 + 4.9), 22, "props")
    B(c, "ding", (-3, 7.8, Z0 + 1.6), (3, 10.6, Z0 + 4.2), 18, "props")
    B(c, "ding_leg_l", (-2.4, 7.2, Z0 + 2.4), (-1.8, 7.8, Z0 + 3.4), 18, "props")
    B(c, "ding_leg_r", (1.8, 7.2, Z0 + 2.4), (2.4, 7.8, Z0 + 3.4), 18, "props")

    # low table with a bronze lamp
    B(c, "table_top", (-8, 8, -5), (8, 9, 5), 22, "props")
    for x in (-6.5, 6.5):
        for z in (-3.5, 3.5):
            B(c, "table_leg", (x - 0.4, 0, z - 0.4), (x + 0.4, 8, z + 0.4), 38, "props")
    B(c, "lamp_base", (-1.4, 9, -1.4), (1.4, 10.7, 1.4), 18, "props")
    B(c, "lamp_cup", (-1.1, 10.7, -1.1), (1.1, 11.3, 1.1), 18, "props")
    B(c, "lamp_flame", (-0.5, 11.3, -0.5), (0.5, 12.7, 0.5), 45, "props")
    B(c, "water_pot", (-7.4, 9, 1.6), (-6, 10.3, 3), 18, "props")
    B(c, "slip_stack", (4.6, 9, -4.2), (6.2, 9.8, -2.6), 40, "props")

    for x in (-12, 12):
        B(c, "mat", (x - 5.5, 0, -4.5), (x + 5.5, 0.3, 4.5), 42, "props")

    # hanging lanterns light the aisles
    for x in (-24, 24):
        z = 12
        B(c, "lantern_chain", (x - 0.2, 41, z - 0.2), (x + 0.2, H, z + 0.2), 38, "props")
        B(c, "lantern_cap", (x - 1.8, 40, z - 1.8), (x + 1.8, 41, z + 1.8), 18, "props")
        B(c, "lantern_body", (x - 1.5, 34, z - 1.5), (x + 1.5, 40, z + 1.5), 44, "props")
        B(c, "lantern_base", (x - 1.8, 33, z - 1.8), (x + 1.8, 34, z + 1.8), 18, "props")

    B(c, "doorframe_l", (-W, 0, Z1 - 2), (-22, 36, Z1), 38, "architecture")
    B(c, "doorframe_r", (22, 0, Z1 - 2), (W, 36, Z1), 38, "architecture")
    B(c, "door_lintel", (-W, 36, Z1 - 2), (W, H, Z1), 38, "architecture")
    return c


GO_POSITION = [
    (3, 3, "b"), (13, 3, "w"), (3, 13, "b"), (13, 13, "w"),
    (8, 3, "b"), (8, 13, "w"), (3, 8, "b"), (13, 8, "w"),
    (6, 6, "b"), (10, 10, "w"), (10, 6, "b"), (6, 10, "w"),
    (5, 2, "b"), (11, 3, "w"), (2, 5, "b"), (2, 11, "w"),
    (14, 5, "b"), (14, 11, "w"), (8, 8, "b"), (9, 9, "w"),
]


def court_cubes():
    c = []
    B(c, "ground", (-70, -0.5, -70), (70, 0, 92), 26, "ground")
    for i in range(-60, 61, 12):
        B(c, "seam_x", (i - 0.3, 0, -70), (i + 0.3, 0.08, 92), 25, "ground")
        B(c, "seam_z", (-70, 0, i - 0.3), (70, 0.08, i + 0.3), 25, "ground")

    # courtyard walls, open on the camera side
    B(c, "wall_back", (-70, 0, -66), (70, 30, -60), 36, "architecture")
    B(c, "wall_l", (-70, 0, -60), (-64, 30, 84), 36, "architecture")
    B(c, "wall_r", (64, 0, -60), (70, 30, 84), 36, "architecture")
    for x in range(-66, 70, 12):
        B(c, "wall_cap", (x, 30, -67), (x + 12, 32, -59), 34, "architecture")
    B(c, "gate_l", (-70, 0, 78), (-14, 32, 84), 36, "architecture")
    B(c, "gate_r", (14, 0, 78), (70, 32, 84), 36, "architecture")
    B(c, "gate_top", (-14, 26, 78), (14, 34, 84), 34, "architecture")

    # back corridor
    for x in (-42, -21, 21, 42):
        B(c, "pillar", (x - 3, 0, -56), (x + 3, 30, -50), 38, "architecture")
    B(c, "corridor_beam", (-48, 30, -58), (48, 33, -48), 39, "architecture")
    B(c, "corridor_roof", (-52, 33, -60), (52, 36, -46), 34, "architecture")

    tree(c, -48, -46, 62, 19)
    B(c, "planter", (-60, 0, -58), (-36, 4, -34), 24, "architecture")

    # go table
    B(c, "table_top", (-15, 6, -15), (15, 8, 15), 38, "props")
    for x in (-12, 12):
        for z in (-12, 12):
            B(c, "table_leg", (x - 1, 0, z - 1), (x + 1, 6, z + 1), 39, "props")
    B(c, "board", (-13, 8, -13), (13, 9.6, 13), 23, "props")
    for i in range(17):
        p = -12 + i * 1.5
        B(c, "grid_x", (p - 0.09, 9.6, -12), (p + 0.09, 9.66, 12), 50, "props")
        B(c, "grid_z", (-12, 9.6, p - 0.09), (12, 9.66, p + 0.09), 50, "props")
    for i, j in ((3, 3), (13, 3), (3, 13), (13, 13), (8, 8)):
        x, z = -12 + i * 1.5, -12 + j * 1.5
        B(c, "star", (x - 0.4, 9.66, z - 0.4), (x + 0.4, 9.8, z + 0.4), 50, "props")
    for i, j, color in GO_POSITION:
        x, z = -12 + i * 1.5, -12 + j * 1.5
        B(c, "stone", (x - 0.7, 9.66, z - 0.7), (x + 0.7, 10.4, z + 0.7),
          17 if color == "b" else 10, "props")
    # the red ring marks the last move (white 9,9), flat on the board
    lx, lz = -12 + 9 * 1.5, -12 + 9 * 1.5
    B(c, "last_n", (lx - 0.95, 9.66, lz - 0.95), (lx + 0.95, 9.78, lz - 0.75), 20, "props")
    B(c, "last_s", (lx - 0.95, 9.66, lz + 0.75), (lx + 0.95, 9.78, lz + 0.95), 20, "props")
    B(c, "last_e", (lx + 0.75, 9.66, lz - 0.75), (lx + 0.95, 9.78, lz + 0.75), 20, "props")
    B(c, "last_w", (lx - 0.95, 9.66, lz - 0.75), (lx - 0.75, 9.78, lz + 0.75), 20, "props")
    B(c, "bowl_b", (-16, 6, 8), (-13.5, 7.4, 10.5), 18, "props")
    B(c, "bowl_w", (13.5, 6, -10.5), (16, 7.4, -8), 18, "props")

    B(c, "mat_near", (-7, 0, 16), (7, 0.3, 26), 42, "props")
    B(c, "mat_far", (-7, 0, -26), (7, 0.3, -16), 42, "props")
    B(c, "mat_west", (-26, 0, -7), (-17, 0.3, 7), 42, "props")
    B(c, "mat_east", (17, 0, -7), (26, 0.3, 7), 42, "props")
    B(c, "teapot", (10, 0, 18), (13, 3, 21), 18, "props")

    for x in (-56, 56):
        B(c, "lantern_post", (x - 1, 0, 40), (x + 1, 26, 42), 38, "props")
        B(c, "lantern", (x - 3, 26, 37), (x + 3, 32, 43), 44, "props")
    return c


def river_cubes():
    c = []
    B(c, "bank", (-140, -1, 4), (140, 0, 140), 27, "ground")
    B(c, "grass_edge", (-140, -0.2, 4), (140, 0.4, 14), 29, "ground")
    B(c, "water", (-160, -1.2, -150), (160, -0.7, 6), 31, "ground")
    B(c, "water_deep", (-160, -1.3, -150), (160, -0.9, -40), 33, "ground")
    B(c, "shore_stone", (-140, 0, 2), (140, 1.2, 6), 25, "ground")

    # reeds along the bank
    for x in range(-120, 121, 14):
        B(c, "reed", (x - 2, 0, 8), (x + 2, 12 + abs(x) % 3 * 2, 11), 52, "plants")
        B(c, "reed_dark", (x + 3, 0, 6), (x + 5, 8, 9), 53, "plants")

    # willows leaning over the water
    for wx, wz in ((-52, 2), (-74, 0), (58, 3)):
        B(c, "willow_trunk", (wx - 3, 0, wz - 2), (wx + 3, 34, wz + 4), 38, "plants")
        B(c, "willow_top", (wx - 8, 34, wz - 6), (wx + 10, 40, wz + 6), 30, "plants")
        for i in range(7):
            sx = wx - 10 + i * 3
            B(c, "willow_strand", (sx, 18, wz + 4), (sx + 1, 38, wz + 5), 29, "plants")

    # moon glow is added by the page; keep the box out of the set

    # far city wall of 洛邑
    B(c, "city_wall", (54, 0, -104), (142, 26, -94), 25, "architecture")
    B(c, "city_tower", (88, 26, -108), (108, 42, -90), 24, "architecture")
    B(c, "city_roof", (84, 42, -110), (112, 46, -88), 34, "architecture")

    # small ferry
    B(c, "boat_hull", (14, -1, -40), (34, 4, -28), 38, "props")
    B(c, "boat_side", (14, 2, -30), (34, 5, -28), 39, "props")
    B(c, "boat_pole", (30, 4, -36), (32, 30, -34), 38, "props")
    return c


def make_set(name: str, cubes: list[tuple]) -> tuple[list[dict], list[dict]]:
    elements: list[dict] = []
    groups: dict[str, list[str]] = {}
    seen: dict[str, int] = {}
    for cname, lo, hi, patch, group in cubes:
        n = seen.get(cname, 0)
        seen[cname] = n + 1
        u = uid(f"set/{name}/{cname}/{n}")
        faces = {
            face: {"uv": patch_uv(patch), "texture": 0}
            for face in ("north", "east", "south", "west", "up", "down")
        }
        elements.append({
            "name": cname if n == 0 else f"{cname}_{n}",
            "box_uv": False,
            "rescale": False,
            "locked": False,
            "light_emission": 0,
            "render_order": "default",
            "allow_mirror_modeling": True,
            "from": [round(v, 3) for v in lo],
            "to": [round(v, 3) for v in hi],
            "autouv": 0,
            "color": 0,
            "origin": [0, 0, 0],
            "faces": faces,
            "type": "cube",
            "uuid": u,
            "inflate": 0,
        })
        groups.setdefault(group, []).append(u)

    order = [g for g in ("ground", "architecture", "props", "plants") if g in groups]
    outliner = [{
        "name": g,
        "origin": [0, 0, 0],
        "color": 0,
        "uuid": uid(f"set/{name}/group/{g}"),
        "export": True,
        "mirror_uv": False,
        "isOpen": True,
        "locked": False,
        "visibility": True,
        "autouv": 0,
        "children": groups[g],
    } for g in order]
    return elements, outliner


SETS = {
    "gate": gate_cubes,
    "road": road_cubes,
    "archive": archive_cubes,
    "court": court_cubes,
    "river": river_cubes,
}


def make_model(name: str, elements: list[dict], outliner: list[dict], texture: str) -> dict:
    return {
        "meta": {
            "format_version": "4.10",
            "model_format": "free",
            "box_uv": False,
        },
        "name": name,
        "model_identifier": "",
        "visible_box": [1, 1, 0],
        "variable_placeholders": "",
        "variable_placeholder_buttons": [],
        "resolution": {"width": 64, "height": 64},
        "elements": elements,
        "outliner": outliner,
        "textures": [{
            "path": "",
            "name": "cast_texture.png",
            "folder": "",
            "namespace": "",
            "id": "0",
            "width": 64,
            "height": 64,
            "uv_width": 64,
            "uv_height": 64,
            "particle": False,
            "render_mode": "default",
            "visible": True,
            "mode": "bitmap",
            "saved": False,
            "uuid": uid("texture/" + name),
            "source": texture,
        }],
        "animations": [],
    }


def write_model(name: str, elements: list[dict], outliner: list[dict], texture: str):
    path = HERE / f"{name}.bbmodel"
    path.write_text(json.dumps(make_model(name, elements, outliner, texture), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {path.relative_to(HERE.parent.parent)}  ({len(elements)} cubes)")


def main():
    texture = make_texture()
    print(f"wrote {TEXTURE.relative_to(HERE.parent.parent)}")

    for kind in ("kongzi", "laozi", "shu"):
        elements, outliner = make_character(kind)
        write_model(kind, elements, outliner, texture)
        seated_elements, seated_outliner = make_seated(kind)
        write_model(f"{kind}_seated", seated_elements, seated_outliner, texture)

    # Combined line-up for Blockbench inspection.
    all_elements: list[dict] = []
    cast_groups = []
    offsets = {"kongzi": -24.0, "laozi": 0.0, "shu": 24.0}
    for kind, ox in offsets.items():
        elements, _ = make_character(kind, ox=ox, combined=True)
        all_elements.extend(elements)
        cast_groups.append({
            "name": kind,
            "origin": [ox, 0, 0],
            "color": 0,
            "uuid": uid(f"cast/group/{kind}"),
            "export": True,
            "mirror_uv": False,
            "isOpen": True,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "children": [e["uuid"] for e in elements],
        })
    write_model("cast", all_elements, cast_groups, texture)

    # five environment sets of 适周
    for name, builder in SETS.items():
        elements, outliner = make_set(name, builder())
        write_model(name, elements, outliner, texture)


if __name__ == "__main__":
    main()
