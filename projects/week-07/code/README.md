# Code — week-07

All scripts are run from the project root (`projects/week-07`). Python 3.14
with `requests`, `numpy`, `Pillow`, `trimesh`, `playwright` (Edge installed);
image generation is done through OpenCode's `generate_image` tool, not by
these scripts.

## Run order

```powershell
python code/fetch_sources.py
python code/build_3d.py --copy-small
python code/render_viewer.py
python code/make_figures.py
# optional but included: Blender scene + Cycles previews (Blender 5.4 Alpha on the Desktop)
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_scene.py
```

## Scripts

| File | What it does | Main outputs |
|---|---|---|
| `fetch_sources.py` | Downloads the 6 Wikimedia Commons reference images (via API, with licence/author/URL/hash metadata), fetches the web pages, and pulls the *Ming shi* juan 68 "宫室之制" excerpt from the Wikisource API. Idempotent; `--force` re-downloads. | `sources/raw/images/*`, `sources/raw/texts/*`, `sources/raw/manifest.json` |
| `build_3d.py` | Procedural 3D models of Ming Fengtian Hall (9 bays, 95.1×47.55 m, side corridors) and Qing Taihedian (11 bays, 63.96×37.2 m, fire walls) with three-tier marble terraces, balustrades, stairs, columns, lattice doors, painted bracket bands, double-eave hip roofs (ribs, ridges, beasts, horns), plaque textures. Converts trimesh Z-up to glTF Y-up. `--copy-small` copies the GLBs (≤6 MB) to `research/outputs/3d/`. | `artifacts/3d/comparison_scene.glb`, `fengtian_1420.glb`, `taihedian_1695.glb`, `model_metadata.json`, `textures/plaque_*.png`; copies in `research/outputs/3d/` |
| `render_viewer.py` | Serves `research/outputs/3d/` on localhost and drives Microsoft Edge headless (Playwright, software WebGL) to screenshot `viewer.html`: 7 HUD views + 6 clean views at 1600×900; 48 turntable frames at 960×540 assembled into an 800×450 GIF with Pillow. | `research/outputs/3d/screenshots/*.png`, `turntable.gif`, `render_report.json`; frames in `artifacts/3d/turntable_frames/` |
| `make_figures.py` | Composes the report plates with Pillow (Chinese text in Microsoft YaHei): 2-panel informed-vs-naive comparison, sources→image diagram, 3D comparison plate. | `research/outputs/images/comparison_informed_vs_naive.png`, `sources_to_image.png`, `research/outputs/3d/comparison_3d_plate.png` |
| `blender_scene.py` | Run inside Blender 5.4 Alpha (`--background --python`): imports `comparison_scene.glb`, disables backface culling on imported materials, adds sky world + sun + area fill + camera, saves the `.blend`, renders 4 Cycles CPU previews at 1280×720 (24 samples + denoise). | `artifacts/blender/fengtian_taihedian.blend`, `artifacts/blender/renders/blender_*.png`; copies in `research/outputs/3d/blender/` |
| `../research/outputs/3d/viewer.html` | three.js r160 interactive viewer: both/Ming/Qing modes, front/three-quarter/top views, auto-rotate, labels. Imports vendored three.js from `vendor/` (`three.module.js`, `GLTFLoader.js`, `OrbitControls.js`, `BufferGeometryUtils.js`). | interactive viewing |

## Notes

- Rendering `viewer.html` requires HTTP (ES modules + GLB fetch): `cd research/outputs/3d; python -m http.server 8765` then open `http://127.0.0.1:8765/viewer.html`.
- The image prompts, input references, outputs and recorded cost are in `research/notes/generation_log.md` / `.json`; they were issued manually via the `generate_image` tool, not from a script.
- Model dimensions and the one explicit height assumption for the Ming hall are in `artifacts/3d/model_metadata.json` (copy: `research/outputs/3d/model_metadata.json`).
- No API keys are stored in this directory or anywhere in the repository.
