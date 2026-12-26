"""Build procedural 3D models of Ming Fengtian Hall (1420) and Qing Taihedian (1695).

This is the "agent builds the model in code" route: Blender could not be
downloaded/running on this machine, and no image-to-3D API key was available,
so the halls are constructed parametrically and exported as GLB (glTF binary),
which can be opened in any 3D viewer (including the bundled three.js viewer).

Run from the project root:

    python code/build_3d.py

Outputs (artifacts/3d/, git-ignored because they are generated):
    comparison_scene.glb      both halls side by side at the same scale
    fengtian_1420.glb         Ming Fengtian Hall alone
    taihedian_1695.glb        Qing Taihedian alone
    model_metadata.json       dimensions, assumptions, triangle counts
    textures/plaque_*.png     plaque textures baked into the GLBs

Small copies for the git-tracked viewer are written to research/outputs/3d/
by code/export_viewer_assets.py or by passing --copy-small (below).

Coordinate convention while building: x = east-west (width), y = south-north
(depth; front facade at negative y), z = up, units = metres.  The glTF exporter
converts to Y-up.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts" / "3d"
TEX_DIR = ARTIFACTS / "textures"

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
MATERIALS = {
    "marble": dict(color=[0.87, 0.85, 0.80, 1.0], metallic=0.0, roughness=0.88),
    "marble_dark": dict(color=[0.68, 0.66, 0.62, 1.0], metallic=0.0, roughness=0.85),
    "roof_gold": dict(color=[0.86, 0.52, 0.06, 1.0], metallic=0.25, roughness=0.36, doubleSided=True),
    "roof_ribs": dict(color=[0.93, 0.60, 0.10, 1.0], metallic=0.25, roughness=0.36, doubleSided=True),
    "roof_gold_dark": dict(color=[0.55, 0.30, 0.03, 1.0], metallic=0.30, roughness=0.42, doubleSided=True),
    "wall_red": dict(color=[0.52, 0.06, 0.04, 1.0], metallic=0.0, roughness=0.78),
    "column_red": dict(color=[0.62, 0.06, 0.04, 1.0], metallic=0.0, roughness=0.52),
    "door_red": dict(color=[0.35, 0.035, 0.03, 1.0], metallic=0.0, roughness=0.62),
    "gold": dict(color=[0.92, 0.70, 0.18, 1.0], metallic=0.65, roughness=0.30),
    "paint_blue": dict(color=[0.04, 0.18, 0.33, 1.0], metallic=0.0, roughness=0.72),
    "paint_green": dict(color=[0.05, 0.30, 0.24, 1.0], metallic=0.0, roughness=0.72),
    "ground": dict(color=[0.40, 0.41, 0.42, 1.0], metallic=0.0, roughness=0.96),
    "ground_path": dict(color=[0.55, 0.54, 0.52, 1.0], metallic=0.0, roughness=0.92),
    "bronze": dict(color=[0.25, 0.18, 0.08, 1.0], metallic=0.7, roughness=0.45),
    "figure": dict(color=[0.10, 0.11, 0.14, 1.0], metallic=0.0, roughness=0.8),
    "red_top": dict(color=[0.60, 0.10, 0.06, 1.0], metallic=0.0, roughness=0.55),
}


def pbr_material(name: str) -> PBRMaterial:
    spec = MATERIALS[name]
    kwargs = dict(
        name=name,
        baseColorFactor=spec["color"],
        metallicFactor=spec.get("metallic", 0.0),
        roughnessFactor=spec.get("roughness", 0.7),
        doubleSided=spec.get("doubleSided", False),
    )
    return PBRMaterial(**kwargs)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def box(extents, center):
    m = trimesh.creation.box(extents=extents)
    m.apply_translation(center)
    return m


def cylinder(radius, height, center, axis="z", sections=10):
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    if axis == "x":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    elif axis == "y":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    m.apply_translation(center)
    return m


def tube_between(p1, p2, radius, sections=5):
    p1 = np.asarray(p1, dtype=float)
    p2 = np.asarray(p2, dtype=float)
    v = p2 - p1
    length = float(np.linalg.norm(v))
    if length < 1e-6:
        return None
    m = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v))
    m.apply_translation((p1 + p2) / 2.0)
    return m


def cone_at(base, direction, radius, height, sections=8):
    d = np.asarray(direction, dtype=float)
    d = d / np.linalg.norm(d)
    m = trimesh.creation.cone(radius=radius, height=height, sections=sections)
    m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], d))
    m.apply_translation(base)
    return m


def grid_surface(rows, cols, fn, offset):
    """Build a mesh from fn(t, u) -> (x, y, z), t,u in [0,1].

    rows = number of intervals along t, cols = number of intervals along u.
    """
    verts = []
    for i in range(rows + 1):
        t = i / rows
        for j in range(cols + 1):
            u = 2 * j / cols - 1  # map to [-1, 1] so faces span both sides of the centreline
            verts.append(fn(t, u))
    verts = np.asarray(verts, dtype=float) + np.asarray(offset, dtype=float)
    faces = []
    stride = cols + 1
    for i in range(rows):
        for j in range(cols):
            a = i * stride + j
            b = a + 1
            c = a + stride + 1
            d = a + stride
            faces.append([a, b, c])
            faces.append([a, c, d])
    return trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=False)


# ---------------------------------------------------------------------------
# Roof builders
# ---------------------------------------------------------------------------
def add_upper_roof(b: "HallBuilder", cx, cy, z0, W, D, rise, ridge_len, n_bays_scale=1.0):
    """Double-eave upper roof: curved hip roof with ridge, roofs and ribs."""
    L = float(ridge_len)
    n_across, nt = 20, 6
    curve_pow = 1.35

    # front and back slopes
    for sgn in (-1, 1):
        def fn(t, u, sgn=sgn):
            w = W / 2 * (1 - t) + L / 2 * t
            y = sgn * D / 2 * (1 - t)
            z = rise * (t ** curve_pow)
            return [u * w, y, z]
        b.add("roof_gold", grid_surface(nt, n_across, fn, [cx, cy, z0]))

    # left and right slopes
    for sgn in (-1, 1):
        def fn(t, u, sgn=sgn):
            ymax = D / 2 * (1 - t)
            x = sgn * (W / 2 * (1 - t) + L / 2 * t)
            z = rise * (t ** curve_pow)
            return [x, u * ymax, z]
        b.add("roof_gold", grid_surface(nt, n_across, fn, [cx, cy, z0]))

    # Main ridge
    ridge_z = z0 + rise
    b.box("roof_gold_dark", [L + 1.8, 1.1, 1.25], [cx, cy, ridge_z + 0.45])
    b.box("roof_gold", [L + 1.2, 0.55, 0.25], [cx, cy, ridge_z + 1.15])
    # Ridge-end ornaments (正吻), simplified schematic
    for sx in (-1, 1):
        x = cx + sx * (L / 2 + 0.65)
        b.box("roof_gold_dark", [1.35, 1.05, 2.3], [x, cy, ridge_z + 1.4])
        b.add("roof_gold_dark", cone_at([x, cy, ridge_z + 2.55], [-sx * 0.35, 0, 1], 0.55, 1.5))
        b.box("roof_gold", [0.45, 1.15, 0.55], [x + sx * 0.2, cy, ridge_z + 1.55])

    # Hip ridges and small roof beasts
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts = []
            for s in np.linspace(0.0, 1.0, 7):
                t = 1 - s
                x = sx * (L / 2 * (1 - s) + W / 2 * s)
                y = sy * (D / 2 * s)
                z = rise * (t ** curve_pow) + 0.22
                pts.append([cx + x, cy + y, z0 + z])
            for p, q in zip(pts[:-1], pts[1:]):
                m = tube_between(p, q, 0.30, 6)
                if m is not None:
                    b.add("roof_gold_dark", m)
            for frac in (0.83, 0.865, 0.90, 0.935, 0.968):
                s = frac
                t = 1 - s
                x = sx * (L / 2 * (1 - s) + W / 2 * s)
                y = sy * (D / 2 * s)
                z = rise * (t ** curve_pow) + 0.28
                b.add(
                    "roof_gold_dark",
                    cone_at([cx + x, cy + y, z0 + z], [0, 0, 1], 0.22, 0.72, sections=6),
                )

    # Tile ribs on front and back slopes (visual shorthand for rows of tiles)
    spacing = 1.55 * max(0.7, n_bays_scale)
    n_ribs = max(5, int(W / spacing))
    for sgn in (-1, 1):
        for frac in np.linspace(-0.92, 0.92, n_ribs):
            pts = []
            for t in np.linspace(0.0, 1.0, 6):
                w = W / 2 * (1 - t) + L / 2 * t
                pts.append(
                    [
                        cx + frac * w,
                        cy + sgn * D / 2 * (1 - t),
                        z0 + rise * (t ** curve_pow) + 0.10,
                    ]
                )
            for p, q in zip(pts[:-1], pts[1:]):
                m = tube_between(p, q, 0.115, 4)
                if m is not None:
                    b.add("roof_ribs", m)

    # Upturned corner horns of the upper eave
    for sx in (-1, 1):
        for sy in (-1, 1):
            base = [cx + sx * W / 2, cy + sy * D / 2, z0 + 0.05]
            b.add("roof_gold", cone_at(base, [sx * 0.8, sy * 0.8, 1.0], 0.55, 3.6, sections=8))


def add_skirt_roof(b: "HallBuilder", cx, cy, z0, W1, D1, W2, D2, rise):
    """Lower eave (skirt) roof of a double-eave hall."""
    n_across, nt = 22, 5
    curve_pow = 1.35

    for sgn in (-1, 1):
        def fn(t, u, sgn=sgn):
            w = W1 / 2 * (1 - t) + W2 / 2 * t
            y = sgn * (D1 / 2 * (1 - t) + D2 / 2 * t)
            z = rise * (t ** curve_pow)
            return [u * w, y, z]
        b.add("roof_gold", grid_surface(nt, n_across, fn, [cx, cy, z0]))

    for sgn in (-1, 1):
        def fn(t, u, sgn=sgn):
            ymax = D1 / 2 * (1 - t) + D2 / 2 * t
            x = sgn * (W1 / 2 * (1 - t) + W2 / 2 * t)
            z = rise * (t ** curve_pow)
            return [x, u * ymax, z]
        b.add("roof_gold", grid_surface(nt, n_across, fn, [cx, cy, z0]))

    # Eave trim around the outer rectangle
    corners = [
        (-W1 / 2, -D1 / 2), (W1 / 2, -D1 / 2),
        (W1 / 2, D1 / 2), (-W1 / 2, D1 / 2),
    ]
    for i in range(4):
        p = [cx + corners[i][0], cy + corners[i][1], z0 + 0.18]
        q = [cx + corners[(i + 1) % 4][0], cy + corners[(i + 1) % 4][1], z0 + 0.18]
        m = tube_between(p, q, 0.26, 6)
        if m is not None:
            b.add("roof_gold_dark", m)

    # Corner horns of the lower eave
    for sx in (-1, 1):
        for sy in (-1, 1):
            base = [cx + sx * W1 / 2, cy + sy * D1 / 2, z0 + 0.05]
            b.add("roof_gold", cone_at(base, [sx * 0.85, sy * 0.85, 0.95], 0.62, 4.2, sections=8))

    # Tile ribs: front/back and sides
    n_front = max(6, int(W1 / 2.1))
    for sgn in (-1, 1):
        for frac in np.linspace(-0.93, 0.93, n_front):
            pts = []
            for t in np.linspace(0.0, 1.0, 4):
                w = W1 / 2 * (1 - t) + W2 / 2 * t
                pts.append(
                    [
                        cx + frac * w,
                        cy + sgn * (D1 / 2 * (1 - t) + D2 / 2 * t),
                        z0 + rise * (t ** curve_pow) + 0.10,
                    ]
                )
            for p, q in zip(pts[:-1], pts[1:]):
                m = tube_between(p, q, 0.115, 4)
                if m is not None:
                    b.add("roof_ribs", m)

    n_side = max(4, int(D1 / 2.3))
    for sgn in (-1, 1):
        for frac in np.linspace(-0.9, 0.9, n_side):
            pts = []
            for t in np.linspace(0.0, 1.0, 4):
                ymax = D1 / 2 * (1 - t) + D2 / 2 * t
                pts.append(
                    [
                        cx + sgn * (W1 / 2 * (1 - t) + W2 / 2 * t),
                        cy + frac * ymax,
                        z0 + rise * (t ** curve_pow) + 0.10,
                    ]
                )
            for p, q in zip(pts[:-1], pts[1:]):
                m = tube_between(p, q, 0.115, 4)
                if m is not None:
                    b.add("roof_ribs", m)


# ---------------------------------------------------------------------------
# Plaque texture
# ---------------------------------------------------------------------------
def make_plaque_texture(text: str, filename: str, width=256, height=360) -> Image.Image:
    img = Image.new("RGB", (width, height), (16, 42, 112))
    d = ImageDraw.Draw(img)
    # subtle gradient
    for y in range(height):
        k = y / height
        d.line([(0, y), (width, y)], fill=(int(16 + 8 * k), int(42 + 14 * k), int(112 + 28 * k)))
    gold = (232, 184, 62)
    dark_gold = (150, 105, 25)
    d.rectangle([6, 6, width - 7, height - 7], outline=dark_gold, width=9)
    d.rectangle([17, 17, width - 18, height - 18], outline=gold, width=3)
    # corner ornaments
    for cx, cy in [(23, 23), (width - 24, 23), (23, height - 24), (width - 24, height - 24)]:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=gold)
    font_path = None
    for candidate in ("C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simsun.ttc"):
        if Path(candidate).exists():
            font_path = candidate
            break
    font_size = 84 if len(text) >= 3 else 96
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    # vertical layout: one character per line
    n = len(text)
    total = n * font_size
    top = (height - total) / 2 - 4
    for i, ch in enumerate(text):
        bbox = d.textbbox((0, 0), ch, font=font)
        cw = bbox[2] - bbox[0]
        ch_h = bbox[3] - bbox[1]
        x = (width - cw) / 2 - bbox[0]
        y = top + i * font_size + (font_size - ch_h) / 2 - bbox[1]
        # shadow + fill
        d.text((x + 3, y + 3), ch, font=font, fill=(60, 35, 5))
        d.text((x, y), ch, font=font, fill=gold)
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    img.save(TEX_DIR / filename)
    return img


# ---------------------------------------------------------------------------
# Hall definition + builder
# ---------------------------------------------------------------------------
HALL_SPECS = {
    "ming": {
        "key": "Ming_Fengtian",
        "label_zh": "明·奉天殿（永乐十八年，1420）",
        "label_en": "Ming Fengtian Hall (1420)",
        "name_zh": "奉天殿",
        "W": 95.1,          # 《明世宗实录》卷470: 广三十丈
        "D": 47.55,         # 《明世宗实录》卷470: 深十五丈
        "n_bays": 9,        # 面阔九间
        "n_depth": 5,       # 进深五间
        "terrace_h": 8.13,  # shared three-tier terrace height (documented for Taihedian)
        "body_h": 26.92 * (47.55 / 37.2),  # derived: height not documented, scaled by depth ratio (~34.4 m)
        "col_radius": 0.72,
        "side": "corridors",  # Ming layout: 斜廊 + side pavilions
        "plaque_text": "奉天殿",
        "plaque_size": (3.4, 4.8),
        "height_note": "assumption: 26.92 m × (47.55 / 37.2) = 34.41 m because the 1420 hall's height is not recorded",
    },
    "qing": {
        "key": "Qing_Taihedian",
        "label_zh": "清·太和殿（康熙三十四年重建，1695）",
        "label_en": "Qing Taihedian (1695)",
        "name_zh": "太和殿",
        "W": 63.96,         # 故宫博物院 / 中新社: 横宽63.96m
        "D": 37.2,          # 纵深37.2m
        "n_bays": 11,       # 面阔11间
        "n_depth": 5,       # 进深5间
        "terrace_h": 8.13,  # 三层汉白玉台基
        "body_h": 26.92,    # 故宫博物院: 殿高26.92m, 通高35.05m
        "col_radius": 0.52,
        "side": "firewalls",  # Qing layout: 防火墙 replacing 斜廊
        "plaque_text": "太和殿",
        "plaque_size": (2.9, 4.1),
        "height_note": "documented: 故宫博物院, 殿高26.92m, 通高35.05m",
    },
}


class HallBuilder:
    def __init__(self, spec):
        self.spec = spec
        self.parts: dict[str, list[trimesh.Trimesh]] = {}
        self.plaque_mesh = None
        self.plaque_material = None
        self.cx = 0.0
        self.cy = 0.0
        self.gaps: list[tuple] = []  # for annotations / metadata

    def add(self, mat: str, mesh):
        if mesh is None:
            return
        self.parts.setdefault(mat, []).append(mesh)

    def box(self, mat: str, extents, center):
        self.add(mat, box(extents, center))

    def dims(self):
        p = self.spec
        W, D = p["W"], p["D"]
        body_h = p["body_h"]
        th = p["terrace_h"]
        h_col = 0.40 * body_h
        h_lower = 0.17 * body_h
        h_band = 0.08 * body_h
        h_upper = 0.35 * body_h
        over1 = 3.2 * (W / 63.96) ** 0.35
        over2 = 2.8 * (W / 63.96) ** 0.35
        inset = 5.0 * (W / 63.96) ** 0.35
        W_u, D_u = W - inset, D - inset
        W1, D1 = W + 2 * over1, D + 2 * over1
        W2, D2 = W_u + 2 * over2, D_u + 2 * over2
        z_terr = th
        z_col_top = z_terr + h_col
        z_lower_top = z_col_top + h_lower
        z_band_top = z_lower_top + h_band
        z_ridge = z_band_top + h_upper
        # terrace tiers
        tiers = [
            (W + 40 * (W / 63.96) ** 0.45, D + 36 * (W / 63.96) ** 0.45),
            (W + 30 * (W / 63.96) ** 0.45, D + 26 * (W / 63.96) ** 0.45),
            (W + 20 * (W / 63.96) ** 0.45, D + 16 * (W / 63.96) ** 0.45),
        ]
        return dict(
            W=W, D=D, body_h=body_h, th=th, h_col=h_col, h_lower=h_lower,
            h_band=h_band, h_upper=h_upper, W_u=W_u, D_u=D_u, W1=W1, D1=D1,
            W2=W2, D2=D2, z_terr=z_terr, z_col_top=z_col_top,
            z_lower_top=z_lower_top, z_band_top=z_band_top, z_ridge=z_ridge,
            tiers=tiers,
        )

    def bay_boundaries(self, total, weights):
        s = sum(weights)
        widths = [w / s * total for w in weights]
        edges = [-total / 2]
        for w in widths:
            edges.append(edges[-1] + w)
        return widths, edges

    def build(self):
        p = self.spec
        d = self.dims()
        cx, cy = self.cx, self.cy
        W, D, th = p["W"], p["D"], p["terrace_h"]
        body_h = p["body_h"]
        z_terr = d["z_terr"]

        # ---------------- Terrace (three-tier marble Sumeru platform) ----------------
        n_tiers = 3
        tier_h = th / n_tiers
        for i, (Wt, Dt) in enumerate(d["tiers"]):
            z0 = i * tier_h
            self.add("marble", box([Wt, Dt, tier_h], [cx, cy, z0 + tier_h / 2]))
            # thin projecting rim on the four edges (not a full coplanar slab)
            rim_h = 0.24
            rim_z = z0 + tier_h - rim_h / 2 - 0.02
            for sy in (-1, 1):
                self.add("marble_dark", box([Wt + 0.5, 0.3, rim_h], [cx, cy + sy * Dt / 2, rim_z]))
            for sx in (-1, 1):
                self.add("marble_dark", box([0.3, Dt + 0.5, rim_h], [cx + sx * Wt / 2, cy, rim_z]))
        # Balustrades for each tier
        for i, (Wt, Dt) in enumerate(d["tiers"]):
            ztop = (i + 1) * tier_h
            gap_half = 9.5 if i == n_tiers - 1 else 7.5
            self._add_balustrade(cx, cy, Wt, Dt, ztop, gap_half)

        # Central staircase (ramp + carved imperial way)
        Wt_top, Dt_top = d["tiers"][-1]
        stair_run = 12.0
        stair_w = 18.0
        y_top = cy - Dt_top / 2
        y_bot = y_top - stair_run
        angle = math.atan2(th, stair_run)
        slope_len = math.hypot(stair_run, th)
        mid = [cx, (y_top + y_bot) / 2, th / 2]
        m = box([stair_w, slope_len, 0.5], [0, 0, 0])
        m.apply_transform(trimesh.transformations.rotation_matrix(angle, [1, 0, 0]))
        m.apply_translation(mid)
        self.add("marble", m)
        # central carved ramp (御路) slightly above the stairs
        m2 = box([5.2, slope_len * 1.01, 0.18], [0, 0, 0])
        m2.apply_transform(trimesh.transformations.rotation_matrix(angle, [1, 0, 0]))
        m2.apply_translation([mid[0], mid[1], mid[2] + 0.34])
        self.add("marble_dark", m2)
        # balustrade posts along stair edges
        for sx in (-1, 1):
            for k in range(0, 7):
                f = k / 6
                y = y_bot + (y_top - y_bot) * f
                z = 0.1 + th * f
                x = cx + sx * (stair_w / 2 + 0.25)
                self.add("marble", box([0.36, 0.36, 1.35], [x, y, z + 0.8]))
                self.add("marble", box([0.42, 0.42, 0.22], [x, y, z + 1.55]))
            # rail
            p_bot = [cx + sx * (stair_w / 2 + 0.25), y_bot, 1.25]
            p_top = [cx + sx * (stair_w / 2 + 0.25), y_top, th + 1.25]
            self.add("marble", tube_between(p_bot, p_top, 0.16, 6))

        # ---------------- Hall body ----------------
        # Column grid
        if p["n_bays"] == 11:
            xweights = [0.72, 0.88, 1.0, 1.0, 1.0, 1.45, 1.0, 1.0, 1.0, 0.88, 0.72]
        elif p["n_bays"] == 9:
            xweights = [0.82, 0.95, 1.0, 1.0, 1.45, 1.0, 1.0, 0.95, 0.82]
        else:
            mid = [1.0] * (p["n_bays"] - 1)
            xweights = [0.85] + mid + [0.85]
            xweights[p["n_bays"] // 2] = 1.45
        xw, xe = self.bay_boundaries(W, xweights)
        yw, ye = self.bay_boundaries(D, [0.85, 1.0, 1.3, 1.0, 0.85])

        col_h = d["h_col"] - 1.2
        r = p["col_radius"]
        # Front and back columns
        for side_y in (-1, 1):
            for x in xe:
                self.add("column_red", cylinder(r, col_h, [cx + x, cy + side_y * D / 2, z_terr + col_h / 2], sections=12))
        # Side columns
        for side_x in (-1, 1):
            for y in ye:
                self.add("column_red", cylinder(r, col_h, [cx + side_x * W / 2, cy + y, z_terr + col_h / 2], sections=12))
        # Column bases (white stone plinths)
        for side_y in (-1, 1):
            for x in xe:
                self.add("marble", cylinder(r * 1.5, 0.5, [cx + x, cy + side_y * D / 2, z_terr + 0.25], sections=10))
        for side_x in (-1, 1):
            for y in ye:
                self.add("marble", cylinder(r * 1.5, 0.5, [cx + side_x * W / 2, cy + y, z_terr + 0.25], sections=10))

        # Core walls
        core_W, core_D = W - 2.4, D - 2.4
        self.add("wall_red", box([core_W, core_D, col_h], [cx, cy, z_terr + col_h / 2]))

        # Front doors / lattice panels in each bay
        door_h = col_h * 0.68
        door_bottom = z_terr + 0.55
        # The core wall's front face is at y = -(D-2.4)/2 = -D/2 + 1.2.
        # Keep the door panels 0.04 m in front of it to avoid coplanar faces.
        y_door = cy - D / 2 + 1.08
        for i, (w_bay, x_edge) in enumerate(zip(xw, xe[:-1])):
            xc = cx + x_edge + w_bay / 2
            dw = w_bay * 0.72
            self.add("door_red", box([dw, 0.16, door_h], [xc, y_door, door_bottom + door_h / 2]))
            # gold frame strips + lattice bars
            for zz in (door_bottom + door_h * 0.55, door_bottom + door_h * 0.72, door_bottom + door_h * 0.90):
                self.add("gold", box([dw * 0.9, 0.08, 0.10], [xc, y_door - 0.10, zz]))
            self.add("gold", box([0.10, 0.08, door_h * 0.86], [xc, y_door - 0.10, door_bottom + door_h * 0.55]))
            # threshold
            self.add("marble", box([w_bay * 0.86, 0.55, 0.30], [xc, cy - D / 2 + 0.6, z_terr + 0.15]))

        # Lower bracket band (斗栱 + 彩画), blue base with gold blocks
        band_h = 1.2
        z_band0 = d["z_col_top"] - band_h
        self.add("paint_blue", box([W + 0.6, D + 0.6, band_h], [cx, cy, z_band0 + band_h / 2]))
        self.add("paint_green", box([W + 0.75, D + 0.75, 0.28], [cx, cy, z_band0 + 0.16]))
        self.add("gold", box([W + 0.78, D + 0.78, 0.16], [cx, cy, z_band0 + band_h - 0.12]))
        self._add_gold_blocks(cx, cy, W + 0.72, D + 0.72, z_band0 + band_h * 0.58, spacing=1.35, size=[0.48, 0.16, 0.42])

        # Lower eave roof
        add_skirt_roof(self, cx, cy, d["z_col_top"], d["W1"], d["D1"], d["W_u"], d["D_u"], d["h_lower"])

        # Upper wall / band
        ub_h = d["h_band"]
        self.add("wall_red", box([d["W_u"] - 1.2, d["D_u"] - 1.2, ub_h], [cx, cy, d["z_lower_top"] + ub_h / 2]))
        self.add("paint_blue", box([d["W_u"], d["D_u"], ub_h * 0.86], [cx, cy, d["z_lower_top"] + ub_h * 0.43]))
        self.add("paint_green", box([d["W_u"] + 0.15, d["D_u"] + 0.15, ub_h * 0.22], [cx, cy, d["z_lower_top"] + ub_h * 0.13]))
        self.add("gold", box([d["W_u"] + 0.18, d["D_u"] + 0.18, 0.15], [cx, cy, d["z_band_top"] - 0.13]))
        self._add_gold_blocks(cx, cy, d["W_u"] + 0.12, d["D_u"] + 0.12, d["z_lower_top"] + ub_h * 0.50, spacing=1.25, size=[0.44, 0.15, 0.42])

        # Upper roof
        ridge_len = max(d["W2"] * 0.46, d["W2"] - 0.86 * d["D2"])
        add_upper_roof(self, cx, cy, d["z_band_top"], d["W2"], d["D2"], d["h_upper"], ridge_len, n_bays_scale=W / 63.96)

        # Plaque (textured plane facing the front, under the upper eave)
        pw, ph = p["plaque_size"]
        pxc = cx
        pyc = cy - d["D_u"] / 2 - 1.55  # in front of the lower roof's top edge
        pzc = d["z_band_top"] - 0.35 - ph / 2  # hang below the upper eave, over the upper band
        verts = [
            [pxc - pw / 2, pyc, pzc - ph / 2],
            [pxc + pw / 2, pyc, pzc - ph / 2],
            [pxc + pw / 2, pyc, pzc + ph / 2],
            [pxc - pw / 2, pyc, pzc + ph / 2],
        ]
        faces = [[0, 1, 2], [0, 2, 3]]
        plaque = trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=False)
        tex_name = "plaque_fengtian.png" if p["key"].startswith("Ming") else "plaque_taihedian.png"
        img = make_plaque_texture(p["plaque_text"], tex_name)
        mat = PBRMaterial(
            name="plaque_" + p["key"],
            baseColorTexture=img,
            metallicFactor=0.1,
            roughnessFactor=0.55,
            doubleSided=True,
        )
        plaque.visual = trimesh.visual.TextureVisuals(
            uv=np.asarray([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float), material=mat
        )
        self.plaque_mesh = plaque
        self.plaque_material = mat
        # thin gold plaque frame
        for sx in (-1, 1):
            self.add("gold", box([0.18, 0.18, ph + 0.3], [pxc + sx * (pw / 2 + 0.05), pyc + 0.08, pzc]))
        for sz in (-1, 1):
            self.add("gold", box([pw + 0.3, 0.18, 0.18], [pxc, pyc + 0.08, pzc + sz * (ph / 2 + 0.06)]))

        # ---------------- Side arrangement: Ming 斜廊 vs Qing 防火墙 ----------------
        if p["side"] == "corridors":
            self._add_ming_corridors(cx, cy, W, D, z_terr)
        else:
            self._add_qing_firewalls(cx, cy, W, D, z_terr)

        # ---------------- Courtyard figures & path (per hall) ----------------
        self._add_forecourt(cx, cy, d["tiers"][-1][1], stair_w, stair_run)

    def _add_balustrade(self, cx, cy, Wt, Dt, ztop, gap_half):
        # front/back rails along x
        for sy in (-1, 1):
            y = cy + sy * Dt / 2
            if sy == -1:
                # split around central staircase
                segs = [(-Wt / 2, -gap_half), (gap_half, Wt / 2)]
            else:
                segs = [(-Wt / 2, Wt / 2)]
            for x0, x1 in segs:
                if x1 - x0 < 0.5:
                    continue
                xc = cx + (x0 + x1) / 2
                L = x1 - x0
                self.add("marble", box([L, 0.32, 0.24], [xc, y, ztop + 1.10]))
                self.add("marble", box([L, 0.24, 0.18], [xc, y, ztop + 0.55]))
                n = max(2, int(L / 3.6) + 1)
                for k in range(n):
                    x = cx + x0 + L * k / (n - 1)
                    self.add("marble", box([0.34, 0.34, 1.35], [x, y, ztop + 0.675]))
                    self.add("marble", box([0.42, 0.42, 0.20], [x, y, ztop + 1.45]))
        # side rails along y
        for sx in (-1, 1):
            x = cx + sx * Wt / 2
            self.add("marble", box([0.32, Dt, 0.24], [x, cy, ztop + 1.10]))
            self.add("marble", box([0.24, Dt, 0.18], [x, cy, ztop + 0.55]))
            n = max(2, int(Dt / 3.6) + 1)
            for k in range(n):
                y = cy - Dt / 2 + Dt * k / (n - 1)
                self.add("marble", box([0.34, 0.34, 1.35], [x, y, ztop + 0.675]))
                self.add("marble", box([0.42, 0.42, 0.20], [x, y, ztop + 1.45]))

    def _add_gold_blocks(self, cx, cy, W, D, z, spacing, size):
        nx = max(3, int(W / spacing))
        for i in range(nx):
            x = cx - W / 2 + W * (i + 0.5) / nx
            for sy in (-1, 1):
                self.add("gold", box(size, [x, cy + sy * D / 2, z]))
        ny = max(3, int(D / spacing))
        for i in range(ny):
            y = cy - D / 2 + D * (i + 0.5) / ny
            for sx in (-1, 1):
                self.add("gold", box([size[1], size[0], size[2]], [cx + sx * W / 2, y, z]))

    def _add_ming_corridors(self, cx, cy, W, D, z_terr):
        """Low covered side corridors (斜廊) leading to small side pavilions."""
        corridor_len = 14.0
        corridor_depth = 6.5
        corridor_h = 5.4
        y_corr = cy - D * 0.28
        for sx in (-1, 1):
            x_start = cx + sx * W / 2
            x_end = x_start + sx * corridor_len
            x_mid = (x_start + x_end) / 2
            # floor
            self.add("marble", box([corridor_len, corridor_depth + 1.0, 0.35], [x_mid, y_corr, z_terr + 0.175]))
            # columns two rows
            n_col = 5
            for k in range(n_col):
                xx = x_start + sx * corridor_len * k / (n_col - 1)
                for sy in (-1, 1):
                    self.add("column_red", cylinder(0.34, corridor_h, [xx, y_corr + sy * corridor_depth / 2, z_terr + 0.35 + corridor_h / 2], sections=8))
            # low beams / painted band
            self.add("paint_blue", box([corridor_len, corridor_depth + 0.5, 0.65], [x_mid, y_corr, z_terr + 0.35 + corridor_h - 0.2]))
            # single-eave roof along the corridor
            roof_w = corridor_len + 2 * 1.8
            roof_d = corridor_depth + 2 * 1.8
            rise = 2.2
            L = max(1.0, roof_w - 0.9 * roof_d)
            add_upper_roof(self, x_mid, y_corr, z_terr + 0.35 + corridor_h + 0.15, roof_w, roof_d, rise, L, n_bays_scale=0.45)
            # side pavilion at outer end
            pav_w, pav_d, pav_h = 13.0, 11.0, 7.2
            x_pav = cx + sx * (W / 2 + corridor_len + pav_w / 2 - 0.5)
            self.add("marble", box([pav_w + 2.5, pav_d + 2.5, 0.6], [x_pav, y_corr, z_terr + 0.3]))
            self.add("wall_red", box([pav_w - 1.6, pav_d - 1.6, pav_h], [x_pav, y_corr, z_terr + 0.6 + pav_h / 2]))
            for k in range(4):
                xx = x_pav - pav_w / 2 + pav_w * k / 3
                for sy in (-1, 1):
                    self.add("column_red", cylinder(0.32, pav_h, [xx, y_corr + sy * pav_d / 2, z_terr + 0.6 + pav_h / 2], sections=8))
            self.add("paint_blue", box([pav_w, pav_d, 0.65], [x_pav, y_corr, z_terr + 0.6 + pav_h - 0.1]))
            rw, rd, rrise = pav_w + 3.2, pav_d + 3.2, 4.2
            rl = max(1.0, rw - 0.9 * rd)
            add_upper_roof(self, x_pav, y_corr, z_terr + 0.6 + pav_h + 0.2, rw, rd, rrise, rl, n_bays_scale=0.5)

    def _add_qing_firewalls(self, cx, cy, W, D, z_terr):
        """Tall solid red fire walls with yellow tile caps replacing the Ming corridors."""
        wall_len = 17.0
        wall_h = 8.2
        wall_t = 1.3
        y_wall = cy - D * 0.30
        for sx in (-1, 1):
            x0 = cx + sx * W / 2
            xc = x0 + sx * (wall_len / 2)
            self.add("wall_red", box([wall_len, wall_t, wall_h], [xc, y_wall, z_terr + wall_h / 2]))
            # yellow glazed tile cap (slight double slope suggested by two thin boxes)
            self.add("roof_gold_dark", box([wall_len + 0.8, wall_t + 1.2, 0.42], [xc, y_wall, z_terr + wall_h + 0.23]))
            self.add("roof_gold", box([wall_len + 0.4, wall_t + 0.7, 0.30], [xc, y_wall, z_terr + wall_h + 0.57]))
            # base plinth
            self.add("marble_dark", box([wall_len + 0.4, wall_t + 0.5, 0.5], [xc, y_wall, z_terr + 0.25]))

    def _add_forecourt(self, cx, cy, D_top, stair_w, stair_run):
        # light stone path to the stairs
        y_front = cy - D_top / 2 - stair_run
        path_len = 22.0
        self.add("ground_path", box([stair_w * 0.85, path_len, 0.08], [cx, y_front - path_len / 2, 0.04]))
        # bronze incense burner / turtle / crane as simple schematic silhouettes (Qing sources mention them)
        for sx in (-1, 1):
            # bronze turtle
            bx = cx + sx * 14.5
            by = cy - D_top / 2 - 8.0
            self.add("bronze", box([2.0, 3.2, 0.8], [bx, by, 0.85]))
            self.add("bronze", box([0.9, 0.8, 1.4], [bx, by - 2.1, 1.25]))
            # bronze crane column
            bx2 = cx + sx * 14.5
            by2 = cy - D_top / 2 - 4.5
            self.add("bronze", cylinder(0.18, 2.9, [bx2, by2, 1.45], sections=8))
            self.add("bronze", box([0.6, 0.9, 0.6], [bx2, by2, 3.05]))
        # scale figures (1.7 m tall stylised people)
        for (fx, fy) in [(cx - 12, y_front - 6), (cx + 9, y_front - 3), (cx + 17, y_front - 11), (cx - 20, y_front - 14)]:
            self.add("figure", cylinder(0.26, 1.35, [fx, fy, 0.78], sections=8))
            self.add("figure", trimesh.creation.icosphere(subdivisions=1, radius=0.22))
            # move last sphere: rebuild and translate (simpler)
            self.parts["figure"].pop()
            head = trimesh.creation.icosphere(subdivisions=1, radius=0.21)
            head.apply_translation([fx, fy, 1.62])
            self.add("figure", head)


# ---------------------------------------------------------------------------
# Scene assembly / export
# ---------------------------------------------------------------------------
# trimesh builds z-up (x east, y north, z up); glTF is Y-up.
# Rx(-90 deg): (x, y, z) -> (x, z, -y).
T_GLTF = trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0])


def collect_hall_geometries(b: HallBuilder):
    """Return list of (node_name, trimesh.Trimesh) for one hall, converted to glTF Y-up."""
    out = []
    for mat, meshes in b.parts.items():
        if not meshes:
            continue
        merged = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0].copy()
        merged.apply_transform(T_GLTF)
        merged.visual = trimesh.visual.TextureVisuals(material=pbr_material(mat))
        out.append((f"{b.spec['key']}__{mat}", merged))
    if b.plaque_mesh is not None:
        plaque = b.plaque_mesh.copy()
        plaque.apply_transform(T_GLTF)
        out.append((f"{b.spec['key']}__plaque", plaque))
    return out


def build_hall(key: str, cx=0.0, cy=0.0) -> HallBuilder:
    spec = dict(HALL_SPECS[key])
    spec["key"] = f"{spec['key']}"
    b = HallBuilder(spec)
    b.cx, b.cy = cx, cy
    b.build()
    return b


def make_ground(center_x, center_y, size_x, size_y):
    g = box([size_x, size_y, 0.2], [center_x, center_y, -0.1])
    g.apply_transform(T_GLTF)
    g.visual = trimesh.visual.TextureVisuals(material=pbr_material("ground"))
    return g


def add_scene_nodes(scene: trimesh.Scene, builder: HallBuilder, prefix="", transform=None):
    for name, mesh in collect_hall_geometries(builder):
        node_name = f"{prefix}{name}" if prefix else name
        scene.add_geometry(mesh, node_name=node_name, geom_name=node_name, transform=transform)


def export_single(key: str, filename: str):
    b = build_hall(key)
    scene = trimesh.Scene()
    add_scene_nodes(scene, b)
    # small own ground pad
    d = b.dims()
    Wt = d["tiers"][-1][0] + 20
    Dt = d["tiers"][-1][1] + 30
    ground = make_ground(0, -8, Wt + 50, Dt + 50)
    scene.add_geometry(ground, node_name="Ground", geom_name="Ground")
    out = ARTIFACTS / filename
    scene.export(out)
    return out, b, scene


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--copy-small", action="store_true", help="also copy GLBs <= 6 MB into research/outputs/3d for the committed viewer")
    args = ap.parse_args()
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    # --- single halls ---
    meta = {"project": "明朝奉天殿和清朝太和殿的对比", "units": "metres", "coordinate_system": "internal build: x east-west, y south-north (front at -y), z up; exported GLB: glTF Y-up (x, z_old, -y_old), front faces +Z in three.js", "halls": {}}
    for key, fn in (("ming", "fengtian_1420.glb"), ("qing", "taihedian_1695.glb")):
        out, b, scene = export_single(key, fn)
        d = b.dims()
        tri_count = sum(len(m.faces) for _, m in collect_hall_geometries(b)) + 12
        meta["halls"][key] = {
            **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in HALL_SPECS[key].items() if k not in ("key",)},
            "built_width_m": round(d["W"], 3),
            "built_depth_m": round(d["D"], 3),
            "terrace_height_m": round(d["th"], 3),
            "body_height_m": round(d["body_h"], 3),
            "total_height_m": round(d["z_ridge"], 3),
            "upper_roof_eave_m": [round(d["W2"], 2), round(d["D2"], 2)],
            "lower_roof_eave_m": [round(d["W1"], 2), round(d["D1"], 2)],
            "terrace_tiers_m": [[round(a, 2), round(bb, 2)] for a, bb in d["tiers"]],
            "glb": fn,
            "triangles": int(tri_count) if tri_count else None,
            "glb_bytes": out.stat().st_size,
        }
        print("wrote", out, out.stat().st_size, "bytes", "tris", tri_count)

    # --- comparison scene: both at the same scale, side by side ---
    ming = build_hall("ming", cx=-66.0, cy=-4.0)
    qing = build_hall("qing", cx=66.0, cy=-4.0)
    scene = trimesh.Scene()
    add_scene_nodes(scene, ming)
    add_scene_nodes(scene, qing)
    ground = make_ground(-4.0, -6.0, 290.0, 130.0)
    scene.add_geometry(ground, node_name="Site__Ground", geom_name="Site__Ground")
    # a subtle dividing strip and a 20 m scale line on the ground
    strip = box([0.6, 96.0, 0.08], [0.0, -6.0, 0.05])
    strip.apply_transform(T_GLTF)
    strip.visual = trimesh.visual.TextureVisuals(material=pbr_material("marble_dark"))
    scene.add_geometry(strip, node_name="Site__Divider", geom_name="Site__Divider")
    out = ARTIFACTS / "comparison_scene.glb"
    scene.export(out)
    meta["comparison_scene"] = {
        "glb": "comparison_scene.glb",
        "glb_bytes": out.stat().st_size,
        "positions_x_m": {"Ming_Fengtian": -66.0, "Qing_Taihedian": 66.0},
        "note": "Both halls are placed at the same scale (1 unit = 1 m).",
    }
    print("wrote", out, out.stat().st_size, "bytes")

    meta_path = ARTIFACTS / "model_metadata.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", meta_path)

    if args.copy_small:
        import shutil

        dst = ROOT / "research" / "outputs" / "3d"
        dst.mkdir(parents=True, exist_ok=True)
        for name in ("comparison_scene.glb", "fengtian_1420.glb", "taihedian_1695.glb"):
            src = ARTIFACTS / name
            if src.stat().st_size <= 6 * 1024 * 1024:
                shutil.copy2(src, dst / name)
                print("copied", name, "to", dst)
            else:
                print("too large to copy:", name, src.stat().st_size)


if __name__ == "__main__":
    main()
