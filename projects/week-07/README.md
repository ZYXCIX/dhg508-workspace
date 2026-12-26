# Week 7 — 明朝奉天殿和清朝太和殿的对比

**Week 7: Image and 3D Generation** · 研究对象：1420 年明永乐奉天殿（已毁）与 1695 年清康熙重建的太和殿（现存）。

> 同一座紫禁城外朝正殿的两个阶段：文献里的明奉天殿约 **95.1 × 47.55 m（≈4522 ㎡）、面阔九间、进深五间**；现存清太和殿 **63.96 × 37.2 m（2377 ㎡）、面阔十一间、进深五间、通高 35.05 m**。康熙三十四年重建时把两侧**斜廊**改为**防火墙**。

## 快速看结果

| 要求 | 交付物 |
|---|---|
| **1) 并排图：有来源 vs 仅凭文字** | [`research/outputs/images/comparison_informed_vs_naive.png`](research/outputs/images/comparison_informed_vs_naive.png)（原图：`fengtian_1420_informed.webp`、`fengtian_naive.webp`） |
| 来源 → 画面的对应 | [`research/outputs/images/sources_to_image.png`](research/outputs/images/sources_to_image.png) |
| **2) 3D 模型** | [`research/outputs/3d/comparison_scene.glb`](research/outputs/3d/comparison_scene.glb)（1.66 MB，两殿同尺度）；分模型 `fengtian_1420.glb`、`taihedian_1695.glb`；**Blender 场景** [`research/outputs/3d/blender/fengtian_taihedian.blend`](research/outputs/3d/blender/fengtian_taihedian.blend) |
| 3D 截图与工具 | three.js：[`research/outputs/3d/screenshots/`](research/outputs/3d/screenshots/)（7 张带 UI + 6 张 clean）；Blender Cycles 渲染：[`research/outputs/3d/blender/`](research/outputs/3d/blender/)（4 张） |
| **3) 拿到模型后** | 交互查看器 [`viewer.html`](research/outputs/3d/viewer.html)、转盘 GIF [`turntable.gif`](research/outputs/3d/turntable.gif)、同尺度图版 [`comparison_3d_plate.png`](research/outputs/3d/comparison_3d_plate.png)、匾额与隔扇门细部 [`plaque_door_closeups.png`](research/outputs/3d/plaque_door_closeups.png) |
| 全部提示词 / 输入 / 输出 / 成本 | [`research/notes/generation_log.md`](research/notes/generation_log.md)、[`generation_log.json`](research/notes/generation_log.json) |
| 来源与出处 | [`sources/raw/manifest.json`](sources/raw/manifest.json)、[`research/notes/sources.md`](research/notes/sources.md)、[`sources/processed/source_extracts.md`](sources/processed/source_extracts.md) |
| 完整回答与困难说明 | [`research/outputs/report.md`](research/outputs/report.md) |
| 未决问题 | [`questions.md`](questions.md) |
| 项目设计 / 日志 | [`research/design/design_doc.md`](research/design/design_doc.md)、[`research/journal/research_journal.md`](research/journal/research_journal.md) |

## 核心答案（精简版）

- **我的图做对了什么：** 正面平视可核对比例；主殿横向铺满上层台基，接近 30×15 丈的宽大体量；竖匾清晰写“奉天殿”；两侧是低矮**斜廊与配殿**（1695 年以前的明代格局）而不是高红墙。
- **哪些来源起了作用：** 《明世宗实录》卷470 的 95.1×47.55 m（经中新社 2020 引）→ 体量/台基占比；光明网 2008“九间五间”→ 开间提示；中新社 2020“拆除斜廊改防火墙”→ 侧翼；长陵祾恩殿照片 → 明代屋顶/朱柱/槅扇；太和殿照片 → 只借台基/黄瓦/彩画/竖匾形式；《明史》卷68 + 《文摘报》→ 殿名与竖匾。
- **生成器仍发明了什么：** 两张图的斗栱/彩画/脊兽/门窗细节/人物/光影都是套路补全；A 图**仍被画成 11 开间（12 根柱）而不是文献九间**——模型先验压过了提示词；B 图基本是“现存清太和殿 + 奉天殿匾”的 3/4 俯视旅游照，匾额文字碰巧大致正确，但形制与 95 m 级体量都无依据。
- **3D 的补救：** 程序化建模把九间/十一间、95.1×47.55 m/63.96×37.2 m、斜廊/防火墙显式写进几何；同尺度并置。明殿高度无文献，用进深比推定为 34.41 m（通高 42.54 m），已在 `model_metadata.json` 与 `questions.md` 标为假设。
- **匾额与门（修订后）：** 明代竖匾“奉天殿”改用传统楷书/繁体字形（华文楷体，回纹金边；三字繁简同形，区别在书体而非字形）；清代太和殿改用**满汉合璧如意云纹斗匾**——观者左为汉文“太和殿”，右为满文 `amba hūwaliyambure deyen`（据澎湃新闻 2020 复原图；1913 年袁世凯去满文后才是今天纯汉文匾）。隔扇门改为每间四扇：槅心菱花格（三交六椀意象）+ 绦环板 + 裙板团龙纹，并加横披窗、门簪、铺首衔环、面叶、抱框、门槛等 3D 构件。细部见 [`plaque_door_closeups.png`](research/outputs/3d/plaque_door_closeups.png)。

## 真实困难

1. **图像模型不服从“面阔九间”**：提示词写了两次 nine bays 并给了祾恩殿九间照片，A 图仍是 12 根檐柱/11 开间（裁切放大后逐根数出）。→ 用 3D 参数化强制九间。
2. **参考图会带入清式先验**：为了拿到三层汉白玉台基/黄瓦/斗栱，输入了太和殿照片；A 图细节仍偏清式，提示词只能排除一部分。
3. **3D 技术坑**：trimesh 的 Z-up vs glTF Y-up 导致整场景翻倒（加 Rx(-90°) 修复）；屋顶网格 u 参数只取了 0…1 导致只画出右半边（改为 -1…1 修复）；匾额被屋檐遮挡且上下颠倒（移位置+改 UV 修复）。
4. **Blender 与无 image-to-3D 额度**：一开始 `Get-Command blender` 与 `Program Files` 都没找到，尝试下载便携包到 76% 失败；后来经提醒发现**桌面已装 Blender 5.4 Alpha**，于是用 `code/blender_scene.py` 以无头模式导入 GLB、保存 `.blend` 并用 Cycles 渲染 4 张预览。Blender 渲染时又暴露出 3D 几何里的两处共面重叠（门板与墙面共面、台基檐口是一整块盖住台面的板），在 Cycles 里变成黑色自阴影；已在 `build_3d.py` 中把门板前移、檐口改为四条边条并重新生成。没有 Tripo/Hunyuan/Meshy key，所以没有使用 image-to-3D 服务；几何仍由 Python/trimesh 参数化生成，Blender 负责装配、检查与渲染，模型是示意级精度。
5. **一手文献未直接核对**：《明世宗实录》卷470 原句是经中新社/中国日报转引；维基文库上的《明世宗实录》是另一部四卷节本。已记入 `questions.md`。

## 成本

- 图像生成：**记录 $0.00**（模型 `openrouter/sourceful/riverflow-v2.7-pro`；2026-12-26 目录标价 input/output 均为 $0/百万 token，工具未返回回执，实际计费未验证）。一次并发请求失败未产生输出。
- 3D 建模、three.js 渲染、Blender 导入/Cycles 渲染、图版合成：本地完成，$0。未使用付费 image-to-3D / 视频服务。

## 在 Blender 里打开

直接双击或用 Blender 打开已提交的 `.blend` 文件：

```text
research/outputs/3d/blender/fengtian_taihedian.blend
```

文件内含两殿同尺度场景、太阳光/补光、相机（已停在斜侧总览视角），可直接 `F12` 渲染或按小键盘 `0` 进入相机视角；按 `Shift+F5` 切回 3D 视图后可用鼠标中键旋转。Blender 渲染预览见 `research/outputs/3d/blender/blender_*.png`；相同的 `.blend` 与高分辨率渲染源文件也在 `artifacts/blender/`（git 忽略）。

## 复现

环境：Python 3.14（`requests`、`numpy`、`Pillow`、`trimesh`、`playwright`）、Node 不需要（three.js 已 vendored）、本机 Microsoft Edge、桌面上的 Blender 5.4 Alpha（`blender.exe`）。

```powershell
# 在项目根目录 projects/week-07
python code/fetch_sources.py          # 下载/校验来源到 sources/raw/ 并写 manifest.json
python code/build_3d.py --copy-small  # 生成 3D GLB 到 artifacts/3d/ 与 research/outputs/3d/
python code/render_viewer.py          # 截图 + 转盘 GIF（需本机 Edge）
python code/make_figures.py           # 合成三张图版
# Blender 场景 + Cycles 渲染（把路径换成桌面上的 blender.exe）
& "$env:USERPROFILE\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe" --background --python code\blender_scene.py
```

观看交互查看器（ES module + GLB 需经 HTTP 加载）：

```powershell
cd research/outputs/3d
python -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765/viewer.html
```

图像生成需要 OpenCode 的 `generate_image` 工具（提示词与输入图见 `research/notes/generation_log.md`），脚本不调用付费 API。

## 目录说明

```text
week-07/
├── README.md                 本文件（索引 + 结论）
├── questions.md              未决问题
├── research/
│   ├── design/design_doc.md  设计与方法
│   ├── journal/research_journal.md  2026-12-26 工作日志
│   ├── notes/sources.md      逐条来源与可信度评估
│   ├── notes/generation_log.{md,json}  提示词/输入/输出/成本
│   ├── outputs/report.md     完整报告（步骤 1–4、困难、工具分工）
│   ├── outputs/images/       生成原图 + 对比图 + 来源图
│   ├── outputs/3d/           GLB（小）、viewer、截图、GIF、对比图版、匾额/门细部图、metadata、vendor three.js
│   │   └── blender/          fengtian_taihedian.blend + 4 张 Cycles 渲染预览
│   └── references/references.md
├── sources/
│   ├── raw/                  manifest.json、images/（6 张，含许可）、texts/（原文+抽取文本）
│   └── processed/source_extracts.md
├── artifacts/                大工件（git 忽略；见 artifacts/README.md）
│   ├── 3d/                   GLB、纹理、turntable_frames/、metadata
│   └── blender/              fengtian_taihedian.blend、renders/
└── code/                     fetch_sources.py / build_3d.py / render_viewer.py / make_figures.py / blender_scene.py
```

## 许可与署名

参考图片来自 Wikimedia Commons：CC BY-SA 4.0（Marcin Białek、N509FZ、历史研究、Patrick20242023）、CC0（Balon Greyjoy）、Public Domain（ImMrDrake）。作者、许可链接与源页面逐条记录在 `sources/raw/manifest.json`，引用与再分发时请保留署名与相同方式共享要求。文档与自建模型/图像为本项目成果；生成图像由指定模型产出，按课程要求如实记录。
