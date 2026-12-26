# Artifacts — week-07

Large/generated/local-only outputs live here and are ignored by Git (except
this README). To avoid duplicate bloat, this directory currently keeps only
the standalone texture PNGs used to build the GLBs:

| Path | What it is | Source / how rebuilt |
|---|---|---|
| `3d/textures/plaque_fengtian.png` | Ming 奉天殿 vertical plaque texture: traditional Kai script (STKAITI), blue ground gold characters, 回纹/如意 border | `code/build_3d.py` (`make_plaque_texture`) |
| `3d/textures/plaque_taihedian.png` | Qing 满汉合璧如意云纹斗匾 panel texture: viewer-left Chinese 太和殿, viewer-right vertical Manchu `amba hūwaliyambure deyen` | `code/build_3d.py` (`make_plaque_texture`) |
| `3d/textures/manchu_taihedian_vertical.png` | Transparent vertical Manchu column rendered by headless Edge/Chromium with `Mongolian Baiti` (Pillow here lacks HarfBuzz/Raqm shaping) | `ensure_manchu_png()` in `code/build_3d.py` |
| `3d/textures/door_leaf.png` | 隔扇门扇贴图：槅心菱花格/六瓣团花、绦环板如意云纹、裙板团龙团花 | `make_door_textures()` in `code/build_3d.py` |
| `3d/textures/door_transom.png` | 横披窗菱花格贴图 | `make_door_textures()` in `code/build_3d.py` |

## Canonical outputs (tracked in Git)

All small deliverables live in `research/outputs/3d/`:

- GLBs: `comparison_scene.glb`, `fengtian_1420.glb`, `taihedian_1695.glb`
- `model_metadata.json`
- `viewer.html` + `vendor/` (three.js r160)
- `screenshots/` (1 HUD + 4 clean + 4 close-ups), `turntable.gif`
- `comparison_3d_plate.png`, `plaque_door_closeups.png`
- `blender/fengtian_taihedian.blend` + 4 Cycles previews

Duplicate copies in `artifacts/` were removed after verification; the scripts
recreate them when rerun.

## Rebuild

```powershell
# 1) geometry + textures -> artifacts/3d/*.glb + metadata; copies small GLBs+metadata to research/outputs/3d/
python code/build_3d.py --copy-small

# 2) viewer screenshots + turntable.gif; temporary frames in artifacts/3d/turntable_frames/
python code/render_viewer.py

# 3) report plates (reads screenshots, writes research/outputs/...)
python code/make_figures.py

# 4) optional Blender scene + Cycles previews -> artifacts/blender/ (copies to research/outputs/3d/blender/)
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_scene.py
```

After a rebuild you can delete the regenerated duplicates in `artifacts/3d/*.glb`,
`artifacts/3d/model_metadata.json`, `artifacts/3d/turntable_frames/`, and
`artifacts/blender/` (`artifacts/blender/fengtian_taihedian.blend1` is Blender's
automatic backup) if you want to keep this directory minimal again.

## External / not downloaded

- A portable Blender 4.5.1 zip (381 MB) download failed at ~76% and was
  abandoned; a local Blender 5.4 Alpha installed on the Desktop was used
  instead (path recorded in `research/journal/research_journal.md`). No
  Blender binary is stored here.
- No image-to-3D service output (Tripo/Hunyuan/Meshy/Rodin) was used; no API
  keys are stored.
