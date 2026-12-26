"""Build procedural 3D models of Ming Fengtian Hall (1420) and Qing Taihedian (1695).

The geometry is generated parametrically in Python/trimesh and exported as GLB
(glTF binary).  It can be opened in any 3D viewer (the bundled three.js viewer)
and imported into Blender (see code/blender_scene.py for the .blend + Cycles
preview route).

Run from the project root:

    python code/build_3d.py [--copy-small]

Outputs (artifacts/3d/, git-ignored because they are generated):
    comparison_scene.glb      both halls side by side at the same scale
    fengtian_1420.glb         Ming Fengtian Hall alone
    taihedian_1695.glb        Qing Taihedian alone
    model_metadata.json       dimensions, assumptions, triangle counts
    textures/plaque_*.png     plaque textures baked into the GLBs:
                              - Ming: traditional Kai script 奉天殿, 回纹 border
                              - Qing: 满汉合璧如意云纹斗匾 (viewer-left Chinese,
                                viewer-right vertical Manchu amba hūwaliyambure deyen)
    textures/door_leaf.png, textures/door_transom.png
                              four-leaf 隔扇门 + 横披窗 textures (lattice, medallion)
    textures/manchu_taihedian_vertical.png
                              transparent Manchu column rendered with headless
                              Edge/Chromium + Mongolian Baiti (Pillow here has
                              no Raqm/HarfBuzz shaping)

The Manchu column needs Playwright + Microsoft Edge (or a cached PNG); all
other text is drawn with Pillow using Windows fonts (STKAITI for the plaques).

Coordinate convention while building: x = east-west (width), y = south-north
(depth; front facade at negative y), z = up, units = metres.  The glTF exporter
converts to Y-up via Rx(-90°).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont, ImageFilter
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
    "door_red": dict(color=[0.42, 0.055, 0.04, 1.0], metallic=0.0, roughness=0.58),
    "plaque_red": dict(color=[0.55, 0.07, 0.045, 1.0], metallic=0.0, roughness=0.55),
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
# Manchu inscription (rendered by Chromium/Edge with Mongolian Baiti shaping)
# ---------------------------------------------------------------------------
# Manchu name of 太和殿 after the Qianlong re-standardisation:
# "amba hvwaliyambure deyen" (The Paper 2020, citing 程缙 2008; also Möllendorff
# "amba hūwaliyambure deyen" on the English Wikipedia / Brill).
# Unicode: ᠠᠮᠪᠠ ᡥᡡᠸᠠᠯᡳᠶᠠᠮᠪᡠᡵᡝ ᡩᡝᠶᡝᠨ
MANCHU_TEXT = "\u1820\u182E\u182A\u1820 \u1865\u1861\u1838\u1820\u182F\u1873\u1836\u1820\u182E\u182A\u1860\u1837\u185D \u1869\u185D\u1836\u185D\u1828"
MANCHU_PNG = TEX_DIR / "manchu_taihedian_vertical.png"
_MANCHU_IMG = None
_EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def ensure_manchu_png():
    """Render the vertical Manchu column to a transparent PNG using Chromium (Edge).

    Pillow on this machine has no Raqm/HarfBuzz, so it cannot shape Manchu.
    Headless Edge (Playwright) shapes it correctly with the Windows font
    'Mongolian Baiti' (monbaiti.ttf) using CSS writing-mode: vertical-lr.
    """
    global _MANCHU_IMG
    if _MANCHU_IMG is not None:
        return _MANCHU_IMG
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    html = f"""<html><head><style>
html,body{{margin:0;background:transparent}}
#m{{font-family:'Mongolian Baiti','Noto Sans Mongolian',monospace;font-size:150px;
    color:#e8bd4a;writing-mode:vertical-lr;display:inline-block;line-height:1.0;
    padding:8px;white-space:nowrap;}}
</style></head><body><div id="m">{MANCHU_TEXT}</div></body></html>"""
    try:
        from playwright.sync_api import sync_playwright

        edge = next((p for p in _EDGE_CANDIDATES if Path(p).exists()), None)
        with sync_playwright() as pw:
            launch_kwargs = {"headless": True}
            if edge:
                launch_kwargs["executable_path"] = edge
            browser = pw.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": 520, "height": 1800}, device_scale_factor=2)
            page.set_content(html)
            page.wait_for_timeout(400)
            page.locator("#m").screenshot(path=str(MANCHU_PNG), omit_background=True)
            browser.close()
        img = Image.open(MANCHU_PNG).convert("RGBA")
        bbox = img.getchannel("A").getbbox()
        if bbox:
            img = img.crop(bbox)
        # trim a little of the transparent margin
        img.save(MANCHU_PNG)
    except Exception as exc:  # pragma: no cover - fallback to cached asset
        if MANCHU_PNG.exists():
            img = Image.open(MANCHU_PNG).convert("RGBA")
        else:
            raise RuntimeError(
                "Could not render the Manchu column with Edge/Playwright and no cached "
                f"asset at {MANCHU_PNG}: {exc}"
            ) from exc
    _MANCHU_IMG = img
    return img


# ---------------------------------------------------------------------------
# Traditional ornament / plaque / door textures (Pillow)
# ---------------------------------------------------------------------------
GOLD = (232, 188, 78)
GOLD_LIGHT = (248, 218, 128)
GOLD_DARK = (158, 111, 34)
BLUE_DARK = (13, 34, 92)
BLUE_MID = (22, 55, 132)
TEXT_SHADOW = (54, 30, 6)
# Door palette is brighter than the plaque gold so the fine lattice still reads
# at full-building viewing distance (the doors sit in the shadow under the eaves).
FRAME_RED = (162, 46, 34)
FRAME_RED_DARK = (104, 26, 18)
PANEL_RED = (138, 36, 25)
BACK_DARK = (64, 19, 14)


def _find_font():
    for candidate in (
        "C:/Windows/Fonts/STKAITI.TTF",  # 华文楷体 — brush-style regular script
        "C:/Windows/Fonts/simkai.ttf",
        "C:/Windows/Fonts/STZHONGS.TTF",
        "C:/Windows/Fonts/simsun.ttc",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def _draw_chinese_char(d, ch, cx, cy, font, gold=GOLD_LIGHT, shadow=TEXT_SHADOW):
    bbox = d.textbbox((0, 0), ch, font=font)
    cw, ch_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = cx - cw / 2 - bbox[0]
    y = cy - ch_h / 2 - bbox[1]
    d.text((x + 4, y + 4), ch, font=font, fill=shadow)
    d.text((x, y), ch, font=font, fill=gold, stroke_width=1, stroke_fill=GOLD_DARK)


def _draw_meander(d, x0, y0, length, band, color, width, vertical=False):
    u = band * 1.25
    n = max(1, int(length / u))
    pts = [(0.10, 0.86), (0.10, 0.14), (0.90, 0.14), (0.90, 0.68),
           (0.36, 0.68), (0.36, 0.40), (0.66, 0.40)]
    for i in range(n):
        o = i * u
        if not vertical:
            coords = [(x0 + o + px * u, y0 + py * band) for px, py in pts]
        else:
            coords = [(x0 + px * band, y0 + o + py * u) for px, py in pts]
        d.line(coords, fill=color, width=width, joint="curve")


def _draw_ruyi(d, cx, cy, s, color=GOLD, width=3):
    """Stylised 如意云头 / cloud-scroll motif drawn from arcs."""
    d.arc([cx - 1.15 * s, cy - 0.55 * s, cx - 0.05 * s, cy + 0.45 * s], 110, 330, fill=color, width=width)
    d.arc([cx + 0.05 * s, cy - 0.55 * s, cx + 1.15 * s, cy + 0.45 * s], 210, 70, fill=color, width=width)
    d.arc([cx - 0.48 * s, cy - 1.05 * s, cx + 0.48 * s, cy - 0.05 * s], 180, 360, fill=color, width=width)
    d.arc([cx - 0.34 * s, cy - 0.02 * s, cx + 0.34 * s, cy + 0.78 * s], 0, 360, fill=color, width=width)
    d.arc([cx - 0.92 * s, cy + 0.05 * s, cx - 0.42 * s, cy + 0.55 * s], 0, 300, fill=color, width=width)
    d.arc([cx + 0.42 * s, cy + 0.05 * s, cx + 0.92 * s, cy + 0.55 * s], 240, 180, fill=color, width=width)


def _make_plaque_border(img, band=22, inset=8, meander=True):
    """Draw a traditional gold 回纹 / cloud border on a blue plaque panel."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    # outer dark bevel and double gold line
    d.rectangle([inset, inset, W - 1 - inset, H - 1 - inset], outline=GOLD_DARK, width=9)
    d.rectangle([inset + 6, inset + 6, W - 7 - inset, H - 7 - inset], outline=GOLD, width=3)
    if meander:
        bx = inset + 12
        by = inset + 12
        bandw = band - 4
        # four runs of key-fret (回纹)
        _draw_meander(d, bx + bandw, by, W - 2 * (bx + bandw), bandw, GOLD, 3, vertical=False)
        _draw_meander(d, bx + bandw, H - by - bandw, W - 2 * (bx + bandw), bandw, GOLD, 3, vertical=False)
        _draw_meander(d, bx, by + bandw, H - 2 * (by + bandw), bandw, GOLD, 3, vertical=True)
        _draw_meander(d, W - bx - bandw, by + bandw, H - 2 * (by + bandw), bandw, GOLD, 3, vertical=True)
        # corner ruyi motifs
        for cx, cy in ((bx + bandw * 0.6, by + bandw * 0.6),
                       (W - bx - bandw * 0.6, by + bandw * 0.6),
                       (bx + bandw * 0.6, H - by - bandw * 0.6),
                       (W - bx - bandw * 0.6, H - by - bandw * 0.6)):
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=GOLD)
    inner = inset + 12 + band + 4
    d.rectangle([inner, inner, W - 1 - inner, H - 1 - inner], outline=GOLD, width=3)
    d.rectangle([inner + 5, inner + 5, W - 6 - inner, H - 6 - inner], outline=GOLD_DARK, width=2)
    # inner corner cloud curls
    m = inner + 20
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        cx = m if sx > 0 else W - m
        cy = m if sy > 0 else H - m
        _draw_ruyi(d, cx, cy, 13, color=GOLD, width=2)
    return inner + 12


def _blue_gradient(W, H):
    img = Image.new("RGB", (W, H), BLUE_DARK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / max(1, H - 1)
        d.line([(0, y), (W, y)],
               fill=(int(BLUE_DARK[0] + (BLUE_MID[0] - BLUE_DARK[0]) * k),
                     int(BLUE_DARK[1] + (BLUE_MID[1] - BLUE_DARK[1]) * k),
                     int(BLUE_DARK[2] + (BLUE_MID[2] - BLUE_DARK[2]) * k)))
    # subtle vertical silk-like streaks
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(0, W, 7):
        od.line([(x, 0), (x, H)], fill=(255, 255, 255, 6), width=1)
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def make_plaque_texture(text: str, filename: str, style: str = "ming") -> Image.Image:
    """Draw a traditional vertical plaque texture.

    style == 'ming' : single column of Chinese characters in traditional/Kai
                      calligraphy (奉天殿; glyph forms are identical in simplified
                      and traditional scripts, so the difference is calligraphic
                      style rather than character shape).
    style == 'qing' : Qing 满汉合璧 panel — Chinese on the viewer's left, Manchu
                      on the viewer's right (The Paper 2020: 匾上左满右汉，从匾额
                      自身角度；观者视角即左汉右满).
    """
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    font_path = _find_font()
    if style == "qing":
        W, H = 420, 512
        img = _blue_gradient(W, H)
        find = _make_plaque_border(img, band=18, inset=6, meander=True)
        d = ImageDraw.Draw(img)
        # Chinese column on the viewer's left
        cn_font = ImageFont.truetype(font_path, 124) if font_path else ImageFont.load_default()
        spacing = 132
        top = (H - spacing * len(text)) / 2 + spacing / 2
        cx_cn = W * 0.355
        for i, ch in enumerate(text):
            _draw_chinese_char(d, ch, cx_cn, top + i * spacing, cn_font)
        # Manchu column on the viewer's right
        mpng = ensure_manchu_png()
        target_h = int(H * 0.775)
        target_w = max(1, int(mpng.width * target_h / mpng.height))
        mpng_r = mpng.resize((target_w, target_h), Image.LANCZOS)
        # soft dark shadow then gold glyphs
        sh = Image.new("RGBA", mpng_r.size, (40, 22, 4, 0))
        sh.putalpha(mpng_r.getchannel("A").point(lambda a: int(a * 0.65)))
        cx_m = int(W * 0.715)
        y_m = (H - target_h) // 2
        x_m = cx_m - target_w // 2
        img.paste(sh, (x_m + 3, y_m + 3), sh)
        img.paste(mpng_r, (x_m, y_m), mpng_r)
    else:
        W, H = 384, 540
        img = _blue_gradient(W, H)
        find = _make_plaque_border(img, band=22, inset=8, meander=True)
        d = ImageDraw.Draw(img)
        cn_font = ImageFont.truetype(font_path, 130) if font_path else ImageFont.load_default()
        spacing = 136
        top = (H - spacing * len(text)) / 2 + spacing / 2
        for i, ch in enumerate(text):
            _draw_chinese_char(d, ch, W / 2, top + i * spacing, cn_font)
    img.save(TEX_DIR / filename)
    return img


# ---------------------------------------------------------------------------
# Door textures: 隔扇门 (lattice doors) and 横披窗 (transom lattice)
# ---------------------------------------------------------------------------
DOOR_PALETTE = dict(
    frame=FRAME_RED,
    frame_dark=FRAME_RED_DARK,
    panel=PANEL_RED,
    back=BACK_DARK,
    gold=GOLD,
    gold_light=GOLD_LIGHT,
    gold_dark=GOLD_DARK,
)


def _lattice_layer(W, H, spacing, line_w=4, rosettes=True):
    """Generate an RGBA layer of 三交六椀菱花-style lattice + rosettes."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    S = spacing
    gold = GOLD + (255,)
    dim = (188, 138, 52, 255)
    # primary diamond lattice
    for c in range(-H - W, W + H, S):
        d.line([(c, 0), (c + H, H)], fill=gold, width=line_w)
        d.line([(c, H), (c + H, 0)], fill=gold, width=line_w)
    # finer secondary lattice (offset)
    S2 = S / 2
    for c in range(-H - W, W + H, int(S2)):
        d.line([(c + S2 / 2, 0), (c + S2 / 2 + H, H)], fill=dim, width=max(2, line_w // 2 - 1))
        d.line([(c + S2 / 2, H), (c + S2 / 2 + H, 0)], fill=dim, width=max(2, line_w // 2 - 1))
    if rosettes:
        # intersections of the primary diagonals: x = k*S/2, y = l*S/2 (same parity)
        r_pet = max(3.2, S * 0.095)
        r_ring = S * 0.20
        for k in range(-int((H + W) / S2) - 2, int((W + H) / S2) + 2):
            for l in range(-int(2 * H / S2) - 2, int(2 * H / S2) + 2):
                if (k + l) % 2:
                    continue
                px = k * S2
                py = l * S2
                if not (-S <= px <= W + S and -S <= py <= H + S):
                    continue
                if abs(px - W / 2) > W and abs(py - H / 2) > H:
                    continue
                # six-petal rosette (六椀菱花意象)
                for a in range(0, 360, 60):
                    ang = math.radians(a)
                    ex = px + math.cos(ang) * r_ring * 0.55
                    ey = py + math.sin(ang) * r_ring * 0.55
                    d.ellipse([ex - r_pet, ey - r_pet, ex + r_pet, ey + r_pet],
                              outline=gold, width=2)
                d.ellipse([px - r_ring, py - r_ring, px + r_ring, py + r_ring],
                          outline=gold, width=3)
                d.ellipse([px - 3.0, py - 3.0, px + 3.0, py + 3.0], fill=gold)
    return layer


def _draw_dragon_medallion(d, cx, cy, r, color=GOLD, width=4):
    """Stylised coiled-dragon / cloud roundel for the lower door panel (裙板)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width + 1)
    d.ellipse([cx - r + 13, cy - r + 13, cx + r - 13, cy + r - 13], outline=GOLD_DARK, width=2)
    # spiral body
    pts = []
    turns = 2.6
    for i in range(90):
        t = i / 89
        ang = t * turns * 2 * math.pi
        rad = r * (0.16 + 0.56 * t)
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    d.line(pts, fill=color, width=width, joint="curve")
    # head
    hx, hy = pts[-1]
    d.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], outline=color, width=3)
    d.ellipse([hx - 2, hy - 2, hx + 2, hy + 2], fill=color)
    # small cloud curls around the inside
    for k in range(6):
        ang = k * 60 + 20
        rx = cx + math.cos(math.radians(ang)) * r * 0.66
        ry = cy + math.sin(math.radians(ang)) * r * 0.66
        _draw_ruyi(d, rx, ry, r * 0.10, color=color, width=2)


def make_door_textures():
    """Create the leaf and transom textures; save PNGs and return PIL images."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    pal = DOOR_PALETTE
    # ---------------- door leaf (隔扇) ----------------
    W, H = 320, 1280
    img = Image.new("RGB", (W, H), pal["frame"])
    d = ImageDraw.Draw(img)
    # outer bevel / frame
    d.rectangle([0, 0, W - 1, H - 1], outline=pal["frame_dark"], width=6)
    d.rectangle([8, 8, W - 9, H - 9], outline=pal["gold_dark"], width=2)
    d.rectangle([14, 14, W - 15, H - 15], outline=pal["frame"], width=4)
    # upper lattice (格心)
    x0, x1 = 24, W - 24
    y0, y1 = 32, int(H * 0.575)
    d.rectangle([x0 - 7, y0 - 7, x1 + 7, y1 + 7], fill=pal["frame"], outline=pal["gold_dark"], width=3)
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=pal["back"], outline=pal["gold"], width=3)
    lat = _lattice_layer(W, H, spacing=40, line_w=5, rosettes=True)
    crop = lat.crop((x0, y0, x1, y1))
    img.paste(crop, (x0, y0), crop)
    d.rectangle([x0, y0, x1, y1], outline=pal["gold"], width=3)
    # middle 绦环板
    ym0 = y1 + 16
    ym1 = ym0 + 100
    d.rectangle([x0 - 4, ym0, x1 + 4, ym1], fill=pal["panel"], outline=pal["gold"], width=4)
    d.rectangle([x0 + 4, ym0 + 6, x1 - 4, ym1 - 6], outline=pal["gold_dark"], width=2)
    _draw_ruyi(d, W / 2, (ym0 + ym1) / 2 - 4, 25, color=pal["gold"], width=3)
    for sx in (-1, 1):
        _draw_ruyi(d, W / 2 + sx * 86, (ym0 + ym1) / 2, 12, color=pal["gold_dark"], width=2)
    # lower 裙板
    yl0 = ym1 + 18
    yl1 = H - 26
    d.rectangle([x0 - 4, yl0, x1 + 4, yl1], fill=pal["panel"], outline=pal["gold"], width=5)
    d.rectangle([x0 + 6, yl0 + 8, x1 - 6, yl1 - 8], outline=pal["gold_dark"], width=2)
    # corner ruyi clouds
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = W / 2 + sx * (x1 - x0 - 34)
            cy = (yl0 + yl1) / 2 + sy * (yl1 - yl0 - 38) / 2
            _draw_ruyi(d, cx, cy, 18, color=pal["gold_dark"], width=2)
    _draw_dragon_medallion(d, W / 2, (yl0 + yl1) / 2, 104, color=pal["gold"], width=4)
    # gold edge lines on the stiles
    d.line([(18, 24), (18, H - 24)], fill=pal["gold_dark"], width=1)
    d.line([(W - 19, 24), (W - 19, H - 24)], fill=pal["gold_dark"], width=1)
    img.save(TEX_DIR / "door_leaf.png")

    # ---------------- transom lattice (横披窗) ----------------
    TW, TH = 760, 190
    timg = Image.new("RGB", (TW, TH), pal["frame"])
    td = ImageDraw.Draw(timg)
    td.rectangle([0, 0, TW - 1, TH - 1], outline=pal["frame_dark"], width=6)
    td.rectangle([14, 14, TW - 15, TH - 15], fill=pal["back"], outline=pal["gold"], width=4)
    lat2 = _lattice_layer(TW, TH, spacing=34, line_w=4, rosettes=True)
    tcrop = lat2.crop((20, 20, TW - 20, TH - 20))
    timg.paste(tcrop, (20, 20), tcrop)
    td.rectangle([14, 14, TW - 15, TH - 15], outline=pal["gold"], width=4)
    timg.save(TEX_DIR / "door_transom.png")
    return {"door_leaf": img, "door_transom": timg}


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
        "plaque_style": "ming",
        "plaque_note": "竖匾，蓝底金字，楷体繁体字形（“奉天殿”三字繁简同形，改用传统楷书而非黑体）；明代原匾颜色无存，蓝底金字参考清宫竖匾。",
        "doors_note": "每间四扇隔扇门（格心三交六椀菱花意象 + 绦环板 + 裙板团龙纹），上带横披窗、门簪、铺首衔环、面叶、抱框、门槛。",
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
        "plaque_size": (3.2, 3.9),
        "plaque_style": "qing",
        "plaque_note": "清式如意云纹满汉合璧斗匾：观者左为汉文楷书“太和殿”，右为满文 amba hūwaliyambure deyen（ᠠᠮᠪᠠ ᡥᡡᠸᠠᠯᡳᠶᠠᠮᠪᡠᡵᡝ ᡩᡝᠶᡝᠨ）；据澎湃新闻（李琮 2020）与程缙《紫禁城》2008.1 复原图。1913 年袁世凯去满文后才是今天纯汉文匾。",
        "doors_note": "每间四扇隔扇门（格心三交六椀菱花意象 + 绦环板 + 裙板团龙纹），上带横披窗、门簪、铺首衔环、面叶、抱框、门槛。",
        "height_note": "documented: 故宫博物院, 殿高26.92m, 通高35.05m",
    },
}


class HallBuilder:
    def __init__(self, spec):
        self.spec = spec
        self.parts: dict[str, list[trimesh.Trimesh]] = {}
        self.plaque_mesh = None
        self.plaque_material = None
        self.textured_parts: dict[str, list[trimesh.Trimesh]] = {}
        self.textured_images: dict[str, Image.Image] = {}
        self.textured_uvs: dict[str, list[np.ndarray]] = {}
        self.cx = 0.0
        self.cy = 0.0
        self.gaps: list[tuple] = []  # for annotations / metadata

    def add_textured(self, suffix: str, mesh, image: Image.Image, uv=None):
        if mesh is None:
            return
        self.textured_parts.setdefault(suffix, []).append(mesh)
        self.textured_images[suffix] = image
        if uv is not None:
            self.textured_uvs.setdefault(suffix, []).append(np.asarray(uv, dtype=float))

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

        # Front doors: detailed 隔扇门 (lattice doors) + 横披窗 (transom)
        door_textures = make_door_textures()
        self._add_doors(cx, cy, W, D, z_terr, xw, xe, col_h, door_textures)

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
        # Hang the plaque just in front of the upper roof eave (which is itself
        # slightly inset from the lower roof's outer eave), like a real 斗匾.
        pyc = cy - d["D2"] / 2 - 0.65
        style = p.get("plaque_style", "ming")
        frame_ext = 0.62 if style == "qing" else 0.12
        pzc = d["z_band_top"] + 0.15 - frame_ext - ph / 2  # top of frame just above upper eave base
        verts = [
            [pxc - pw / 2, pyc, pzc - ph / 2],
            [pxc + pw / 2, pyc, pzc - ph / 2],
            [pxc + pw / 2, pyc, pzc + ph / 2],
            [pxc - pw / 2, pyc, pzc + ph / 2],
        ]
        faces = [[0, 1, 2], [0, 2, 3]]
        plaque = trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=False)
        tex_name = "plaque_fengtian.png" if p["key"].startswith("Ming") else "plaque_taihedian.png"
        img = make_plaque_texture(p["plaque_text"], tex_name, style=style)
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
        if style == "qing":
            self._add_qing_plaque_frame(pxc, pyc, pzc, pw, ph)
        else:
            # Ming-style rectangular gold frame around the vertical plaque
            # (a thin red backing board, slightly in front of the wall)
            bd = 0.26
            yb = pyc + 0.10
            self.add("plaque_red", box([pw + 2 * bd, 0.16, ph + 2 * bd], [pxc, yb, pzc]))
            for sx in (-1, 1):
                self.add("gold", box([0.18, 0.18, ph + 0.3], [pxc + sx * (pw / 2 + 0.05), pyc - 0.02, pzc]))
            for sz in (-1, 1):
                self.add("gold", box([pw + 0.3, 0.18, 0.18], [pxc, pyc - 0.02, pzc + sz * (ph / 2 + 0.06)]))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    self.add("gold", cylinder(0.11, 0.20, [pxc + sx * (pw / 2 + 0.05), pyc - 0.04, pzc + sz * (ph / 2 + 0.06)], axis="y", sections=10))

        # ---------------- Side arrangement: Ming 斜廊 vs Qing 防火墙 ----------------
        if p["side"] == "corridors":
            self._add_ming_corridors(cx, cy, W, D, z_terr)
        else:
            self._add_qing_firewalls(cx, cy, W, D, z_terr)

        # ---------------- Courtyard figures & path (per hall) ----------------
        self._add_forecourt(cx, cy, d["tiers"][-1][1], stair_w, stair_run)

    def _add_qing_plaque_frame(self, pxc, pyc, pzc, pw, ph):
        """Qing-style 如意云纹斗匾 frame: red cloud-lobed border with gold rims and curls."""
        bw = 0.34
        depth = 0.28
        y_f = pyc - 0.06  # front face of red frame, in front of the blue panel
        yc = y_f + depth / 2
        # rectangular red frame bars
        for sz in (-1, 1):
            self.add("plaque_red", box([pw + 2 * bw, depth, bw], [pxc, yc, pzc + sz * (ph / 2 + bw / 2)]))
        for sx in (-1, 1):
            self.add("plaque_red", box([bw, depth, ph], [pxc + sx * (pw / 2 + bw / 2), yc, pzc]))
        # gold inner trim on the frame, just outside the blue field
        yt = y_f - 0.02
        for sz in (-1, 1):
            self.add("gold", box([pw + 2 * bw + 0.08, 0.06, 0.09], [pxc, yt, pzc + sz * (ph / 2 + 0.01)]))
        for sx in (-1, 1):
            self.add("gold", box([0.09, 0.06, ph + 0.1], [pxc + sx * (pw / 2 + 0.01), yt, pzc]))
        # cloud lobes: gold backing disc + red lobe in front (gold rim shows around each lobe)
        lobes = []
        for sz in (-1, 1):
            lobes += [
                (pxc - pw / 2 + 0.12, pzc + sz * (ph / 2 + bw * 0.52), 0.29, 0.16),
                (pxc - pw * 0.23, pzc + sz * (ph / 2 + bw * 0.95), 0.33, 0.22),
                (pxc, pzc + sz * (ph / 2 + bw * 1.20), 0.39, 0.46),
                (pxc + pw * 0.23, pzc + sz * (ph / 2 + bw * 0.95), 0.33, 0.22),
                (pxc + pw / 2 - 0.12, pzc + sz * (ph / 2 + bw * 0.52), 0.29, 0.16),
            ]
        for sx in (-1, 1):
            for f, lr in ((-0.30, 0.27), (0.0, 0.33), (0.30, 0.27)):
                lobes.append((pxc + sx * (pw / 2 + bw * 0.72), pzc + f * ph, lr, 0.10))
        for (lx, lz, lr, _) in lobes:
            self.add("gold", cylinder(lr + 0.055, 0.16, [lx, y_f + 0.06, lz], axis="y", sections=20))
            self.add("plaque_red", cylinder(lr, 0.20, [lx, y_f + 0.01, lz], axis="y", sections=20))
        # gold ruyi-scroll curls (torus rings) on the cloud frame
        ring_positions = [
            (pxc - pw * 0.31, pzc + ph / 2 + bw * 0.55, 0.165),
            (pxc + pw * 0.31, pzc + ph / 2 + bw * 0.55, 0.165),
            (pxc - pw * 0.31, pzc - ph / 2 - bw * 0.55, 0.165),
            (pxc + pw * 0.31, pzc - ph / 2 - bw * 0.55, 0.165),
            (pxc - pw / 2 - bw * 0.42, pzc + ph * 0.24, 0.12),
            (pxc - pw / 2 - bw * 0.42, pzc - ph * 0.24, 0.12),
            (pxc + pw / 2 + bw * 0.42, pzc + ph * 0.24, 0.12),
            (pxc + pw / 2 + bw * 0.42, pzc - ph * 0.24, 0.12),
        ]
        rot_x = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
        for (tx, tz, tr) in ring_positions:
            tor = trimesh.creation.torus(major_radius=tr, minor_radius=tr * 0.24, major_sections=16, minor_sections=6)
            tor.apply_transform(rot_x)
            tor.apply_translation([tx, y_f - 0.075, tz])
            self.add("gold", tor)
        # small gold bosses at the four corners
        for sx in (-1, 1):
            for sz in (-1, 1):
                self.add("gold", cylinder(0.12, 0.10, [pxc + sx * (pw / 2 + bw * 0.30), y_f - 0.085, pzc + sz * (ph / 2 + bw * 0.30)], axis="y", sections=12))

    def _add_doors(self, cx, cy, W, D, z_terr, xw, xe, col_h, door_textures):
        """Detailed 隔扇门 (four lattice leaves per bay) + 横披窗 transom + gilded hardware."""
        leaf_img = door_textures["door_leaf"]
        trans_img = door_textures["door_transom"]
        leaf_bottom = z_terr + 0.46
        leaf_h = col_h * 0.68
        leaf_top = leaf_bottom + leaf_h
        transom_bottom = leaf_top + 0.15
        transom_h = col_h * 0.15
        transom_top = transom_bottom + transom_h
        lintel_h = 0.34
        y_leaf = cy - D / 2 + 1.04  # 0.16 m in front of the core wall face (-D/2 + 1.2)

        def plane(x0, x1, y, z0, z1):
            return trimesh.Trimesh(
                vertices=np.array([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], dtype=float),
                faces=np.array([[0, 1, 2], [0, 2, 3]]),
                process=False,
            )

        plane_uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
        for w_bay, x_edge in zip(xw, xe[:-1]):
            xc = cx + x_edge + w_bay / 2
            frame_w = w_bay * 0.86
            xL, xR = xc - frame_w / 2, xc + frame_w / 2
            jamb_w = 0.30
            # 抱框 (jambs) and 门楣 (lintel)
            jamb_h = transom_top - (z_terr + 0.30)
            for xj in (xL + jamb_w / 2, xR - jamb_w / 2):
                self.add("door_red", box([jamb_w, 0.28, jamb_h], [xj, y_leaf, (transom_top + z_terr + 0.30) / 2]))
            self.add("door_red", box([frame_w + 0.22, 0.28, lintel_h], [xc, y_leaf, transom_top + lintel_h / 2]))
            # 门槛 (threshold / sill) on a marble step
            self.add("door_red", box([frame_w + 0.14, 0.48, 0.46], [xc, y_leaf + 0.02, z_terr + 0.23]))
            self.add("marble", box([w_bay * 0.90, 0.68, 0.16], [xc, y_leaf + 0.08, z_terr + 0.08]))

            clear_x0 = xL + jamb_w
            clear_x1 = xR - jamb_w
            clear_w = clear_x1 - clear_x0
            n_leaves = 4
            gap = 0.035
            slot_w = clear_w / n_leaves
            leaf_w = slot_w - gap

            for k in range(n_leaves):
                xlv0 = clear_x0 + k * slot_w + gap / 2
                xlv1 = xlv0 + leaf_w
                self.add_textured("door_leaf", plane(xlv0, xlv1, y_leaf, leaf_bottom, leaf_top), leaf_img, plane_uv)
                # gilded 面叶 (hinge plates) at top/bottom of both stiles
                for hz in (leaf_bottom + 0.42, leaf_top - 0.42):
                    for hx in (xlv0 + 0.075, xlv1 - 0.075):
                        self.add("gold", box([0.10, 0.045, 0.36], [hx, y_leaf - 0.045, hz]))
                # slim red fillets over the leaf edges (3D depth)
                for xf in (xlv0, xlv1):
                    self.add("door_red", box([0.035, 0.05, leaf_h], [xf, y_leaf - 0.02, (leaf_bottom + leaf_top) / 2]))
            # 3D mullions between leaves
            for k in range(1, n_leaves):
                xm = clear_x0 + k * slot_w
                self.add("door_red", box([0.075, 0.18, leaf_h], [xm, y_leaf - 0.01, (leaf_bottom + leaf_top) / 2]))
            # gold bottom trim line
            self.add("gold", box([clear_w, 0.05, 0.07], [xc, y_leaf - 0.075, leaf_bottom - 0.05]))
            # transom lattice plane + rails + mullions
            self.add_textured("door_transom", plane(clear_x0, clear_x1, y_leaf, transom_bottom, transom_top), trans_img, plane_uv)
            self.add("door_red", box([clear_w, 0.22, 0.14], [xc, y_leaf, leaf_top + 0.075]))
            self.add("door_red", box([clear_w, 0.22, 0.10], [xc, y_leaf, transom_top + 0.05]))
            for k in range(1, n_leaves):
                xm = clear_x0 + k * slot_w
                self.add("door_red", box([0.055, 0.16, transom_h], [xm, y_leaf - 0.01, (transom_bottom + transom_top) / 2]))
            # 门簪: four gilded studs on the lintel
            for frac in (-0.30, -0.10, 0.10, 0.30):
                xs = xc + frac * frame_w * 0.86
                self.add("gold", cylinder(0.105, 0.12, [xs, y_leaf - 0.17, transom_top + lintel_h * 0.52], axis="y", sections=12))
            # 铺首衔环: gilded knocker plates and rings on the two central leaves
            hx_center = clear_x0 + 2 * slot_w
            for sx in (-1, 1):
                hx = hx_center + sx * 0.17
                hz = leaf_bottom + leaf_h * 0.47
                self.add("gold", cylinder(0.105, 0.06, [hx, y_leaf - 0.045, hz], axis="y", sections=14))
                tor = trimesh.creation.torus(major_radius=0.085, minor_radius=0.020, major_sections=14, minor_sections=5)
                tor.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
                tor.apply_translation([hx, y_leaf - 0.075, hz - 0.13])
                self.add("gold", tor)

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
    for suffix, meshes in b.textured_parts.items():
        if not meshes:
            continue
        merged = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0].copy()
        merged.apply_transform(T_GLTF)
        img = b.textured_images[suffix]
        mat = PBRMaterial(
            name=f"{b.spec['key']}_{suffix}",
            baseColorTexture=img,
            metallicFactor=0.05,
            roughnessFactor=0.58,
            doubleSided=True,
        )
        uv_list = b.textured_uvs.get(suffix)
        if uv_list and len(uv_list) == len(meshes):
            uv = np.vstack(uv_list)
            if len(uv) == len(merged.vertices):
                merged.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
            else:
                raise RuntimeError(f"UV/vertex mismatch for {suffix}: {len(uv)} vs {len(merged.vertices)}")
        else:
            merged.visual = trimesh.visual.TextureVisuals(material=mat)
        out.append((f"{b.spec['key']}__{suffix}", merged))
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
        shutil.copy2(meta_path, dst / "model_metadata.json")
        print("copied model_metadata.json to", dst)


if __name__ == "__main__":
    main()
