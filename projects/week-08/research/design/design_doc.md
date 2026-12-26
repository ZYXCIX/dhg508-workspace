# 项目设计文档：孔子适周问礼 · 3D 自主 Agent 历史模拟

## 项目标题
**孔子适周问礼（约公元前518年 · 东周洛邑）——基于 Blockbench + Three.js + Blender 与双自主 Agent 的证据分级历史模拟**

## 项目文件
- [研究日志](../journal/research_journal.md)
- [证据矩阵](../notes/evidence_matrix.md)
- [生成与 API 成本日志](../notes/generation_log.md)
- [参考文献](../references/references.md)
- [未决问题](../../questions.md)

## 核心两三句话陈述
> 本模拟让使用者以鲁国随行弟子**南宫敬叔**的视角，步入 Blockbench 构建的春秋晚期东周洛邑院落，在可自由观察与漫游的 3D 空间中见证并参与孔子向周守藏室之史老聃问礼、观明堂四门墉画、读后稷庙三缄金人背铭及注水试宥坐欹器的全过程，并随时检视每一处建筑、器物、人物与世界规则的史料证据等级。使用者由此获得的历史认识是：“孔子适周问礼”并非单一现场实录，而是由《礼记·曾子问》的具体丧祭变礼问答、《史记》的去骄气多欲赠言与《孔子家语》《庄子》的观周寓言层累而成的文化记忆——把 evidenced（有据）、inferred（推论）与 invented（虚构）拆开展示，既呈现了周礼衰微之际早期儒道“守礼明制”与“深藏守雌”的思想张力，也让历史复原的证据边界清晰可见。

## 背景与语境
《史记·孔子世家》记鲁南宫敬叔请于鲁昭公，获赐“一乘车，两马，一竖子俱”，与孔子适周问礼、见老子。不同时代文本对这一文化记忆各有侧重：
- 《礼记·曾子问》保存了最具体可考的礼学内容（孔子四引“吾闻诸老聃”：助葬遇日食止柩听变、宗庙群主迁藏必跸、史佚下殇用棺、伯禽金革变礼）；
- 《史记·老子韩非列传》记老聃为“周守藏室之史”与“去骄气与多欲、良贾深藏若虚”之诫；
- 《孔子家语·观周》补充了明堂四门墉画、后稷庙右阶三缄其口金人长铭；
- 《荀子·宥坐》记载了宥坐欹器“虚则欹、中则正、满则覆”的注水实验（原记于鲁桓公庙）；
- 战国《庄子·天运》则把会面改写为“行年五十有一，南之沛见老聃”，属后世道家叙事层累。

## 研究问题
1. 如何把史料中分散的“地点、器物、人物、规则”逐一标注为 `evidenced / inferred / invented`，让玩家在交互中直接看见历史复原的证据边界？
2. 如何让孔子与老聃作为真正的自主 Agent 仅根据局部感知提议 JSON 动作，由世界引擎（而非语言模型）裁决移动可达性、隔室听觉、欹器三态物理与时代错置拦截？
3. 如何把 Blockbench 原生 `.bbmodel` 像素模型作为单一几何真相源，同时导出至 Three.js 实时交互网页和 Blender 5.4 Cycles 高清渲染？

## 范围
- **包含**：5 节点东周礼院空间；21 个带三态证据分级的地点/人物/器物/规则；**28 段核心史料原文**（19 条来源：含新增《论语》8 篇、《道德经（道藏本）》、《礼记·礼运》）与时代可感知过滤；孔子、老聃两个真实 API 驱动的自主 Agent（言行逻辑守则、`focus` 面向系统、自由演算自动模式）；玩家（南宫敬叔）第一人称移动/观察/注水/行礼/发言；9 个原生 `.bbmodel` 模型、1 个完整 `.glb`、Blender `.blend` 与 4 张 Cycles 渲染；实时 API 用量与成本账本。
- **不包含**：Unity/Godot 引擎漫游；老莱子/太史儋等异说的独立角色；战国以后文本作为前518年 Agent 台词。

## 方法
1. **史料固化**：`code/fetch_sources.py` 从维基文库抓取 16 篇传世文献（《史记》2 篇、《礼记》2 篇、《孔子家语》《荀子》《庄子》、《论语》8 篇、《道德经（道藏本）》）+ 从 Wikimedia Commons 下载 3 张考古/图像参考，写入 `sources/raw/manifest.json`（19 条来源）。
2. **三态证据数据库**：`code/build_db.py` 构建 `web/ask_rites.db`（sources=19 / passages=28 / elements=21 / element_sources / v_elements_full）。
3. **Skill + 世界引擎**：`skills/confucius/SKILL.md`、`skills/laozi/SKILL.md` 定义人格、目标与前518年认知边界；`code/world.py` 维护空间邻接、局部感知过滤、欹器注水物理、防时代错置拦截与自主沉默权。
4. **真实 API 与成本留痕**：`code/agents.py` 仅调用 DeepSeek Chat Completions API；仅注入局部感知与 SQLite 检索到的时代可感知记忆；每次调用的提示词、输入、输出、tokens、成本与裁决结果逐笔追加到 `artifacts/logs/api_calls.jsonl`。
5. **三维资产管线**：`code/build_blockbench.py` 程序化生成 9 个原生 `.bbmodel` 并直接导出层级化 `luoyi_scene.glb`；`code/blender_scene.py` 导入桌面 Blender 5.4、设置 `Closest` 像素纹理并 Cycles 渲染；`web/index.html` 用 Three.js 驱动动画与证据着色。
6. **验证**：`code/verify_sim.py` + Playwright headless Edge 截图，确认控制台 0 错误与所有规则边界通过。

## 史料来源
见 [参考文献](../references/references.md) 与 [证据矩阵](../notes/evidence_matrix.md)。

## 预期产出
- 可运行 3D 模拟网页（`python -X utf8 code/server.py` → `http://127.0.0.1:8008`）
- 9 个 Blockbench 原生 `.bbmodel` + `luoyi_scene.glb` + Blender `.blend` 与 4 张 Cycles 渲染图
- `web/ask_rites.db` 三态证据数据库与 3 张网页交互截图
- 完整 README、证据矩阵、生成/成本日志、研究日志、参考文献与 `questions.md`

## 工作假设
- 会面年代暂定约公元前 518 年（鲁昭公二十四年，孔子约 34 岁），异说已记入 `questions.md`。
- 将宥坐欹器与金人并置于后稷庙阶前，系据汉《文子》《淮南子》“五帝三王/周室戒器”传述所作的空间整合推论，已在 `object:yiqi_vessel` 标为 `inferred`。
- 5 节点紧凑院落中庭属 `invented` 设计，用以使多 Agent 空间感知与移动边界可计算、可视觉化。

## 风险与未决问题
见 [`questions.md`](../../questions.md)。

## 行动清单
- [x] 抓取并固化原始文献与参考图像
- [x] 建立 21 要素三态证据 SQLite 数据库
- [x] 编写双 Agent Skill 与世界裁判引擎
- [x] 生成 Blockbench `.bbmodel` → GLB → Blender `.blend` 与 4 张 Cycles 渲染
- [x] 构建 Three.js 交互前端 + HTTP 服务 + 感知/成本面板
- [x] 端到端自动验证与文档收尾
- [x] 在 `.env` 填入真实 DeepSeek Key 后完成 7 次真实调用并留痕（`artifacts/logs/api_calls.jsonl`，累计 $0.002734）
- [x] 修复验收反馈的两个 UI/坐标 Bug（孔子名牌遮挡、老聃悬空）并重新生成 3D 资产与截图
- [x] 升级为南宫敬叔第一人称视角（隐藏角色模型）、WASD/鼠标拖动走动、交领右衽深衣与关节化行走动画并重新导出 GLB/Blender 渲染与截图
- [x] 修复行走脚不着地/瞬移（贴地路径点与台阶坡道恒速步行）并新增「自由演算」自动对话与行动模式
- [x] 修复人物交谈面向（`focus` + 同室互面逻辑）并扩充《论语》《道德经》《礼记·礼运》等史料与言行逻辑规则
