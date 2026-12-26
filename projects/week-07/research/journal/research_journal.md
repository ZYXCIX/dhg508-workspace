# Research Journal

- [Design Document](../design/design_doc.md)
- [Source notes](../notes/sources.md)
- [Generation log](../notes/generation_log.md)
- [Final report](../outputs/report.md)

## 2026-12-26

### 选题与来源收集
- 选定题目：**明朝奉天殿（1420） vs 清朝太和殿（1695）**，聚焦永乐初建奉天殿的复原，对比清康熙三十四年重建的太和殿。
- 写 `code/fetch_sources.py`：通过 Commons API 下载 6 张参考图（太和殿正立面/近景/匾额，长陵祾恩殿全景/正面），记录作者、CC 许可、原页面、哈希到 `sources/raw/manifest.json`。
- 抓取并保存：故宫博物院「太和殿」「长陵」、光明网《文摘报》2012《太和殿：四遭火焚》、光明网 2008《紫禁城：无处不住的数字准则》、中新社 2020（中国日报网转载）、中国文化研究院祾恩殿页；维基文库 API 取《明史》卷68「宫室之制」节选。
- 失败与修正：中新社转载页 SSL 证书错误 → 改用中国日报网转载页；kknews 403 → 不采用；维基百科直连超时 → 以官方/权威二手来源互证。整理关键引文到 `sources/processed/source_extracts.md`。

### 关键事实（带来源）
- 1420 年奉天殿：约 95.1 × 47.55 m（《明世宗实录》卷470 经中新社引）；面阔九间、进深五间（光明网 2008）；重檐庑殿顶、三层汉白玉台基（以现存同等级大殿与太和殿数据外推）。
- 今太和殿：1695 年重建形制；63.96 × 37.2 m；面阔 11 间、进深 5 间；2377 ㎡；殿高 26.92 m，通高 35.05 m；台基 8.13 m；大吻 3.40 m；10 走兽（故宫博物院/中新社）。
- 康熙三十四年重建“拆除大殿两侧斜廊，改为防火墙”（中新社 2020）→ 选作明/清差异的关键视觉线索。
- 匾额：1420 名“奉天殿”，1562 改“皇极殿”；明奉天殿为竖匾（《文摘报》2012）。

### 图像生成（A/B 对照）
- 写 A 图长提示词（史料数字 + 4 张参考图编码到 `generate_image` 的 `images` 参数：两张祾恩殿 + 太和殿正面 + 太和殿竖匾）。
- 第一次 A 图与 B 图并行发起 → A 图失败：“would exceed your available credits given your current in-flight requests”。B 图成功（`fengtian_naive.webp`）。随后单独重试 A 图成功（`fengtian_1420_informed.webp`）。模型均为 `openrouter/sourceful/riverflow-v2.7-pro`。
- 查看结果：A 图正面、对称、宽体量、匾额“奉天殿”、两侧低矮斜廊/配殿；但放大数柱发现正面 12 根柱=**11 开间**，并非提示词要求的九间。B 图是 3/4 俯视的清太和殿式照片，侧翼为高红墙/防火墙，匾额碰巧大致也是“奉天殿”。
- 记录全部提示词/输入/输出/成本（记录 $0，目录标价，无回执）至 `research/notes/generation_log.md` 与 `.json`。

### 3D 建模路线切换
- 本机无 Blender；尝试下载 Blender 4.5.1 便携包（381 MB），到 76% 连接重置失败；环境也无 Tripo 等 image-to-3D key。决定用 Python/trimesh 程序化建模 + three.js r160 查看器 + Playwright/Edge 无头渲染。
- 编写 `code/build_3d.py`：参数化台基（三层）、栏杆/望柱、踏道/御路、柱网、核心墙、槅扇门、青绿彩画带+金块、双层庑殿顶（含瓦垄、正吻、脊兽、翼角）、竖匾贴图、明代斜廊+配殿 / 清代防火墙、示意铜龟铜鹤与人物。
- 调试并修复三个 bug：
  1. 导出后模型“翻倒”、地面竖直 → trimesh 内部 Z-up 与 glTF Y-up 不一致；对所有几何施加 Rx(-90°)。
  2. 屋顶只剩右半 → `grid_surface` 的 u 是 0…1 而坐标当 -1…1 用；改为 `u=2*j/cols-1`。
  3. 匾额被屋檐遮挡且倒置 → 前移到下层屋顶上沿之外、下移到上檐以下，修正 UV 的 v 方向。裁切确认“奉天殿”“太和殿”竖排可读。
- 生成 `artifacts/3d/`：`comparison_scene.glb`（当时约 1.66 MB；清理后当前约 2.2 MB）、`fengtian_1420.glb`、`taihedian_1695.glb`、`model_metadata.json`、贴图；用 `--copy-small` 复制小模型至 `research/outputs/3d/`（均 <2 MB，符合“大文件留 artifacts”规则）。

### 渲染与图版
- 写 `research/outputs/3d/viewer.html`：同尺度对比、单殿模式、正面/斜侧/俯视、自动旋转、中文标签、图例。
- 写 `code/render_viewer.py`：Playwright + 本机 Edge headless（software WebGL）生成 7 张带 UI 截图、6 张 clean 截图、48 帧 960×540 转盘 GIF（800×450，约 2 MB）。（清理后只保留 1 张带 UI + 4 张 clean + 4 张特写，见文末“清理与最终校对”。）
- 写 `code/make_figures.py`：合成 `comparison_informed_vs_naive.png`、`sources_to_image.png`、`comparison_3d_plate.png`。
- 校对文字：发现对比图里“✓/✗”在微软雅黑下显示为方框 → 改为“●/×/△/!”；删去对 B 图不可靠的开间数描述；确认 A 图 11 间的事实写进报告与 questions。

### 文档与交付
- 写 `research/notes/sources.md`、`research/references/references.md`、`research/outputs/report.md`、`research/design/design_doc.md`、`questions.md`、`README.md`、`code/README.md`、`artifacts/README.md`、`sources/processed/source_extracts.md`。
- 未决问题集中放 `questions.md`；大文件与渲染帧不提交 Git。
- 下一步（如继续）：查《明世宗实录》卷470 原卷核对引文；查《太和殿纪事》/建筑史论文确认九间→十一间的时间与“面阔九间”的算法；用 image edit 修 A 图开间或换模型复验。


## 2026-12-26 补充（发现桌面上的 Blender 后）

- 用户指出桌面其实装有 Blender：`C:\Users\37391\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe`（5.4.0 Alpha，2026-10-21 build）。此前只用 `Get-Command blender` 与 `Program Files` 查找，又因便携版下载失败而误判为“没有 Blender”，已在 README、report、design_doc 中更正。
- 新增 `code/blender_scene.py`：`blender.exe --background --python code/blender_scene.py` 以无头方式导入 `artifacts/3d/comparison_scene.glb`，设置天空世界、太阳光+面光补光、4 个相机视角（总览正面/斜侧、明殿正面、清殿正面），保存 `artifacts/blender/fengtian_taihedian.blend`（当时约 1.48 MB；清理后当前约 2.0 MB），并用 Cycles CPU（24 samples + denoise，1280×720）渲染 4 张预览到 `research/outputs/3d/blender/`（每张约 4–7 秒）。
- Blender 首次渲染发现黑色面：门板与核心墙前表面共面/被墙挡住（门板 y=-D/2+1.28，墙前表面 y=-D/2+1.2），台基 `marble_dark` 檐口是一整块 0.22m 厚的盖板与台基顶面共面。Cycles 对共面重叠产生自相交黑块，而 three.js 因 DoubleSide 看不出来。
  - 修复 1：门板前移到 `y_door = -D/2 + 1.08`（与墙留 0.04m 间隙），金条相应前移；
  - 修复 2：台基檐口从整块板改为四边细条（`rim_h=0.24`，顶面比台基顶低 0.02m），防火墙瓦帽抬高 0.02m 避免共面。
- 重新运行 `build_3d.py --copy-small`、`render_viewer.py`、`make_figures.py`、`blender_scene.py`；three.js 截图、GIF、3D 图版与 Blender 渲染全部更新。Blender 预览的 `.blend` 与 4 张 PNG 复制到 `research/outputs/3d/blender/` 随 Git 跟踪（`.blend` 当时约 1.48 MB，清理后当前约 2.0 MB，小于“几 MB”阈值），源 PNG 渲染留在 `artifacts/blender/renders`（git 忽略）。
- 更正 README 的“怎么打开 3D 模型”：现在可直接用 Blender 打开 `research/outputs/3d/blender/fengtian_taihedian.blend` 并 `F12` 渲染。


## 2026-12-26 补充二（匾额字体/满文、隔扇门细部修订）

- 用户反馈：匾额字体应改（当时用繁体字；清太和殿应有满文），门要更精细。
- 新增来源：澎湃新闻·私家历史（李琮，2020-10-29）〈民国初年故宫太和殿的三次“换匾”〉，加入 `fetch_sources.py` 的 `DOC-THEPAPER-01` 并重新抓取。关键证据：清太和殿原装**如意云纹满汉合璧斗匾**，匾上左满右汉（匾额自身角度 → 观者左汉右满）纵向书写；满文名 **amba hvwaliyambure deyen**（Möllendorff: amba hūwaliyambure deyen）；1913 年袁世凯才去满文、把汉文移到中央。文中附程缙《紫禁城》2008.1 复原图（仅作参考，未复制进仓库）。
- 匾额重做（`build_3d.py`）：
  - 明·奉天殿：字形改传统楷书（华文楷体 STKAITI.TTF；奉天殿三字繁简同形，改的是书体/传统字形而非简繁转换），蓝底金边，金边改为回纹带 + 四角如意云头；3D 加红地背板与金色边框。
  - 清·太和殿：面板改为双列——观者左为楷书“太和殿”，右为竖排满文 `amba hūwaliyambure deyen`；3D 加红地金云纹斗匾边框（圆瓣云头 + 金环如意卷 + 金色内边线）。满文由 Playwright 驱动 Edge 以 CSS `writing-mode: vertical-lr` + `Mongolian Baiti` 渲染为透明 PNG（Pillow 本机无 Raqm/HarfBuzz，无法连写满文字母），再合成进贴图 `plaque_taihedian.png`；`manchu_taihedian_vertical.png` 缓存于 artifacts/3d/textures/。
- 隔扇门重做（`build_3d.py`）：每间四扇隔扇门；生成 `door_leaf.png`（320×1280）与 `door_transom.png`（760×190）：上部槅心为三交六椀菱花意象（菱形/次菱形格 + 六瓣团花）、中部绦环板如意云纹、下部裙板团龙团花 + 四角云头；每扇加 3D 红色边梃压条、上下金色面叶、中缝 3D 竖梃、每间横披窗与 4 枚门簪、两扇中缝铺首衔牌与门环、抱框、门楣、门槛与石台阶。
- 调试：修了三处问题——①门扇平面忘了写 UV（TextureVisuals 没传 uv），GLB 有贴图但没有 TEXCOORD_0，three.js 只显示暗红纯色；改为 `add_textured` 记录每扇 UV、合并时 `np.vstack` 并校验顶点数；②正面相机 elevation 改成近人眼平视（viewer dir.y=-0.03，Blender elev -2~-3°），匾额移到上檐外沿前（`cy - D2/2 - 0.65`）避免被下层屋檐遮住下半截；③ `plaque_door_closeups.png` 图注中的满文 Unicode 在微软雅黑下成豆腐块，改为拉丁转写；图像中的满文用 Mongolian Baiti 正常显示。
- 重新生成 GLB（comparison_scene 2.2 MB）、three.js 截图（新增 4 张 closeup）、GIF、Blender `.blend` 与 Cycles 预览、`comparison_3d_plate.png`、新增 `plaque_door_closeups.png`。更新 sources/source_extracts/references/report/design_doc/README/code README/artifacts README/questions。

## 2026-12-26 清理与最终校对

- 按计划复核并修正过期数字/计数：
  - 当前 `comparison_scene.glb` 为 2,223,032 字节（约 2.2 MB；README/report 中的旧大小已更正）；
  - 当前 `.blend` 为 1,977,296 字节（约 2.0 MB；README/report/artifacts README 中的旧大小已更正）；
  - 文本来源现有 7 份 HTML/TXT + 维基文库《明史》卷68 节选 = 8 份（design_doc/report 计数已更新）；
  - 修正 design_doc 中“没有 Blender”的过时研究问题与漏列的澎湃新闻来源。
- 修复可复现性：`build_3d.py --copy-small` 现在同时把 `model_metadata.json` 复制到 `research/outputs/3d/`，不再依赖手动复制。
- 截图精简：`render_viewer.py` 只生成 1 张带 UI 的 `01_overview_front`、4 张 clean 图版用截图（`clean_overview_front/threequarter`、`clean_ming_front`、`clean_qing_front`）和 4 张特写；`render_report.json` 重新生成。
- 删除重复/多余文件：
  - `artifacts/` 中与跟踪文件字节相同的 9 个副本（3 个 GLB、metadata、`.blend`、`.blend1` 备份、4 张 Blender PNG）以及 48 张 `turntable_frames/` 中间帧；`artifacts/` 只保留 `README.md` 与 `3d/textures/` 的 5 张贴图；
  - 5 个目录已非空的 `.gitkeep`（保留空目录 `research/drafts/.gitkeep`）；
  - 8 张重复/未使用截图（`clean_ming_threequarter.png`、`clean_qing_threequarter.png` 及 02–07 的带 UI 重复图）。
- 最终校验：Python 语法通过；Markdown 相对链接无断链；`sources/raw/manifest.json` 与 `research/notes/generation_log.json` 的文件存在/哈希均匹配；GLB 门扇/横披/匾额含 `TEXCOORD_0`。
