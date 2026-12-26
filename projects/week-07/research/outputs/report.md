# 明朝奉天殿 vs 清朝太和殿 — Week 7 项目报告

**研究对象：** 北京紫禁城外朝正殿在明、清两代的两个历史阶段——明永乐十八年（1420）初建的**奉天殿**，与清康熙三十四年（1695）重建至今的**太和殿**。

**核心结论：** 这不是两座不同的房子，而是同一座殿在 1420–1695 年间被火灾、改建和改名反复重塑的结果。文献记下最大的奉天殿“广三十丈、深十五丈”（约 95.1×47.55 m），并称其“面阔九间”；今天所见的太和殿则是 63.96×37.2 m、面阔十一间，两侧斜廊在 1695 年改成了防火墙。图像模型即便拿到全部提示词，仍把“九间”画成了十一间；因此我用同尺度的 3D 模型把文献数字强行固定下来。

---

## 0. 交付物索引

| 内容 | 文件 |
|---|---|
| 来源清单与出处 | [`sources/raw/manifest.json`](../../sources/raw/manifest.json)、[`research/notes/sources.md`](../notes/sources.md)、[`research/references/references.md`](../references/references.md) |
| 原始材料 | `sources/raw/images/`（6 张 Commons 图片，含许可）、`sources/raw/texts/`（7 份 HTML/TXT + 维基文库节选） |
| 清洗后的摘录 | [`sources/processed/source_extracts.md`](../../sources/processed/source_extracts.md) |
| 全部提示词、输入、输出、成本 | [`research/notes/generation_log.md`](../notes/generation_log.md)、[`.json`](../notes/generation_log.json) |
| 图 1：有来源 vs 仅凭文字（并排对比） | [`research/outputs/images/comparison_informed_vs_naive.png`](images/comparison_informed_vs_naive.png) |
| 图 2：来源如何进入画面 | [`research/outputs/images/sources_to_image.png`](images/sources_to_image.png) |
| 生成的 A / B 原图 | [`fengtian_1420_informed.webp`](images/fengtian_1420_informed.webp)、[`fengtian_naive.webp`](images/fengtian_naive.webp) |
| 图 3：同尺度 3D 对比图版 | [`research/outputs/3d/comparison_3d_plate.png`](3d/comparison_3d_plate.png) |
| 交互式 3D 查看器 | [`research/outputs/3d/viewer.html`](3d/viewer.html)（本地起 HTTP 服务打开） |
| 3D 模型（GLB） | `research/outputs/3d/comparison_scene.glb`（约 2.2 MB）、`fengtian_1420.glb`、`taihedian_1695.glb`；可重新生成的独立贴图在 `artifacts/3d/textures/` |
| 3D 截图 / 转盘 GIF | `research/outputs/3d/screenshots/`、[`turntable.gif`](3d/turntable.gif) |
| 3D 参数与假设 | [`research/outputs/3d/model_metadata.json`](3d/model_metadata.json)（`build_3d.py --copy-small` 会同步复制到 `research/outputs/3d/`） |
| 未决问题 | [`questions.md`](../../questions.md) |
| 复现脚本 | `code/fetch_sources.py` → `code/build_3d.py --copy-small` → `code/render_viewer.py` → `code/make_figures.py`；说明见 [`code/README.md`](../../code/README.md) |

---

## 1. 选定的历史阶段与来源

我选择“1420 年初建成、1421 年即遭雷火焚毁的明奉天殿”作为复原目标，因为它最适合检验“来源是否真的改变了生成结果”：它**没有照片、没有实测图**，只有文字记载；而今天任何人输入“奉天殿”时，模型只能依据它见过的清太和殿和泛化的中国宫殿印象来画。

来源分四类，全部保留在 `sources/raw/` 并逐条记录了 URL、作者、许可、下载日期与 SHA-256：

1. **原始/官修文献与官方数据**
   - 《明史》卷六十八·舆服四「宫室之制」：永乐十五年作西宫、十八年建北京，“中朝曰奉天殿”；嘉靖三十六年三殿灾，四十一年“更名奉天殿曰皇极”。（维基文库点校本，rev. 14172645）
   - 故宫博物院「太和殿」：现存太和殿为康熙三十四年（1695）重建形制；面阔 11 间、进深 5 间、2377 ㎡、殿高 26.92 m、通高 35.05 m、重檐庑殿顶、三层汉白玉台基高 8.13 m、大吻高 3.40 m、10 走兽。
   - 《明世宗实录》卷 470“原旧广三十丈，深十五丈云”——**通过中新社 2020 年展览报道间接引用**：即面阔约 95.1 m、进深约 47.55 m；并称嘉靖重建时“缩小体量”、康熙三十四年重建时“拆除大殿两侧斜廊，改为防火墙”。
2. **二手但具体的研究/报道**
   - 光明网 2008《紫禁城：无处不住的数字准则》：明确写“明代奉天殿，面阔九间，进深五间，二者之比为 9∶5”，并以清太和殿“十一间”作对比。
   - 光明网《文摘报》2012《太和殿：四遭火焚》：1421/1557/1597/1679 四次火灾；奉天殿竖匾及“天不出头”改名争论。
3. **实物类比**
   - 故宫博物院「长陵」/ 中国文化研究院：长陵祾恩殿（1427）是现存明代九间、进深五间、重檐庑殿顶、三层汉白玉台基、60 根金丝楠木柱的大殿——永乐朝同一套宫殿语法下最接近奉天殿等级且仍站立的实物，但**不是**奉天殿本身。
   - 澎湃新闻·私家历史（李琮，2020-10-29，引程缙《紫禁城》2008.1 复原图）：清代太和殿原装**如意云纹满汉合璧斗匾**，匾上左满右汉（从匾额自身角度，即观者**左汉右满**），满文名 **amba hvwaliyambure deyen**；1913 年袁世凯才去掉满文、把汉文移到中央。这直接纠正了 3D 模型初版把清代匾额做成纯汉文矩形匾的错误。
4. **视觉参考（Wikimedia Commons）**
   - 太和殿正立面/全景、近景斗栱、竖匾（CC BY-SA 4.0 / CC0 / 公有领域）；
   - 明长陵祾恩殿正面/全景（CC BY-SA 4.0）。

来源的强弱与冲突已逐条写在 `research/notes/sources.md`；无法从原始实录直接核对、长陵祾恩殿面积数字冲突、九间是否含周围廊等问题写入 `questions.md`。

---

## 2. 图像生成：有来源的复原 vs. 仅凭一句话

两图使用**同一个模型**（`openrouter/sourceful/riverflow-v2.7-pro`，OpenCode `generate_image` 的默认模型）、同样的 `16:9` 和 `2K` 设置。完整提示词、输入图片、job ID 与成本记录见 [`research/notes/generation_log.md`](../notes/generation_log.md)。**说明：** A/B 两张图是 2026-12-26 的原始生成输出，保持原样不改；后来针对“传统字体/满文/隔扇门”的修订只作用于 3D 模型、Blender 场景与图版（见第 3 节）。

- **A（有来源约束）：** 4 张参考图（两张祾恩殿、两张太和殿/匾额）+ 约 300 词英文提示词，写入 95.1×47.55 m、九间五进、三层汉白玉台基、重檐庑殿顶、匾额“奉天殿”、两侧低矮斜廊而不是防火墙；并明确说明太和殿照片只借台基/瓦/彩画语法，不要借其 11 间、清匾与防火墙。
- **B（仅凭文字）：** 无参考图，一句 25 词的普通人描述：
  > “A photorealistic front view of Fengtian Hall (奉天殿), the main hall of the Forbidden City in Ming-dynasty China, under a clear sky.”

并排图版：[`comparison_informed_vs_naive.png`](images/comparison_informed_vs_naive.png)；来源→画面示意：[`sources_to_image.png`](images/sources_to_image.png)。

### 2.1 我的图像做对了什么，而仅凭文字的图错了或含糊？

| 维度 | A：有来源约束 | B：仅凭一句话 | 判断依据 |
|---|---|---|---|
| **视角与可核对性** | 正面、对称、近乎正立面，居中平视 | 3/4 俯视的“游客照”视角，右侧露出侧墙和配殿 | 正面视角才能比较开间和各层比例；B 的透视使立面测量不可能 |
| **体量与台基关系** | 主殿横向铺满上层台基，呈约 2:1 的宽扁体量 | 主殿相对台基明显偏窄，两侧露出高红墙、院墙和配殿，是今天太和殿的尺度感 | 文献：95.1×47.55 m（≈4522 ㎡）≈ 今太和殿（63.96×37.2 m、2377 ㎡）的 1.9 倍；台基与建筑的比值是最直观的差异 |
| **两侧翼布局** | 主殿两侧接低矮的**斜廊**和较小配殿 | 两侧是**高而实心的红墙**（防火墙）及清式院墙 | 中新社 2020：康熙三十四年重建“拆除大殿两侧斜廊，改为防火墙” |
| **匾额** | 竖匾“奉天殿”，蓝底金字，字形清晰 | 匾额也大致写成“奉天殿”，但笔画略糊、边框更繁复 | 见 2.3：这一点 B 碰巧做对了一部分；A 的竖匾形式参考了清宫竖匾实物与《文摘报》关于奉天殿竖匾的记载 |
| **明代建筑语汇** | 参考祾恩殿：重檐庑殿顶、朱柱、菱花槅扇、青绿彩画 | 更接近清太和殿的装饰密度和和玺彩画套路 | 可直接对比 `sources/raw/images/lingendian_front_patrick20242023.jpg` |

**必须诚实说明的失败：** A 图虽然提示词写了“nine bays across the front (面阔九间)”，但把正面放大后数柱子（从左到右 12 根柱、11 个开间），实际生成的是 **11 开间**，和清太和殿一致，而不是文献的九间。也就是说，图像模型在“开间数”这一最可验证的文献事实上**没有服从提示词**，落回了它对太和殿的先验。这也是我坚持再做 3D 模型、在几何里把开间固定为九间的原因之一。

同时，B 图在匾额文字上并非全错：它知道奉天殿是太和殿的旧名，也画出了竖匾，这提醒我们“无来源”的输出不一定每一项都错——它错在**整个建筑形制与尺度依据**，而不是名字本身。

### 2.2 哪些来源真正改变了画面，以及如何使用？

| 来源 | 写进提示词/输入的做法 | 画面上可指认的结果 |
|---|---|---|
| 《明世宗实录》卷 470（经中新社 2020 引用）“广三十丈，深十五丈” | 换算为 95.1×47.55 m，写成“roughly twice the footprint of today's Taihedian… fills the upper tier of the terrace”；并要求主殿横向铺满台基 | A 图的正面宽度占满画面与台基，横向展开；B 图的殿身相对台基偏窄，是清太和殿的默认比例 |
| 光明网 2008：明代奉天殿“面阔九间，进深五间” | 明确写入“nine bays across the front (面阔九间)… nine bays of red lattice doors” | **未完全成功**：A 仍生成 11 间；这是提示词约束的边界，3D 模型按九间建模并在图版中注明 |
| 中新社 2020：康熙三十四年“拆除两侧斜廊，改为防火墙” | 写入“Low covered side corridors (斜廊)… toward side pavilions, as in the Ming layout before 1695; no tall solid red fire walls” | A 两侧出现低矮廊屋/配殿与歇山小殿；B 保留太和殿式高红墙与院墙 |
| 《明史》卷 68 与《文摘报》：1420 年名“奉天殿”，嘉靖四十一年改“皇极殿” | 指定匾额文字自上而下为“奉天殿（not 太和殿）”，参考太和殿竖匾实物但替换题名 | A、B 都大致写出“奉天殿”；A 字形更清楚，B 的边框更花哨 |
| 澎湃新闻 2020（引《紫禁城》2008.1 复原图）：清太和殿原装**满汉合璧如意云纹斗匾**，观者左汉右满；满文 `amba hūwaliyambure deyen`；1913 年才去满文 | 用于**修订后的 3D 模型**：清匾改为红地金云纹斗匾 + 观者左汉（楷书“太和殿”）右满（竖排满文）；明匾改传统楷体繁体字形与回纹金边 | 3D 截图/close-up 图版（`plaque_door_closeups.png`）可直接看到左汉右满与云纹斗匾；注意：A/B 图像是修订前生成的，仍保持原样，生成记录未改 |
| 长陵祾恩殿照片（IMG-LED-01/02） | 作为参考图输入，并指定为“Ming nine-bay double-eave hip roof, red columns, lattice doors and Ming painted brackets”的范本 | A 的朱柱、槅扇、斗栱与彩画更接近祾恩殿的明代实物；弥补了没有奉天殿照片的空缺 |
| 清太和殿照片（IMG-THD-01/02/04） | 作为参考图输入，但提示词限定“only for the three-tier marble terrace and stairway, yellow glazed tiles, bracket detail and overall imperial architectural grammar — NOT for its eleven-bay width, Qing plaque, or solid fire walls” | A 得到正确的三层汉白玉台基、御路、黄瓦和斗栱层；但模型仍把清式的密集斗栱和 11 间带进来了（见下） |

### 2.3 生成器在两张图里仍然发明了什么？

**两张图共同发明的：**
- 具体斗栱数量、出跳、彩画纹样、瓦垄密度（A 和 B 都偏清式和玺彩画风格）；
- 门窗槅心图案、门钉、柱础、栏杆望柱数量与雕饰；
- 脊兽的具体数量/顺序（太和殿应为 10 个走兽，但图像中无法可靠计数）；
- 屋脊正吻的造型细节、翼角起翘曲线；
- 台基前多个楼梯的具体组合（三出陛是今太和殿的特征；1420 年奉天殿台基的实际踏道布置没有来源）；
- 人物、衣着、天气、光线、石材纹理与地面铺装——全部是模型补全，非史料。

**A 图额外的问题：**
- 被生成成 **11 开间**而非文献九间（已由数柱确认：12 柱、11 间）；
- 屋顶与斗栱细节仍带有明显的清太和殿先验（因为两张太和殿照片同时作为输入）；
- 两侧配殿/斜廊的具体形式、屋面曲线、建筑高度都是推测——文献只告诉我们“有斜廊”，没有给尺寸和外观；
- 匾额的外框装饰是模型自创（Ming 竖匾实物无存；蓝底金字参考的是清宫竖匾）。

**B 图额外的问题：**
- 基本是“把现存清太和殿加一块‘奉天殿’匾”的合成想象：包括两侧高红墙、清式院墙、右侧配殿、3/4 俯视构图；
- 匾额字形轻微扭曲（“天”字结构不正），边框带模型自创的繁复装饰；
- 没有任何可反映 95.1×47.55 m 特大体量的比例线索。

---

## 3. 3D 模型：把文献数字固定进几何

### 3.1 路线选择（混合：Python 参数化建模 + Blender 装配/渲染 + three.js 互操作）

- 起初 `Get-Command blender` 和 `Program Files` 都没有找到 Blender；下载 Blender 4.5.1 便携版（381 MB）到 76% 时连接重置失败，于是先用 Python/trimesh 做参数化建模。**后来发现本机桌面已装有 Blender 5.4 Alpha**（`%USERPROFILE%\Desktop\blender-5.4.0-alpha+main.fbe82a461016-windows.amd64-release\blender.exe`），因此补做了 Blender 路线：用 `code/blender_scene.py` 以无头模式导入 `comparison_scene.glb`，设置灯光/相机与世界，保存 `.blend` 并渲染 4 张 Cycles 预览（`research/outputs/3d/blender/`）。
- 环境中没有 Tripo / Hunyuan3D / Meshy / Rodin 的 API key 或积分，因此没有调用 image-to-3D 服务；
- 最终路线是：**agent 用 Python/trimesh 程序化生成几何 → 导出 GLB → (a) three.js 交互查看器/截图/GIF；(b) 导入 Blender 保存 .blend + Cycles 渲染**。全部代码在 [`code/build_3d.py`](../../code/build_3d.py) 与 [`code/blender_scene.py`](../../code/blender_scene.py)，参数、假设、三角形数写入 `model_metadata.json`，可完全复现。
- 3D 模型是本项目里**唯一能精确执行“面阔九间、95.1×47.55 m”**的成果——它纠正了图像模型的两处失败（A 图的 11 间、B 图的清式默认）。

### 3.2 两个殿的建模参数（同一比例尺）

| 参数 | 明·奉天殿（1420，复原假设） | 清·太和殿（1695，现存） | 来源 |
|---|---|---|---|
| 面阔 × 进深 | **95.1 × 47.55 m** | **63.96 × 37.2 m** | 《明世宗实录》卷470（中新社引）；故宫博物院/中新社 |
| 面阔开间 / 进深间数 | **9 / 5** | **11 / 5** | 光明网 2008；故宫博物院 |
| 台基 | 三层汉白玉须弥座，总高 8.13 m（同现存太和殿，按大尺度略放宽台面） | 三层汉白玉须弥座，总高 8.13 m | 故宫博物院（现存数据外推到明代同一台基） |
| 殿身高 | 34.41 m（**推定**：26.92 × 47.55/37.2 = 34.41） | 26.92 m | 明殿高无文献；清殿高为故宫博物院数据 |
| 通高 | 42.54 m（推定，含台基） | 35.05 m | 同上 |
| 屋顶 | 重檐庑殿顶、黄琉璃瓦、正吻、走兽、翼角 | 同左 | 明《明史》+ 长陵祾恩殿类比；清为故宫博物院数据 |
| 两侧翼 | 低矮**斜廊** + 小配殿 | 高 **防火墙**（红墙黄瓦帽） | 中新社 2020 |
| 匾额 | 竖匾“奉天殿”：传统楷体（华文楷体）繁体字形、蓝底金字、回纹/如意云头金边、红地背板；**“奉天殿”三字繁简同形，区别在书体** | **清式如意云纹满汉合璧斗匾**：红地金云纹边框 + 蓝底金字；观者左为汉文楷书“太和殿”，右为竖排满文 `amba hūwaliyambure deyen` | 明：《文摘报》2012 +传统书体（原匾颜色无存，蓝底金参考清制）；清：澎湃新闻 2020 / 程缙 2008.1 复原图；Commons 匾额照片 |
| 隔扇门 | 每间 4 扇隔扇门：上部槅心为三交六椀菱花意象的密集菱格+六瓣团花，中部绦环板如意云纹，下部裙板团龙团花；上设横披窗；3D 门簪 4 枚、铺首衔环、面叶、抱框、门槛、抱框与门槛石 | 同左（清式朱漆与金色格心） | 门窗做法参照太和殿/长陵祾恩殿照片的**意象化程序建模**，非实测纹样；见 `plaque_door_closeups.png` |
| 台基前陈设与人物 | 仅放示意人物与石路（比例参照）；**不把清代月台陈设当作明代事实** | 铜龟/铜鹤/香炉等为简化示意图 | 文物图片来源仅为清太和殿 |

**明确的建模假设（均写入 `model_metadata.json` 与 `questions.md`）：**
- 明奉天殿高度无文献，用太和殿高 × 进深比（47.55/37.2）推定为 34.41 m（通高 42.54 m）；
- 明殿的台基沿用现存三层台基“同等级”的假设，台面按殿身外扩；台基踏道的具体布置、斜廊和配殿的开间/高度为示意；
- 屋顶曲线、斗栱简化成条带与金块、门窗为面板+金色窗棂，不追求构件级准确；模型用于**比较体量、开间数、侧翼布局**，不是测绘图。

### 3.3 交互式查看器 + 渲染产物

- 打开方式（需要本地 HTTP 服务以加载 ES module 与 GLB）：
  ```powershell
  cd research/outputs/3d
  python -m http.server 8765
  # 浏览器打开 http://127.0.0.1:8765/viewer.html
  ```
- 查看器功能：总览 / 明殿 / 清殿切换；正面 / 斜侧 / 俯视视角；自动旋转；标注开关；拖拽旋转/缩放/平移。
- 静态截图（共 9 张）：`research/outputs/3d/screenshots/01_overview_front.png`（带 UI 界面示意）、4 张 `clean_…`（无 UI，供图版使用：`clean_overview_front/threequarter`、`clean_ming_front`、`clean_qing_front`）以及 4 张细部特写 `closeup_ming_plaque.png`、`closeup_qing_plaque.png`、`closeup_ming_doors.png`、`closeup_qing_doors.png`。
- 转盘 GIF：`research/outputs/3d/turntable.gif`（48 帧，约 2 MB）。
- 同尺度对比图版：`research/outputs/3d/comparison_3d_plate.png`。
- 匾额与隔扇门细部图版：`research/outputs/3d/plaque_door_closeups.png`（明/清匾额 + 明/清隔扇门 2×2 拼图）。
- 视角修订：正面视角改为近人眼平视（微仰），不再是从高处俯视——既符合“从庭院看正殿”的观看方式，也避免深檐把匾额下缘和门扇上部遮住（3D 初版的匾额曾被下层屋面挡住下半截）。
- 所有 three.js 渲染均由 `code/render_viewer.py` 用 Playwright 驱动本机 Microsoft Edge（headless + software WebGL）生成；three.js r160 已复制到 `research/outputs/3d/vendor/`，离线可用。
- **Blender 场景与渲染：** 桌面上的 Blender 5.4 Alpha 通过 `code/blender_scene.py` 导入 GLB，保存为 [`research/outputs/3d/blender/fengtian_taihedian.blend`](3d/blender/fengtian_taihedian.blend)（约 2.0 MB，含两殿、灯光、相机），并用 Cycles CPU（24 samples + denoise，1280×720）输出 4 张预览：`blender_overview_front.png`、`blender_overview_threequarter.png`、`blender_ming_front.png`、`blender_qing_front.png`。`.blend` 与 4 张 PNG 同时保存在 `research/outputs/3d/blender/`；仓库不保留重复副本，重新运行 `blender_scene.py` 时会生成到 `artifacts/blender/`。

---

## 4. Step 4：我拿模型做了什么

1. **同尺度并置对比场景**（`comparison_scene.glb`）：把两殿放在同一地面、同一相机下，直接看到 95.1 m vs 63.96 m 的差异，以及九间 vs 十一间、斜廊 vs 防火墙的差别。
2. **交互式网页查看器**：可作为课堂演示或继续扩展为“明清宫殿演变”小展览的入口。
3. **Blender 场景（.blend）**：可直接在 Blender 中打开继续改模型、换材质、做动画或渲染更高分辨率图；已附带相机与灯光，按 `F12` 即可复现预览。
4. **转盘 GIF + 图版**：用作课堂展示的视频/图片材料。
5. 单独的 `fengtian_1420.glb` / `taihedian_1695.glb` 可用于后续放入游戏/展览场景或与照片合成。

---

## 5. 每个工具做了什么，AI 做了什么，我自己核对了什么

| 工具/环节 | 做了什么 | AI（agent）做了什么 | 人工/脚本核对 |
|---|---|---|---|
| `generate_image`（riverflow-v2.7-pro） | 生成 A/B 两张图 | 写提示词、选择 4 张参考图、发起两次（含一次失败重试） | 逐张查看；裁切放大匾额和立面；数 A 图正面柱数（12 柱=11 间），确认它违反“九间”提示；确认 B 图匾额大致为“奉天殿”而不是错名 |
| 网络与下载脚本 (`fetch_sources.py`) | 下载 Commons 缩略图、官方页面与维基文库文本 | 选择来源、写公开 API 抓取、记录许可/作者/URL/SHA-256 | 逐页检查文本摘录是否与引用一致；在微信、SSL/403 失败时换用可访问的官方/转载页 |
| 程序化 3D (`build_3d.py`) | 生成两殿 GLB、纹理、metadata | 编写参数化几何（台基、栏杆、柱网、四扇隔扇门/横披窗/门簪/铺首/面叶、斗栱条带、重檐屋面、正吻、翼角、斜廊/防火墙）；绘制传统楷体匾额、满汉合璧云纹斗匾、槅心菱花格与裙板团龙纹贴图；用 Edge/Playwright + Mongolian Baiti 渲染竖排满文（Pillow 无 HarfBuzz） | 用 Python 检查三角形数和包围盒；在浏览器中逐视角检查并裁切特写核对匾额文字/门格心；发现并修复三处 bug（见第 6 节）、两处共面重叠（第 4 条）以及一处 **UV 缺失**（门扇贴图因未写 TEXCOORD 只显示纯色，修复后槅心菱花与团龙纹才显示）；核对 GLB 材质、纹理、TEXCOORD 与节点命名 |
| three.js 查看器与渲染 (`viewer.html`, `render_viewer.py`) | 交互预览、截图、转盘 GIF | 编写场景、相机预设、灯光、标签与 UI；Playwright 自动化渲染 | 检查每张截图；确认同尺度、标注锚点、匾额可读；检查 GIF 帧数与大小 |
| Blender (`blender_scene.py`, Blender 5.4 Alpha) | 导入 GLB、保存 .blend、Cycles 渲染 4 张预览 | 编写无头 Blender 脚本：导入 GLB、建灯光/相机、设置渲染参数并保存 | 检查 4 张 Cycles 渲染；发现黑色面并定位到共面重叠/门板被墙遮住，回到 `build_3d.py` 修复后重渲染确认 |
| 合成图版 (`make_figures.py`) | 图 1、图 2、图 3 | 排版、文字说明、调色 | 逐图检查文字是否溢出、图注是否与实际画面一致（例如把“11 间式立面”从对 B 的描述中删去，因为 B 的开间数无法从透视图可靠计数） |

---

## 6. 实际遇到的困难（含具体例子）

1. **图像模型不听“九开间”的指令。** 在 A 图提示词里我写了两次 nine bays / 面阔九间，并给了长陵祾恩殿的九间照片；生成结果仍是 **12 根檐柱、11 个开间**（我在图上从左到右数出 12 根红柱，与清太和殿一致）。这暴露了生成模型的“先验惯性”：历史数字写在提示词里并不等于会忠实执行。解决办法是把开间、面阔/进深写进 3D 参数化建模，让几何强制为九间、95.1×47.55 m。
2. **参考图本身会“污染”结果。** 为了拿到正确的三层汉白玉台基、黄瓦和斗栱，我们输入了太和殿照片；结果 A 图虽然改掉了防火墙、换上了奉天殿匾，但斗栱密度、彩画和立面节奏仍偏清式。提示词里写了“NOT for its eleven-bay width, Qing plaque, or solid fire walls”，模型只执行了一部分。
3. **3D 建图的三次技术坑（已修复并留痕）：**
   - 第一次渲染整个场景“翻倒”、地面竖起来：trimesh 保持内部 Z-up，而 glTF/three.js 是 Y-up；加入 `Rx(-90°)` 变换 `(x,y,z)→(x,z,−y)` 后解决；
   - 第二次屋顶只有右半边：网格参数 u 用了 0…1 而坐标按 −1…1 使用，屋顶只剩半幅；改为 `u = 2*j/cols − 1` 后完整；
   - 匾额一开始被上层屋檐挡住且上下颠倒：把匾额移到下层屋顶上缘之外、下调到上檐以下，并修正 UV 的 v 方向后显示正确。
4. **Blender 其实就在桌面，但一开始没找到；用它渲染后又发现共面重叠 bug。** 最初只查了 PATH 和 `Program Files`，以为没有 Blender，便携包下载到 76% 还失败了；经用户提醒在桌面找到 `blender.exe`（5.4 Alpha）。用它导入 GLB 后，Cycles 渲染里门板和台基立面出现黑块——排查发现两处几何错误：①门板中心放在 `-D/2+1.28`，而核心墙前表面在 `-D/2+1.2`，门板被墙挡住且与墙面共面；②台基的 `marble_dark` 檐口其实是一整块 0.22 m 厚、盖住整个台面的板，与台基顶面共面。在 three.js 里因 DoubleSide/绘制顺序看不出来，在 Blender 中变成自相交阴影。修复：把门板前移到 `-D/2+1.08`（留 0.04 m 间隙）、把檐口改为只沿四边的一圈细条并下沉 0.02 m（同时把防火墙瓦帽抬高 0.02 m）；重新生成 GLB 与全部渲染后 Blender 预览干净。环境也没有 Tripo 等 image-to-3D 服务的 key。
5. **一手文献没有直接看到。** 《明世宗实录》卷 470 的原句“原旧广三十丈，深十五丈云”是从中新社/中国日报稿转引的；维基文库上的《明世宗实录》是另一部四卷节本，不含卷 470。长陵祾恩殿的面积为 1956 ㎡（中国文化研究院）与 1138 ㎡（故宫页面）冲突。这些都在 `questions.md` 中标为未决。
6. **匾额字体/满文/门细节修订中遇到的三个具体问题：**
   - **满文竖排不能用 Pillow 直接画**：本机 Pillow 报 Raqm 不可用（无 HarfBuzz），`Mongolian Baiti` 的基本布局无法让满文字母连写；改用 Playwright 驱动 Edge 以 CSS `writing-mode: vertical-lr` 渲染满文为透明 PNG（Chromium 自带 HarfBuzz），再合成进匾额贴图。满文名取 `amba hūwaliyambure deyen`（澎湃新闻 2020），竖排效果与文中复原图对照确认。
   - **门扇贴图不显示**：初版给门扇平面只赋了材质贴图，忘记给合并后的网格写 UV（`TextureVisuals` 没有 `uv=`）；GLB 里 `door_leaf` 材质有图片却无 `TEXCOORD_0`，three.js 只能采样到角落的暗红纯色——门看起来仍是平板。Blender 导入时用生成坐标“碰巧”显示了纹理，掩盖了问题。在 `add_textured` 中记录每扇门的 UV 并在合并时 `np.vstack`、断言 UV 数=顶点数后修复。
   - **匾额被屋檐挡住 + 满文在说明文字中变豆腐块**：正面相机初版是 8–10° 俯视，匾额下缘被下层屋面遮挡；改为近人眼平视（视点高度约 2–15 m）并前移匾额到上檐外沿之前；`plaque_door_closeups.png` 图注中的满文 Unicode 在微软雅黑下缺字（□□□），已改为拉丁转写，图像中的满文由蒙古文白体（Mongolian Baiti）正常渲染。
7. **门/匾的纹样是程序化意象，不是实测数据。** 槅心“三交六椀菱花”用菱形网格 + 六瓣团花近似；裙板团龙用螺旋+云头近似；云纹斗匾用红色圆瓣 + 金环拼出云头轮廓。它们提高了细部可读性，但不能当作建筑测绘或纹样复原图使用（见 `questions.md`）。

---

## 7. 未决问题（摘要）

详见 [`questions.md`](../../questions.md)。主要几条：
- 1420 年奉天殿的实际高度、屋顶曲线、斗栱/彩画细部无直接文献或图像，3D 中 34.41 m 的殿高是按进深比例推定的假设；
- “面阔九间”是否包含周围廊存在不同理解；是否有 10 开间/11 开间正身加周围廊的可能，需要查阅《明世宗实录》原卷或建筑史专论；
- 明奉天殿匾额的实际底色/边框/字体无存，图像中的蓝底金字是借用清宫竖匾的合理推测而非史料；
- 那尊“康熙三十四年原件”的 10 个脊兽与 1420 年的脊兽数量是否相同无法确定；
- 长陵祾恩殿面积与尺寸的二手数字冲突。

---

## 8. 成本与文件

- 图像生成：记录为 **$0.00**（模型目录标价 input $0 / output $0；工具未返回账单回执，实际计费未验证）；一次因并发额度限制失败、未产生输出。
- 3D 建模、three.js 渲染、Blender 导入/Cycles 渲染、合成：本地运行，**$0**。
- 大文件：已清理重复副本；`artifacts/`（git 忽略）目前只保留 `artifacts/3d/textures/` 的 5 张独立贴图与 `artifacts/README.md`。重新运行构建/渲染脚本会在 `artifacts/3d/`、`artifacts/3d/turntable_frames/`、`artifacts/blender/` 重新生成 GLB、metadata、48 帧 PNG 与 Blender 副本。正式成果在 `research/outputs/3d/`：小 GLB、约 2.0 MB 的 `.blend`、4 张 Blender 预览、9 张截图（1 张带 UI + 4 张 clean + 4 张细部特写）、GIF 与图版（均低于课程“几 MB”阈值）。
