# Artifacts — week-07

Large/generated/local-only outputs live here and are ignored by Git (except
this README). Everything is rebuilt by the scripts in `code/`; see
`code/README.md` for the exact commands.

## Rebuild

```powershell
python code/build_3d.py --copy-small   # 3D GLB, textures, metadata, turntable frames parent dir
python code/render_viewer.py           # screenshots + turntable_frames/*.png + GIF
```

## `artifacts/3d/`

| Path | What it is | Source / how rebuilt |
|---|---|---|
| `comparison_scene.glb` | Both halls side by side at 1:1 metric scale, GLB (1.66 MB, Y-up, PBR materials + plaque textures) | `code/build_3d.py` |
| `fengtian_1420.glb` | Ming Fengtian Hall alone (1.07 MB) | `code/build_3d.py` |
| `taihedian_1695.glb` | Qing Taihedian alone (0.61 MB) | `code/build_3d.py` |
| `model_metadata.json` | Dimensions, assumptions, triangle counts, node/material notes | `code/build_3d.py` |
| `textures/plaque_fengtian.png`, `textures/plaque_taihedian.png` | Plaque textures (drawn with Pillow; also embedded in the GLBs) | `code/build_3d.py` |
| `turntable_frames/frame_000.png … frame_047.png` | 48 full-size 960×540 PNG frames rendered from the three.js viewer | `code/render_viewer.py` |

White-listed small copies (≤ ~2 MB each) are tracked in
`research/outputs/3d/` so the viewer and report work from the Git repository:
`comparison_scene.glb`, `fengtian_1420.glb`, `taihedian_1695.glb`,
`model_metadata.json`, `screenshots/`, `turntable.gif`,
`comparison_3d_plate.png`.

The heavy `turntable_frames/` PNGs are not committed; the assembled GIF
(compressed to 800×450, ~2 MB) is tracked in `research/outputs/3d/turntable.gif`.

## External / not downloaded

- Blender 4.5.1 portable zip (381 MB) download failed at ~76%; no Blender
  binary is stored here. The 3D route is procedural Python/trimesh instead.
- No image-to-3D service output (Tripo/Hunyuan/Meshy/Rodin) was used; no API
  keys are stored.
