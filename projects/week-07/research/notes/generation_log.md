# Generation log — every prompt, input, output and recorded cost

Date: 2026-12-26. Tool: OpenCode `generate_image` (background job per call).
Model returned by the tool: **`openrouter/sourceful/riverflow-v2.7-pro`**
(both jobs; the model was not explicitly selected by the agent — it is the
workspace default for `generate_image`).
Settings for both: `aspect="16:9"`, `resolution="2K"`, no seed parameter
exposed.

> Cost note: the `generate_image` tool returned no receipt or token count.
> The OpenCode model catalogue queried on 2026-12-26 listed
> `openrouter/sourceful/riverflow-v2.7-pro` with input $0 / output $0 per
> million tokens and no per-image price; the job settled without reporting a
> charge. **Recorded API cost: $0.00 (as listed); actual billing unverified.**
> The 3D build and rendering ran locally at $0.
> No API keys were written into the repository.

Machine-readable copy: [`generation_log.json`](generation_log.json).

## Job A — informed reconstruction (succeeded)

- **Job ID:** `image_2b16510f9001siK0SoKPNr7XrL`
- **Output:** `research/outputs/images/fengtian_1420_informed.webp` (2560×1440 WebP, ~1.09 MB)
- **Inputs (4 reference images, all from `sources/raw/images/`):**
  1. `lingendian_front_patrick20242023.jpg` — 长陵祾恩殿正面（CC BY-SA 4.0）→ Ming 9-bay hall roof/columns/doors
  2. `lingendian_panorama_history_research.jpg` — 长陵祾恩殿全景（CC BY-SA 4.0）→ Ming full-front setting/terrace
  3. `taihedian_front_n509fz_2022.jpg` — 清太和殿正面（CC BY-SA 4.0）→ three-tier marble terrace, yellow tiles, bracket grammar (explicitly NOT bay count/plaque/fire walls)
  4. `taihedian_plaque_immrdrake_2010.jpg` — 太和殿竖匾（public domain）→ vertical blue-gold plaque form; inscription replaced by 奉天殿
- **Exact prompt:**

```text
Architectural reconstruction image of the original Ming-dynasty Fengtian Hall (奉天殿) in the Forbidden City, Beijing, as completed in 1420 (Yongle 18) — the lost Ming predecessor of the Qing Taihedian, destroyed by fire in 1421. This is a source-grounded historical reconstruction, frontal view from the courtyard, symmetric centred composition, clear daylight, 16:9.

Documentary facts to follow: the hall was about 95.1 m wide and 47.55 m deep (30 zhang × 15 zhang), roughly twice the footprint of today's Taihedian; nine bays across the front (面阔九间) and five bays deep (进深五间). The very broad hall fills the upper tier of the three-tier white marble Sumeru terrace (三层汉白玉须弥座台基), with carved balustrades, dragon-head drainage spouts, and a central carved imperial ramp stairway (丹陛御路) flanked by stairs. It has a double-eave hip roof (重檐庑殿顶: four slopes and five ridges) covered with yellow glazed tiles, large ridge-end ornaments (正吻), and rows of small roof beasts on the corner ridges. Under the eaves: dense dougong bracket sets painted blue-green with gold; red lacquered timber columns; red walls; nine bays of red lattice doors and windows (central bay widest). Centred under the upper eave is a vertical blue plaque with three gold Chinese characters written top to bottom: 奉天殿 (not 太和殿). Low covered side corridors (斜廊) extend from the left and right of the hall toward side pavilions, as in the Ming layout before 1695; no tall solid red fire walls. Grey stone paved courtyard, a few tiny figures for scale, no modern objects.

Reference usage: use the Ming Ling'en Hall (长陵祾恩殿) photo as the model for the Ming nine-bay double-eave hip roof, red columns, lattice doors and Ming painted brackets. Use the current Taihedian photos only for the three-tier marble terrace and stairway, yellow glazed tiles, bracket detail and overall imperial architectural grammar — NOT for its eleven-bay width, Qing plaque, or solid fire walls. Photorealistic architectural photograph, accurate timber construction, natural colours, sharp detail.
```

- **First attempt (failed, same prompt/inputs):** job `image_2b163daa90015o3LHE6xzWCIcI` was launched in parallel with job B and failed with: “This request would exceed your available credits given your current in-flight requests. Retry after in-flight requests settle, or add credits.” It produced no image; retried sequentially after job B finished.
- **Output interpretation (checked by inspecting the file):** frontal symmetric broad hall; plaque reads 奉天殿; low corridors + side pavilions; BUT counting the columns on the front facade gives 12 columns = **11 bays**, not the requested 9 bays. This failure is reported in `research/outputs/report.md`.

## Job B — words-alone baseline (succeeded)

- **Job ID:** `image_2b163e583001leEuvq2eqjDB9R`
- **Output:** `research/outputs/images/fengtian_naive.webp` (2560×1440 WebP, ~1.01 MB)
- **Inputs:** none (no image references).
- **Exact prompt (21 English words, plus the parenthetical name; 25 whitespace-delimited tokens):**

```text
A photorealistic front view of Fengtian Hall (奉天殿), the main hall of the Forbidden City in Ming-dynasty China, under a clear sky.
```

- **Output interpretation:** 3/4 elevated tourist-photo view of a hall that looks like today's Qing Taihedian (solid red flanking walls, three-tier terrace with several stair flights, side halls). The vertical plaque is roughly legible as 奉天殿 but the glyphs/frame are slightly garbled. No evidence of the 95.1×47.55 m footprint.

## Earlier/failed experiments (kept for the record)

- No earlier image calls were made for this project.
- No image-to-3D service was called (no Tripo/Hunyuan/Meshy/Rodin API key or credits available in this environment). A portable Blender 4.5.1 download was attempted and failed at ~76% with a connection reset; the geometry was therefore generated with Python/trimesh → GLB. Later a pre-installed **Blender 5.4 Alpha on the Desktop** was found and used via `code/blender_scene.py` to import the GLB, save `artifacts/blender/fengtian_taihedian.blend` and render four Cycles previews; see `research/outputs/report.md` “Tools and difficulties”.
