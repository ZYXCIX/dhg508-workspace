"""Blender 5.4 headless: assemble the five-act Blockbench GLB scenes, set per-act
lighting/cameras, save .blend files and render Cycles preview plates.

Run from the project root (projects/Final Project):

    & "$env:USERPROFILE\\Desktop\\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\\blender.exe" --background --python code/blender_five_scenes.py

Outputs:
    research/outputs/3d/blender/blender_five_01_gate_overview.png … _10_river_boat_moonlight.png
    research/outputs/3d/blender/five_scenes_<act>.blend (small, tracked)
    artifacts/blender/<act>.blend (working copy)
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
GLB_DIR = ROOT / "research" / "outputs" / "3d"
ART_BLEND_DIR = ROOT / "artifacts" / "blender"
OUT_DIR = GLB_DIR / "blender"


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_world(color: tuple[float, float, float], strength: float) -> None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (*color, 1.0)
        bg.inputs[1].default_value = strength


def add_sun(name: str, energy: float, color: tuple[float, float, float], direction: tuple[float, float, float], angle_deg: float = 2.5) -> bpy.types.Object:
    data = bpy.data.lights.new(name, type="SUN")
    data.energy = energy
    data.color = color
    data.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return obj


def add_area(name: str, energy: float, color: tuple[float, float, float], location: tuple[float, float, float], target: tuple[float, float, float], size: float = 12.0) -> bpy.types.Object:
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.color = color
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    return obj


def add_point(name: str, energy: float, color: tuple[float, float, float], location: tuple[float, float, float], radius: float = 0.35) -> bpy.types.Object:
    data = bpy.data.lights.new(name, type="POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return obj


def force_crisp_pixel_textures() -> None:
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.interpolation = "Closest"


def configure_cycles(samples: int = 24) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass


def aim_camera(cam: bpy.types.Object, location: tuple[float, float, float], target: tuple[float, float, float], lens: float) -> None:
    cam.data.lens = lens
    loc_v = Vector(location)
    tgt_v = Vector(target)
    cam.location = loc_v
    cam.rotation_euler = (tgt_v - loc_v).to_track_quat("-Z", "Y").to_euler()


def g2b(x: float, y_up: float, z: float) -> tuple[float, float, float]:
    """glTF (x, y_up, z_south) -> Blender (x, -z, y)."""
    return (x, -z, y_up)


def move_root(name: str, pos_gltf: tuple[float, float, float], rot_y_gltf: float) -> None:
    obj = bpy.data.objects.get(name)
    if obj is None:
        return
    obj.location = g2b(*pos_gltf)
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = (0.0, 0.0, rot_y_gltf)
    bpy.context.view_layer.update()


ACTS = [
    {
        "key": "gate",
        "glb": "gate_scene.glb",
        "world": ((0.74, 0.82, 0.92), 0.95),
        "lights": [
            ("sun", "DawnSun", 3.4, (1.0, 0.86, 0.68), (0.55, 0.62, -0.85), 2.2),
            ("area", "DawnFill", 380.0, (0.78, 0.86, 1.0), g2b(-12, 8, 16), g2b(0, 2, 4), 12.0),
        ],
        "shots": [
            ("blender_five_01_gate_overview.png", g2b(1.0, 7.2, 28.5), g2b(0.0, 5.0, 1.5), 32.0),
            ("blender_five_02_gate_carriage_departure.png", g2b(-0.4, 2.7, 15.6), g2b(-2.8, 1.3, 8.4), 34.0),
        ],
    },
    {
        "key": "wilds",
        "glb": "wilds_scene.glb",
        "world": ((0.72, 0.78, 0.84), 1.05),
        "lights": [
            ("sun", "OvercastSun", 2.3, (0.92, 0.95, 1.0), (0.35, 0.72, -0.55), 22.0),
            ("area", "CloudFill", 520.0, (0.86, 0.91, 0.98), g2b(10, 14, 18), g2b(0, 0, 0), 18.0),
        ],
        "shots": [
            ("blender_five_03_wilds_overview.png", g2b(10.5, 13.5, 30.0), g2b(-0.8, 2.6, 0.0), 30.0),
            ("blender_five_04_wilds_ford_and_slips.png", g2b(2.4, 4.2, -1.8), g2b(0.6, 0.5, -11.2), 30.0),
        ],
    },
    {
        "key": "archive",
        "glb": "luoyi_five_scenes.glb",
        "overrides": [
            ("char_confucius", (1.55, 0.79375, -8.35), -1.91),
            ("char_laozi", (0.0, 0.79375, -8.9), 0.0),
        ],
        "world": ((0.36, 0.40, 0.48), 0.55),
        "lights": [
            ("sun", "LateSun", 1.1, (1.0, 0.86, 0.68), (0.45, 0.55, -0.8), 3.0),
            ("area", "ArchiveFrontFill", 260.0, (0.80, 0.86, 1.0), g2b(0.4, 4.2, -1.2), g2b(0.0, 1.4, -8.2), 5.0),
            ("point", "ArchiveLamp", 420.0, (1.0, 0.78, 0.52), g2b(0.2, 3.0, -7.2), 0.35),
        ],
        "shots": [
            ("blender_five_05_archive_ritual_cases.png", g2b(0.45, 1.78, -3.25), g2b(0.0, 1.38, -8.2), 30.0),
            ("blender_five_06_archive_slips_closeup.png", g2b(0.95, 1.62, -5.75), g2b(0.0, 1.52, -7.72), 46.0),
        ],
    },
    {
        "key": "go",
        "glb": "luoyi_five_scenes.glb",
        "overrides": [
            # Face to face across the low floor board: Lao Dan north (faces south), Kong Qiu south (faces north).
            # Seats sit 0.64 m from the board centre (z = 0.06 / 1.34); rigs use the same 0.74 scale as in the web
            # scene so the seated bodies match the board (Blender poses them standing).
            ("char_laozi", (4.6, 0.06, 0.06), 0.0, 0.74),
            ("char_confucius", (4.6, 0.06, 1.34), math.pi, 0.74),
        ],
        # Lao Dan's right hand is free for the Go stones, so his bamboo scroll is put aside in this act.
        "hide": ["char_laozi_scroll"],
        "world": ((0.95, 0.66, 0.45), 0.62),
        "lights": [
            ("sun", "DuskSun", 2.9, (1.0, 0.70, 0.44), (-0.65, 0.42, -0.55), 2.5),
            ("area", "DuskFill", 240.0, (0.72, 0.80, 1.0), g2b(1.5, 6.0, 8.5), g2b(4.6, 0.55, 0.8), 8.0),
            ("point", "BoardLantern", 220.0, (1.0, 0.74, 0.46), g2b(5.3, 1.8, 1.1), 0.3),
        ],
        "shots": [
            ("blender_five_07_go_courtyard_overview.png", g2b(8.2, 2.25, 2.0), g2b(4.55, 0.62, 0.7), 36.0),
            ("blender_five_08_go_board_closeup.png", g2b(6.5, 1.5, 0.72), g2b(4.6, 0.47, 0.7), 44.0),
        ],
    },
    {
        "key": "river",
        "glb": "river_scene.glb",
        "world": ((0.16, 0.23, 0.40), 0.85),
        "lights": [
            ("sun", "Moonlight", 2.2, (0.72, 0.82, 1.0), (-0.35, 0.62, 0.7), 2.0),
            ("area", "SkyFill", 220.0, (0.55, 0.68, 1.0), g2b(6.0, 9.0, 12.0), g2b(0.0, 0.8, 2.0), 12.0),
            ("point", "RiverLantern", 300.0, (1.0, 0.70, 0.42), g2b(0.6, 2.1, 5.0), 0.3),
        ],
        "shots": [
            ("blender_five_09_river_farewell.png", g2b(0.9, 2.5, 14.8), g2b(0.0, 1.3, 0.5), 28.0),
            ("blender_five_10_river_boat_moonlight.png", g2b(-11.5, 2.9, 1.5), g2b(-2.6, 0.3, -5.6), 30.0),
        ],
    },
]


def build_act(act: dict, cam: bpy.types.Object, t0: float) -> None:
    key = act["key"]
    reset_scene()
    set_world(*act["world"])
    for light in act["lights"]:
        if light[0] == "sun":
            add_sun(*light[1:])
        elif light[0] == "area":
            add_area(*light[1:])
        elif light[0] == "point":
            add_point(*light[1:])
    configure_cycles(24)

    bpy.ops.import_scene.gltf(filepath=str(GLB_DIR / act["glb"]))
    force_crisp_pixel_textures()
    for obj in bpy.data.objects:
        if obj.name.startswith("char_nangong"):
            obj.hide_render = True
            obj.hide_viewport = True
    for pat in act.get("hide", []):
        for obj in bpy.data.objects:
            if obj.name.startswith(pat):
                obj.hide_render = True
                obj.hide_viewport = True
    for ov in act.get("overrides", []):
        name, pos, rot = ov[0], ov[1], ov[2]
        move_root(name, pos, rot)
        if len(ov) > 3:
            obj = bpy.data.objects.get(name)
            if obj is not None:
                obj.scale = (ov[3], ov[3], ov[3])
                bpy.context.view_layer.update()

    cam_data = bpy.data.cameras.new(f"Cam_{key}")
    cam_data.clip_start = 0.08
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new(f"Cam_{key}", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    for fname, loc, tgt, lens in act["shots"]:
        aim_camera(cam, loc, tgt, lens)
        bpy.context.scene.render.filepath = str(OUT_DIR / fname)
        print(f"[blender-five] rendering {fname} ...", flush=True)
        bpy.ops.render.render(write_still=True)

    aim_camera(cam, act["shots"][0][1], act["shots"][0][2], act["shots"][0][3])
    blend_art = ART_BLEND_DIR / f"five_scenes_{key}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_art))
    if blend_art.stat().st_size < 3 * 1024 * 1024:
        (OUT_DIR / blend_art.name).write_bytes(blend_art.read_bytes())
    print(f"[blender-five] {key} done in {time.time() - t0:.1f}s", flush=True)


def main() -> None:
    ART_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for act in ACTS:
        build_act(act, None, t0)
    print(f"[blender-five] ALL DONE in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
