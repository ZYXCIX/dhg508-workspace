# Blockbench · Minecraft 像素模型

> 目标：把人物与五个场景都推进到可编辑的 Blockbench 模型。
> 已在 Blockbench 中打开 `cast.bbmodel` 验证：模型与 64×64 内嵌图集均可读。
> 五场场景模型 `gate / road / archive / court / river` 同样是原生 `.bbmodel`，可直接改建筑、器物与配色。

## 文件

| 文件 | 内容 |
|---|---|
| `cast.bbmodel` | 三人并排：孔子（左）、老子（中）、竖子（右）；先开这个看整体 |
| `kongzi.bbmodel` | 孔子单体：章甫冠、蓝袍、短须、蔽膝、玉佩 |
| `laozi.bbmodel` | 老子单体：玄冠、赭袍、白色长须 |
| `shu.bbmodel` | 竖子单体：布巾、灰袍、短衣，露腿 |
| `kongzi_seated.bbmodel` | 孔子坐姿：折叠腿、下降 4px 的躯干与头 |
| `laozi_seated.bbmodel` | 老子坐姿：折叠腿、白须垂到胸前 |
| `shu_seated.bbmodel` | 竖子坐姿（备用） |
| `gate.bbmodel` | 一 · 鲁城门：城墙、门洞、城楼、旗、道路、车、两马、树 |
| `road.bbmodel` | 二 · 宋郑之野：土路、积水、大树、断轴车、石、远山 |
| `archive.bbmodel` | 三 · 守藏室：夯土墙、纸窗、梁、书架与简、案、铜灯、席 |
| `court.bbmodel` | 四 · 庭院弈棋：院墙、廊柱、树、十七路棋盘、20 手棋、侧席、席、灯（孔老对坐，我在一旁看） |
| `river.bbmodel` | 五 · 洛邑河边：河岸、水面、芦苇、柳、渡船、洛邑城墙剪影 |
| `cast_texture.png` | 64×64 像素图集；已内嵌进全部 `.bbmodel` |
| `cast_preview.png` | 三人预览图（viewer 截图） |
| `scene_preview.png` | 守藏室第一人称预览（scene 截图） |
| `viewer.html` | 浏览器预览：直接读 `.bbmodel` 的方块和 UV |
| `scene.html` | 守藏室第一人称场景（旧版，房间为程序生成） |
| `journey3d.html` | **五场第一人称 3D**：读五个场景 `.bbmodel`，1–5 换场 |
| `build_models.py` | 可重跑：改颜色/尺寸/布局后重新生成全部文件 |

![三人预览](cast_preview.png)

![守藏室第一人称](scene_preview.png)

![鲁城门 · 五场 3D](journey3d_preview.png)

![庭院弈棋 · 五场 3D](journey3d_court.png)

![洛邑河边 · 五场 3D](journey3d_river.png)

## 打开

1. 安装 [Blockbench](https://www.blockbench.net/)。
2. `File → Open Model`，选 `cast.bbmodel`。
3. 在 `Textures` 面板确认 `cast_texture.png` 已内嵌；不需要外部贴图。
4. 在 `Outliner` 里展开 `kongzi` / `laozi` / `shu`；单体文件里有 `legs` / `body` / `armL` / `armR` / `head` 分组。
5. 场景文件按 `ground` / `architecture` / `props` / `plants` 分组，改建筑或器物时先展开对应组。

## 五场 3D

```bash
python -m http.server 8000
# 五场总览：http://localhost:8000/code/blockbench/journey3d.html
# 直达某场：journey3d.html?scene=gate|road|archive|court|river
# 守藏室旧版：http://localhost:8000/code/blockbench/scene.html
```

**不能双击打开**：页面用 ES module + `fetch` 读 `.bbmodel`，`file://` 下会被浏览器拦截，只会停在「正在读取…」。在项目根目录双击 `serve-3d.cmd`，或手动起服务器再访问上面的地址。

- 镜头仍是第一人称「我」（南宫敬叔）：机位约 20–24 px，画面里不出现我的身体。
- **入场页**：首次进入显示标题页（周 · 适周 · 五场按钮 · 「进入」）；按 Enter、点「进入」或直接点某一场开始。`?scene=…` 与 `?skip=1` 会跳过入场页。
- **人物会走动**：城门／雨路／河边的站立人物各有一个小的活动范围，空闲 1–4 秒后自己走几步、停下、转回原来的朝向；说话时停住，用点头和手势代替走动。
- **发言有表情**：说话人张嘴（连续开合）、抬手、点头；听者按台词切换表情（平静／思量／柔和／严峻／惊讶／怅然），眉毛抬落、眼睛收窄或睁大，并随机眨眼。表情写在 `SCENES` 每句的 `mood` 与 `listen` 上。
- 1–5 换场，← → 换该场台词，A 巡场，P 切像素，R 重置视角；拖拽转头、滚轮调视野。
- 画质：默认按原生分辨率渲染（像素化关闭）；按 P 或加 `?px=2` 回到 2× 像素化。高 DPI 屏会按 devicePixelRatio 提高渲染分辨率。
- 调试：`?debug=1` 显示每个人物的位置、走动／说话状态与腿的摆角；`?warm=5` 先把表演快进 5 秒（截图用）。
- 每场只放该场需要的人物：城门/雨路是孔子 + 竖子，守藏室是坐姿孔老，庭院是坐姿孔老对弈（我在侧面观战），河边是孔子 + 竖子 + 转身离去的老子。
- 天气与光：城门晨光、雨路 760 条雨丝、守藏室灯焰与尘埃、庭院灯笼与落叶、河边月光与水面反光。
- 棋盘为十七路、20 手拟构开局；最后一手（白 9,9）用红环标出，与 2D 影片一致。3D 棋子不是方块，而是压扁的球体（透镜形，带 Phong 高光），尽量接近真实棋子；最后一手用棋盘上的红色圆环标出。`.bbmodel` 里仍是方块占位，便于在 Blockbench 里改坐标。

## 规格

- **坐标**：Y 向上，脚底 `y=0`，头顶约 `y=32`，冠顶约 `y=36`；正面朝 `+Z`。
- **比例**：头 8×8×8，躯干 10×12×6，臂 4×12×4，腿 4×12×4；孔子/老子加长袍，竖子短衣。
- **场景尺度**：1 单位 ≈ 人物 1/32 身高；城墙高 46，城楼顶 81，院墙 30，守藏室 64×126×46（2026-11-25 扩建，原 44×90×36）。
- **贴图**：64×64，8×8 色块图集；人物用 24 色，场景扩到 55 色（石、土、水、瓦、灰泥、木、竹简、席、灯、火、布、月、马、苇）。
- **分组**：人物 `legs`（腿/脚）、`body`（袍/腰带/蔽膝/玉）、`armL`/`armR`（袖/袖口/手）、`head`（头/发/耳/眼/眉/鼻/口/须/冠）；场景 `ground` / `architecture` / `props` / `plants`。
- **眼睛**：Minecraft 式「眼白 + 瞳孔」——`eye_l/eye_r` 为浅色眼白，`pupil_l/pupil_r` 为深色瞳孔；眨眼与表情收窄时两层一起缩放，不会只动眼白。
- **表情**：`brow_l` / `brow_r` 是唯一为表情新增的几何；`journey3d.html` 通过转动眉毛、缩放眼睛与嘴、点头来演表情，六个面 UV 与图集不变。老子的眉毛用稍深的白色（`brow: 11`），避免和白眼球、白胡子糊在一起。
- **可改**：颜色在 `build_models.py` 的 `PATCHES` / `PALETTES`；人物尺寸在 `make_character()`，场景在 `gate_cubes()` / `road_cubes()` / `archive_cubes()` / `court_cubes()` / `river_cubes()`。


## UV 说明

当前是「色块图集」：每个方块六面共用同一个 8×8 色块，方便统一换色。  
如果要画标准 Minecraft 皮肤（脸、袍纹、边缘分别绘制），在 Blockbench 里选中方块 → `UV` → `Box UV` / `Unfold` 重新分配，再在纹理上画细节。

## 导出到别处

- **Minecraft Java 实体**：`File → Export → Java Entity`，得到 `kongzi.java.json` + `kongzi.png`；注意 Java 实体模型有 64×64 贴图与骨骼约定。
- **Bedrock**：`File → Export → Bedrock Geometry`。
- **网页 3D**：`File → Export → GLTF/GLB`（若当前 Blockbench 版本没有内置 GLTF 导出，先装 GLTF Exporter 插件），再用 Three.js 加载。
- **当前影片**：`code/journey.html` 仍是 2D Canvas，不会自动加载 `.bbmodel`。要用这些模型，二选一：
  1. 在 Blockbench 里导出**正交前/侧/3/4 视角 PNG 序列**，作为 sprite sheet 接进 Canvas；
  2. 直接看 `code/blockbench/journey3d.html`：它按 `.bbmodel` 的原始坐标逐方块搭场景，是真正的 3D 版。
- 场景模型体量大（城门 101 块、守藏室 145 块），导出 GLB 时先按组隐藏不需要的部分。

## 预览

```bash
python -m http.server 8000
# 三人模型：http://localhost:8000/code/blockbench/viewer.html
# 五场 3D：http://localhost:8000/code/blockbench/journey3d.html
# 守藏室（旧版）：http://localhost:8000/code/blockbench/scene.html
```

`viewer.html` / `scene.html` / `journey3d.html` 用 `fetch` 读取 `.bbmodel`，所以必须走 http；直接双击会被浏览器拦截。
`scene.html` 与 `journey3d.html` 都是第一人称：镜头在南宫敬叔的位置，画面里没有他。

## 边界

- Minecraft / 方块像素是现代游戏语汇，不是史料；服色、冠式、胡须、车制、灯具仍是设计拟构。
- 城门形制、院墙高度、洛邑城墙剪影都是布景，不是考古复原。
- 围棋 17 路是工作假设；20 手开局是拟构，不是出土古谱。
- 这些文件是**美术源文件**，不是考古复原，也不是可直接游玩的 Minecraft 资源包。
