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
- 生成 `artifacts/3d/`：`comparison_scene.glb`（1.66 MB）、`fengtian_1420.glb`、`taihedian_1695.glb`、`model_metadata.json`、贴图；用 `--copy-small` 复制小模型至 `research/outputs/3d/`（均 <2 MB，符合“大文件留 artifacts”规则）。

### 渲染与图版
- 写 `research/outputs/3d/viewer.html`：同尺度对比、单殿模式、正面/斜侧/俯视、自动旋转、中文标签、图例。
- 写 `code/render_viewer.py`：Playwright + 本机 Edge headless（software WebGL）生成 7 张带 UI 截图、6 张 clean 截图、48 帧 960×540 转盘 GIF（800×450，约 2 MB）。
- 写 `code/make_figures.py`：合成 `comparison_informed_vs_naive.png`、`sources_to_image.png`、`comparison_3d_plate.png`。
- 校对文字：发现对比图里“✓/✗”在微软雅黑下显示为方框 → 改为“●/×/△/!”；删去对 B 图不可靠的开间数描述；确认 A 图 11 间的事实写进报告与 questions。

### 文档与交付
- 写 `research/notes/sources.md`、`research/references/references.md`、`research/outputs/report.md`、`research/design/design_doc.md`、`questions.md`、`README.md`、`code/README.md`、`artifacts/README.md`、`sources/processed/source_extracts.md`。
- 未决问题集中放 `questions.md`；大文件与渲染帧不提交 Git。
- 下一步（如继续）：查《明世宗实录》卷470 原卷核对引文；查《太和殿纪事》/建筑史论文确认九间→十一间的时间与“面阔九间”的算法；用 image edit 修 A 图开间或换模型复验。
