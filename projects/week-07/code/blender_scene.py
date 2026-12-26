"""Assemble a Blender scene from the procedural GLB, save a .blend and render previews.

Run with Blender (found on the Desktop):

    blender.exe --background --python code/blender_scene.py

Outputs:
    artifacts/blender/fengtian_taihedian.blend
    artifacts/blender/renders/blender_*.png
    research/outputs/3d/blender/blender_*.png   (small copies for the Git repo)

The GLB is authored in metres and converted to glTF Y-up by code/build_3d.py;
Blender's glTF importer converts it back to Z-up. After import, x = east-west,
y = south-north (the front facade faces -Y), z = up, so cameras are placed on
the -Y side.
"""

from __future__ import annotations

import math
import shutil
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
GLB = ROOT / "artifacts" / "3d" / "comparison_scene.glb"
BLEND_DIR = ROOT / "artifacts" / "blender"
RENDER_DIR = BLEND_DIR / "renders"
OUT_COPY = ROOT / "research" / "outputs" / "3d" / "blender"

VIEWS = [
    # name, target (x,y,z), azimuth from -Y towards +X (deg), elevation (deg), frame width (m)
    # Negative elevation = camera below target (eye-level / looking slightly up),
    # which keeps the plaque and doors from being hidden under the deep eaves.
    ("blender_overview_front", (-8.0, 0.0, 13.0), 0.0, -2.2, 300.0),
    ("blender_overview_threequarter", (-8.0, 0.0, 12.0), 32.0, 13.0, 300.0),
    ("blender_ming_front", (-66.0, 0.0, 16.0), 0.0, -3.0, 200.0),
    ("blender_qing_front", (66.0, 0.0, 12.0), 0.0, -2.8, 125.0),
]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world():
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.62, 0.75, 0.90, 1.0)
        bg.inputs[1].default_value = 0.85


def setup_lights():
    # Warm sun from front-left-above (front is -Y)
    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 3.6
    sun_data.angle = math.radians(1.5)
    sun_data.color = (1.0, 0.94, 0.84)
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    direction = Vector((0.45, 0.65, -1.0)).normalized()
    sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sun.location = (-80.0, -120.0, 160.0)

    fill_data = bpy.data.lights.new("Fill", type="AREA")
    fill_data.energy = 120000.0
    fill_data.size = 180.0
    fill_data.color = (0.78, 0.86, 1.0)
    fill = bpy.data.objects.new("Fill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (120.0, -160.0, 110.0)
    fill.rotation_euler = (Vector((0.0, 30.0, 15.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    scene.render.threads_mode = "AUTO"


def make_camera():
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 2000.0
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def place_camera(cam, target, azimuth_deg, elev_deg, frame_width):
    target_v = Vector(target)
    # 35 mm lens on 36 mm sensor -> horizontal FOV 54.43 deg
    hfov = 2.0 * math.atan(18.0 / 35.0)
    dist = (frame_width / (2.0 * math.tan(hfov / 2.0))) * 1.06
    az = math.radians(azimuth_deg)
    el = math.radians(elev_deg)
    # azimuth 0 looks from the front (-Y); positive rotates towards +X
    offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    cam.location = target_v + offset
    cam.rotation_euler = (target_v - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    OUT_COPY.mkdir(parents=True, exist_ok=True)

    reset()
    setup_world()
    t0 = time.time()
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    print(f"[blender] imported {GLB.name} in {time.time() - t0:.1f}s; objects={len(bpy.data.objects)}")
    # glTF's doubleSided=false becomes use_backface_culling=True in Blender; our
    # procedural meshes are viewed in three.js with DoubleSide, and some merged
    # boxes/grids have inward winding, so disable backface culling in Blender too.
    for mat in bpy.data.materials:
        mat.use_backface_culling = False
    setup_lights()
    setup_render()
    cam = make_camera()

    # Save the source scene (camera is at the last view; set a nice overview for opening in GUI)
    place_camera(cam, *VIEWS[1][1:])
    blend_path = BLEND_DIR / "fengtian_taihedian.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("[blender] saved", blend_path, blend_path.stat().st_size, "bytes")

    for name, target, az, el, width in VIEWS:
        place_camera(cam, target, az, el, width)
        out = RENDER_DIR / f"{name}.png"
        bpy.context.scene.render.filepath = str(out)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[blender] rendered {name} in {time.time() - t1:.1f}s -> {out.stat().st_size} bytes")
        shutil.copy2(out, OUT_COPY / out.name)

    # re-save at three-quarter overview for a good first view in the GUI
    place_camera(cam, *VIEWS[1][1:])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("[blender] done")


if __name__ == "__main__":
    main()
