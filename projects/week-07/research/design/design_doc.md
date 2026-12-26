# Project Design Document

## Project Title

明朝奉天殿和清朝太和殿的对比 — 从史料到图像，再到同尺度 3D 复原（Week 7: Image and 3D Generation）

## Project Files

- [Research Journal](../journal/research_journal.md)
- [Source notes](../notes/sources.md)
- [Generation log](../notes/generation_log.md)
- [Final report](../outputs/report.md)
- [Unresolved questions](../../questions.md)
- [Project README](../../README.md)

## Background and Context

北京紫禁城外朝正殿的历史是一条“同一座殿不断被焚毁、重建、改名和缩小”的线：明永乐十八年（1420）建成时名**奉天殿**，据《明世宗实录》卷470“原旧广三十丈，深十五丈云”（约 95.1×47.55 m，面积约 4522 ㎡），是今天太和殿（63.96×37.2 m、2377 ㎡）的近两倍体量；嘉靖四十一年（1562）改名皇极殿；清顺治二年（1645）改今名**太和殿**；现存建筑为康熙三十四年（1695）重建，面阔十一间、进深五间，通高 35.05 m，康熙时还把两侧斜廊改成防火墙。1420 年的奉天殿没有照片，也没有实测图，只存在于文献和同时代同等级建筑（如长陵祾恩殿）的类比中——这使它非常适合回答 Week 7 的核心问题：**有来源的生成，与“无来源、只凭一句话”的生成，究竟差别在哪里？**

## Research Questions

1. 把《明世宗实录》《明史》、故宫博物院数据及现存明代大殿照片写进提示词/参考图后，生成的明奉天殿图像在哪些方面比“只给一句描述”的图像更接近史料？
2. 哪些具体来源造成了这些差别？生成器在两张图里还发明了什么？
3. 如何用同尺度 3D 模型把文献给出的不可见数字（95.1×47.55 m、面阔九间、斜廊）固定下来，并纠正图像模型没有服从的约束？
4. 在起初未找到 Blender、没有 image-to-3D 额度的条件下，如何用 Python 参数化建模、桌面 Blender 5.4 与 three.js 完成可复现的 3D 建模、渲染和交互展示？

## Scope

- **对象：** 1420 年明永乐奉天殿（复原）与 1695 年清康熙太和殿（现存形制）。
- **包含：** 8 份文本来源（7 篇网页/官方页面 + 维基文库《明史》卷68 节选）、6 张 Wikimedia Commons 图片、2 次图像生成（1 次失败+重试）、2 个程序化 3D 模型 + 1 个对比场景、Blender `.blend` 场景与 4 张 Cycles 渲染、three.js 交互查看器、截图与转盘 GIF、对比图版与匾额/隔扇门细部图版。
- **不包含：** 嘉靖/天启重建的皇极殿单独建模；构件级（斗栱、梁架）测绘精度；真实材质扫描；任何付费 image-to-3D 或视频生成；对未获取到的《明世宗实录》原卷的核对。

## Methodology

1. **来源收集：** `code/fetch_sources.py` 从 Wikimedia Commons API 下载 6 张 1920px 缩略图并记录作者/许可/URL/哈希；从故宫博物院、光明网、中国日报（中新社稿）、中国文化研究院、澎湃新闻抓取 HTML 并进行文本抽取；从维基文库 API 获取《明史》卷68“宫室之制”节选。所有原始文件存 `sources/raw/`，清洗摘录存 `sources/processed/source_extracts.md`。
2. **图像生成（A/B 对照）：** 同一模型（`openrouter/sourceful/riverflow-v2.7-pro`）、同一 16:9/2K 设置。A 输入 4 张参考图 + 约 300 词史料约束提示词；B 无参考图、仅一句描述。全部提示词/输入/输出/成本记录在 `research/notes/generation_log.{md,json}`。
3. **图像核对：** 查看原图、裁切放大匾额与立面、数 A 图前檐柱（12 柱=11 间，违反提示词的 9 间）、检查 B 图匾额实际也大致写作“奉天殿”。
4. **3D 建模：** `code/build_3d.py` 用 Python/trimesh 按参数建两殿（台基、栏杆、踏道、柱网、**四扇隔扇门 + 横披窗 + 门簪/铺首/面叶/门槛**、彩画条带、重檐屋顶、脊饰、翼角、斜廊/防火墙）→ 导出 GLB；同尺度并置于 `comparison_scene.glb`。匾额：明“奉天殿”用传统楷体繁体字形（华文楷体）+ 回纹金边；清“太和殿”用**满汉合璧如意云纹斗匾**（观者左汉右满，满文 `amba hūwaliyambure deyen` 由 Edge/Playwright + Mongolian Baiti 竖排渲染）。`model_metadata.json` 记录全部尺寸、假设、三角形数。
5. **渲染与交互：** three.js r160 查看器 `research/outputs/3d/viewer.html`（模式/视角/自动旋转/标签；正面视角为近人眼平视）；`code/render_viewer.py` 用 Playwright 驱动 Edge 无头截图（1 张带 UI 界面示意 + 4 张无 UI 图版用截图 + 4 张匾额/门细部特写）并生成 48 帧转盘 GIF。
6. **Blender 装配与 Cycles 渲染：** 桌面上的 Blender 5.4 Alpha 用 `code/blender_scene.py` 无头导入 `comparison_scene.glb`、设置灯光/相机、保存 `.blend` 并渲染 4 张预览（`research/outputs/3d/blender/`）。Blender 渲染中发现的黑色面定位到门板/墙面与台基檐口两处共面重叠，回到 `build_3d.py` 修复后重新生成与渲染。
7. **图版合成：** `code/make_figures.py` 生成并排对比图、来源→图像图、3D 对比图版，以及 2×2 匾额/隔扇门细部图版 `plaque_door_closeups.png`。

## Sources

见 [sources.md](../notes/sources.md) 与 [references.md](../references/references.md)。关键来源：
- 《明史》卷68 舆服四「宫室之制」（维基文库点校本）
- 中新社 2020-09-11（中国日报网转载，引《明世宗实录》卷470；康熙三十四年拆除斜廊改防火墙）
- 故宫博物院「太和殿」「长陵」
- 光明网《文摘报》2012《太和殿：四遭火焚》；光明网 2008《紫禁城：无处不住的数字准则》
- 中国文化研究院「明十三陵内的三座著名陵寝」
- Wikimedia Commons 图片 6 张（CC BY-SA 4.0 / CC0 / 公有领域），元数据存 `sources/raw/manifest.json`

## Expected Outputs

- [x] 并排图像对比：`research/outputs/images/comparison_informed_vs_naive.png`
- [x] 来源→图像说明图：`research/outputs/images/sources_to_image.png`
- [x] 两张生成原图：`fengtian_1420_informed.webp`、`fengtian_naive.webp`
- [x] 可复现的 3D GLB（单殿×2 + 对比场景）与参数 JSON
- [x] Blender `.blend` 场景与 4 张 Cycles 渲染预览
- [x] three.js 交互查看器、截图与转盘 GIF、3D 对比图版
- [x] 传统楷体/繁体字形匾额、清式满汉合璧如意云纹斗匾、四扇隔扇门细部与 `plaque_door_closeups.png`
- [x] 报告、日志、来源清单、未决问题
- [x] Git 提交，且大工件留在 `artifacts/`（已忽略）

## Working Hypotheses

- H1：给出具体数字、开间、侧翼和匾额的提示词，应能生成比一句描述更接近文献的“正面、宽体量、斜廊、奉天殿”图像。→ **部分成立**：视角、体量、斜廊、匾额成立；但“九间”失败（生成 11 间）。
- H2：参考图会同时带来目标特征和不需要的先验（清代斗栱/立面）。→ **成立**：A 仍需在提示词中明确排除清式特征，且清式细节仍部分残留。
- H3：同尺度 3D 模型可以弥补生成图像无法精确执行的数字约束。→ **成立**：3D 中九间/十一间、95.1×47.55 m/63.96×37.2 m、斜廊/防火墙均为显式参数。
- H4：Python/trimesh 生成的 GLB 可以同时在 three.js 与桌面 Blender 5.4 中打开、渲染并可复现。→ **成立**（网格为示意级精度；Blender 需要关闭 backface culling，且共面重叠会在 Cycles 中产生黑色自阴影，需在几何中避免）。

## Risks and Open Questions

- 《明世宗实录》原句经二手转引，未核对原卷；尺长换算影响面积（`questions.md` #1、#9）。
- 奉天殿高度无文献，3D 高度 34.41 m 为比例假设（#2）；九间是否含周围廊有歧义（#3）；九间→十一间的时间归属冲突（#4）。
- 明代原匾颜色/边框、台基踏道与斜廊细节无直接来源（#5、#6）。
- 长陵祾恩殿面积/年代数字冲突，仅作类型参照（#8）。
- 图像模型忽略“九开间”约束；可用 image edit 重试但未做（#10）。
- 图像成本无回执，按目录标价记录 $0（#12）。

## Action Items

- [x] 收集并保存来源（图片 + 文本）与 manifest
- [x] 写并记录两个图像提示词和输入，处理失败重试
- [x] 核对生成图像与来源的异同（含 A 图 11 间错误）
- [x] 程序化建 3D（明奉天殿 + 清太和殿 + 对比场景）、修 GLB 坐标/屋顶/匾额 bug
- [x] 用桌面 Blender 5.4 导入 GLB、保存 `.blend`、Cycles 渲染 4 张；修复共面重叠导致的黑面
- [x] 做交互查看器、截图、GIF、3D 图版
- [x] 写报告、来源笔记、日志、questions.md、README
- [x] 提交 Git（大文件留在 artifacts）
- [ ] （后续）核对《明世宗实录》卷470 原卷与《太和殿纪事》，修正不确定数字
- [ ] （后续）尝试 image edit 把 A 图改为九开间，或用其他模型重复实验
