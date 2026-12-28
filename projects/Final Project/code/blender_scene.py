"""Assemble a Blender 5.4 scene from the Blockbench-exported Eastern Zhou compound GLB,
preserve crisp pixel-art nearest-neighbour (`Closest`) texture filtering, save a
`.blend` file, and render 4 Cycles preview plates.

Run with desktop Blender:

    & "$env:USERPROFILE\\Desktop\\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\\blender.exe" --background --python code/blender_scene.py
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
GLB_PATH = ROOT / "research" / "outputs" / "3d" / "luoyi_scene.glb"
ART_BLEND_DIR = ROOT / "artifacts" / "blender"
OUT_BLEND_DIR = ROOT / "research" / "outputs" / "3d" / "blender"


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world_and_lights() -> None:
    world = bpy.data.worlds.new("EasternZhouSky")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.76, 0.84, 0.93, 1.0)
        bg.inputs[1].default_value = 0.95

    # Autumn late-afternoon golden sun over Luoyi
    sun_data = bpy.data.lights.new("AutumnSun", type="SUN")
    sun_data.energy = 3.8
    sun_data.angle = math.radians(2.2)
    sun_data.color = (1.0, 0.93, 0.80)
    sun = bpy.data.objects.new("AutumnSun", sun_data)
    bpy.context.collection.objects.link(sun)
    direction = Vector((-0.55, 0.65, -0.85)).normalized()
    sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sun.location = (18.0, -22.0, 26.0)

    fill_data = bpy.data.lights.new("CourtyardFill", type="AREA")
    fill_data.energy = 850.0
    fill_data.size = 18.0
    fill_data.color = (0.82, 0.88, 1.0)
    fill = bpy.data.objects.new("CourtyardFill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-16.0, -18.0, 14.0)
    fill.rotation_euler = (Vector((0.0, 0.0, 1.5)) - fill.location).to_track_quat("-Z", "Y").to_euler()

    # Warm interior lantern light inside the Royal Archive Hall (周守藏室)
    # Note: glTF Y-up (x, y, z) maps to Blender Z-up (x, -z, y) -> z_gltf=-8.0m => y_blender=+8.0m
    hall_light_data = bpy.data.lights.new("ArchiveLamp", type="POINT")
    hall_light_data.energy = 160.0
    hall_light_data.color = (1.0, 0.84, 0.60)
    hall_light_data.shadow_soft_size = 0.6
    hall_light = bpy.data.objects.new("ArchiveLamp", hall_light_data)
    bpy.context.collection.objects.link(hall_light)
    hall_light.location = (0.0, 7.8, 3.0)


def force_crisp_pixel_textures() -> None:
    """Set every imported image texture node to 'Closest' so Blockbench pixel art stays sharp."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.interpolation = "Closest"


def configure_cycles() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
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


def aim_camera(cam: bpy.types.Object, location: tuple[float, float, float], target: tuple[float, float, float], lens: float = 34.0) -> None:
    cam.data.lens = lens
    loc_v = Vector(location)
    tgt_v = Vector(target)
    cam.location = loc_v
    cam.rotation_euler = (tgt_v - loc_v).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    t0 = time.time()
    ART_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUT_BLEND_DIR.mkdir(parents=True, exist_ok=True)

    reset_scene()
    setup_world_and_lights()
    configure_cycles()

    bpy.ops.import_scene.gltf(filepath=str(GLB_PATH))
    force_crisp_pixel_textures()

    # First-person simulation: the player (Nangong Jingshu) is never shown in frame
    for obj in bpy.data.objects:
        if obj.name.startswith("char_nangong"):
            obj.hide_render = True
            obj.hide_viewport = True

    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.clip_start = 0.2
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("MainCamera", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Note on coordinate mapping after glTF->Blender import:
    # glTF (X, Y_up, Z_south) -> Blender (X_east, -Z_gltf = Y_north, Y_gltf = Z_up).
    # So Gate (glTF Z=+10.5) is at Blender Y=-10.5;
    # Archive Hall (glTF Z=-8.2) is at Blender Y=+8.2;
    # Ancestral Temple (glTF X=+9.5) is at Blender X=+9.5;
    # Mingtang Gallery (glTF X=-9.5) is at Blender X=-9.5.
    shots = [
        # 1. Bird's-eye three-quarter diorama overview of the entire Luoyi compound
        ("blender_01_compound_overview.png", (-21.0, -24.5, 17.5), (0.0, -0.5, 1.8), 34.0),
        # 2. Gate arrival: Confucius, Nangong Jingshu, Servant & Lu Carriage with Two Horses
        ("blender_02_gate_carriage_arrival.png", (-8.8, -20.5, 4.2), (-2.2, -11.2, 1.5), 36.0),
        # 3. Royal Archive Hall (周守藏室): Lao Dan seated before bamboo-slip racks & lacquer desk
        ("blender_03_archive_hall_laozi.png", (2.6, 1.5, 2.7), (0.0, 8.8, 1.8), 35.0),
        # 4. Houji Temple steps: Triple-Sealed Golden Man (三缄金人) & Tilting Yiqi Vessel (宥坐欹器)
        ("blender_04_temple_golden_man_yiqi.png", (3.2, -4.6, 2.6), (9.6, -0.4, 1.7), 38.0),
    ]

    for fname, loc, tgt, lens in shots:
        aim_camera(cam, loc, tgt, lens)
        out_file = OUT_BLEND_DIR / fname
        bpy.context.scene.render.filepath = str(out_file)
        print(f"[blender] rendering {fname} ...")
        bpy.ops.render.render(write_still=True)

    # Park camera at the overview angle and save the .blend file
    aim_camera(cam, shots[0][1], shots[0][2], shots[0][3])
    blend_art = ART_BLEND_DIR / "confucius_laozi_luoyi.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_art))

    # If the .blend is small (< 3 MB), also place a tracked copy in research/outputs/3d/blender/
    blend_size = blend_art.stat().st_size
    if blend_size < 3 * 1024 * 1024:
        blend_tracked = OUT_BLEND_DIR / "confucius_laozi_luoyi.blend"
        blend_tracked.write_bytes(blend_art.read_bytes())
        print(f"[blender] saved tracked {blend_tracked.relative_to(ROOT)} ({blend_size // 1024} KB)")

    print(f"[blender] completed 4 Cycles renders in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
