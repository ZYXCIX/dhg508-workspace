# 五幕行旅 · 证据矩阵（18 条账本要素 + 全库总表）

> 日期：2026-12-27　依据：`sources/processed/journey_data.json` 与 `web/five_scenes.db`
> 说明：`据 evidenced` 只表示有传世文本出处，不等于同时代实录或考古实证；`推 inferred` 为合理推论；`设 invented` 为可玩性设计。
> Week 8 原 21 项要素矩阵见同目录 `evidence_matrix.md`（完整继承，未改动）。

## 1. 五幕账本要素（18 条：据 8 · 推 6 · 设 4）

| # | element_id | 幕 | 账本标签 | 等级 | 类别 | 出处 / 推论或设计理由 | 3D 节点 | 入账时机 |
|---|---|---|---|---|---|---|---|---|
| 1 | `gate-carriage` | 01 鲁城门 | 鲁君赐一乘车、两马、一竖子 | **据** evidenced | object | 《史记·孔子世家》：“鲁君与之一乘车，两马，一竖子俱，适周问礼。”《孔子家语·观周》 | `obj_lu_carriage` 等 | 三件必选收入行囊时 |
| 2 | `gate-place` | 01 鲁城门 | 鲁城门与驻车场 | **推** inferred | place | 出发地鲁国有据；城门、城楼、驻车场与道路形制为推论 | `place_lucheng_gate` | 启程时（点击城门卡也可先看） |
| 3 | `gate-kit` | 01 鲁城门 | 行囊清单（礼简／束脩／蓑衣） | **设** invented | object | 为可玩性设计；束脩借《论语·述而》7.7“自行束脩以上”为思想底色，但前 518 年是否携带属设；蓑衣无史料 | `obj_pack_slips/xiu/rain` | 首次装车（体验清单）时；点击任一可选行装也会先看到卡 |
| 4 | `wilds-song` | 02 宋郑之野 | 观风·宋之野—社树 | **推** inferred | place | 引文据《论语·八佾》3.9“宋不足征也，文献不足故也”；社树下的追忆为推论 | `place_wilds_song` | 停靠社树记下见闻 |
| 5 | `wilds-zheng` | 02 宋郑之野 | 观风·郑之野—乡校 | **推** inferred | place | 引文据《左传·昭公十七年》（前525）“天子失官，学在四夷”；郑地乡校旧仪为推论 | `place_wilds_zheng` | 停靠乡校记下见闻 |
| 6 | `wilds-ford` | 02 宋郑之野 | 观风·野渡—残简（后世回响） | **设** invented | place | “礼失而求诸野”出东汉《汉书·艺文志》，标 `era_accessible_to_agents=0`；野渡与残简为设计，只作后世回响卡 | `place_wilds_ford`、`obj_wilds_ford_slips` | 停靠野渡（弹出后世回响卡） |
| 7 | `archive-place` | 03 周守藏室 | 周守藏室之史 | **据** evidenced | place | 《史记·老子韩非列传》：“老子者……周守藏室之史也。”建筑形制为教学布景 | `place_archive_hall` | 进入守藏室场景即入账 |
| 8 | `archive-eclipse` | 03 周守藏室 | 问礼·助葬遇日食 | **据** evidenced | rule | 《礼记·曾子问》：“昔者吾从老聃助葬于巷党，及堩，日有食之……”（原文直引） | `obj_slip_eclipse` | 取此简请问老聃 |
| 9 | `archive-masters` | 03 周守藏室 | 问礼·迁主必跸 | **据** evidenced | rule | 《礼记·曾子问》：“祝取群庙之主而藏诸祖庙，礼也……主出庙、入庙，必跸。”（原文直引） | `obj_slip_masters` | 取此简请问老聃 |
| 10 | `archive-shiyi` | 03 周守藏室 | 问礼·史佚下殇用棺 | **据** evidenced | rule | 《礼记·曾子问》：“下殇用棺衣棺，自史佚始也。”（原文直引） | `obj_slip_shiyi` | 取此简请问老聃 |
| 11 | `archive-boqin` | 03 周守藏室 | 问礼·伯禽金革变礼 | **据** evidenced | rule | 《礼记·曾子问》：“昔者鲁公伯禽有为为之也。今以三年之丧，从其利者，吾弗知也。”（原文直引） | `obj_slip_boqin` | 取此简请问老聃 |
| 12 | `archive-shelf` | 03 周守藏室 | 竹简木架与漆几案 | **推** inferred | object | 据先秦韦编竹简档案制度与席地凭几礼俗推论 | `obj_bamboo_slips`、`obj_writing_desk` | 首次取简请问时（点击简架/漆案也会入账） |
| 13 | `go-game` | 04 庭院弈棋 | 弈之存在（《左传》《论语》） | **据** evidenced | rule | 《左传·襄公二十五年》（前548）“弈者举棋不定，不胜其耦”；《论语·阳货》17.22“不有博弈者乎”；《论语·八佾》3.7“其争也君子” | `obj_go_board` | 进入庭院一幕即入账 |
| 14 | `go-style` | 04 庭院弈棋 | 汉魏 17 道与隋唐以后 19 道盘制、材质与棋风 | **推** inferred | object | 东汉望都石盘 17×17（69 cm 见方）、邯郸淳《艺经》“纵横十七道”；隋唐以后 19 道通行，本幕为孔老对弈设十九道盘（推）；春秋棋枰道数/材质无实物可考；材质与棋风据《论语》3.7 与《道德经》8/22/78 章推论 | `obj_go_board` | 进入庭院一幕即入账；点击棋枰看卡 |
| 15 | `go-board` | 04 庭院弈棋 | 老聃孔丘对弈一局（19 路 · 43 手）与落子交互 | **设** invented | rule | 设老聃（白）与孔丘（黑）在庭院对弈一局十九道（四枚座子、白先、43 手；`sources/processed/imported_game.json` 仅含盘大小/先手/座子/着法字段，不含对局者/年代/书名/评注/胜负）；逐手、自动落子、回上一手、重来与按棋理校验均为设计；原“不争”评分与自由选点已不接入第四幕（仅作离线引擎留档） | `obj_go_board` | 进入庭院一幕即入账；点击棋枰看卡 |
| 16 | `river-words` | 05 洛邑河边 | 临别赠言 | **据** evidenced | rule | 《史记·老子韩非列传》：“去子之骄气与多欲……”“良贾深藏若虚……”；“犹龙”同篇；《史记·孔子世家》：“富贵者送人以财，仁人者送人以言。” | `obj_river_sayings` | 选定一句赠言时 |
| 17 | `river-bank` | 05 洛邑河边 | 洛邑河边送别场景 | **推** inferred | place | 洛邑、送别与赠言有据；具体在洛水边、河岸、渡船、芦苇与对岸城郭为推论 | `place_river_bank` | 进入河边一幕即入账；点击河岸看卡 |
| 18 | `river-rite` | 05 洛邑河边 | 三选一与涟漪 | **设** invented | rule | 三句赠言只能带走一句、3D 涟漪、账本收束为设计 | `obj_river_sayings` | 选定一句赠言时 |

> **对局着法数据**（`sources/processed/imported_game.json`）：`record_id: "imported-classical-record-43"`、`board_size: 19`、`first_color: "white"`、`setup` 4 枚座子（黑 (15,3)/(3,15)、白 (3,3)/(15,15)，零基 x 列 y 行）、`moves` 43 手（奇白偶黑）。文件内只有对局所需的盘大小、先手、座子与着法字段；不含对局者、年代、书名、评注、胜负等信息，程序、界面与对话提示词均不读取这些内容。第四幕在模拟中把这一局作为老聃与孔丘的对弈呈现（设计层，不声称史料记载），也不新增账本条目（账本仍 18 条）。43 手经 `go_engine.try_move(..., n=19)` 逐手校验：全部合法；修正 19 路气/提子后，第 36 手黑 (3,4) 提第 7 手白 (2,4) 一子，终局黑 23 子、白 23 子（含座子），共 46 子（黑提白 1、白提黑 0）。

**完成度口径**

- 最少完成度 **15 条**（每幕走完、问礼只问一则）：据 5（gate-carriage、archive-place、任一则 archive-*、go-game、river-words）· 推 6（gate-place、wilds-song、wilds-zheng、archive-shelf、go-style、river-bank）· 设 4（gate-kit、wilds-ford、go-board、river-rite）。
- 四则礼案全问：据 +3（另三则 archive-*），合计 **18 条**（据 8 · 推 6 · 设 4）。
- 自动走查 `node code/capture_journey.mjs` 实测：`FINAL TALLY {"evidenced":8,"inferred":6,"invented":4,"total":18}`；离线校验 `verify_sim.py` 同时验证 15 与 18 两条路径。

## 2. 全库总表

| 层 | 来源 | 史料 | 其中可检索 / 屏蔽 | 要素 | 据 / 推 / 设 |
|---|---|---|---|---|---|
| Week 8 继承 | 19（16 篇传世原文 + 3 张参考图） | 28（PAS-01…28） | 27 / 1（PAS-11《庄子·天运》） | 21 | 11 / 6 / 4 |
| 本次新增 | +6（《论语·子罕》《论语·阳货》《左传·昭公》《左传·襄公二十五年》及节录、《汉书·艺文志》） | +8（PAS-29…36） | +6 / +2（PAS-35《汉书·艺文志》、PAS-36《论语·子罕》川上章） | +18 | 8 / 6 / 4 |
| **合计** | **25** | **36** | **33 / 3** | **39** | **19 / 12 / 8** |

**绝不被 Agent / 角色记忆检索的 3 段后世文本**

- PAS-11《庄子·天运》“孔子行年五十有一，而不闻道，乃南之沛，见老聃……”（战国道家异说）
- PAS-35《汉书·艺文志》“仲尼有言：礼失而求诸野”（东汉；仅第二幕“后世回响卡”）
- PAS-36《论语·子罕》“子在川上曰：逝者如斯夫！不舍昼夜”（后世回响，本项目不入任何台词）

`agents.retrieve_relevant_memories` 的 SQL 固定 `WHERE era_accessible_to_agents = 1`；`verify_sim.py` 用塞满这些屏蔽词（如“逝者如斯”“礼失而求诸野”“庄子 天运”）的假感知对抗测试，仍取不到这三段。

## 3. Week 8 原 21 项（继承）在五幕中的位置

- 第 3/4 幕使用扩展版 `luoyi_five_scenes.glb`，包含 Week 8 全部 16 个交互节点（`place_courtyard / obj_courtyard_pine / place_gate_carriage / obj_lu_carriage / place_archive_hall(映射到 archive-place) / obj_bamboo_slips / obj_writing_desk(映射到 archive-shelf) / place_ancestral_yard / obj_golden_man / obj_yiqi_vessel / place_mingtang_wall / obj_mingtang_murals / char_confucius / char_laozi / char_nangong(隐藏) / char_servant`）。
- 点击金人、欹器、明堂墉画、后稷庙阶、中庭古柏等，会打开其 Week 8 证据卡（`status` 与 `reasoning` 来自原 21 项要素），但不计入五幕账本；`is_ledger=false` 让两套证据体系并置而不混算。

## 4. 文献依据

见 `research/references/references.md`（Week 8）与 `../week-09/research/references/references.md`（相对本项目根目录；Week 9 三项核心学术文献与检索记录，保留在 week-09 原目录）。
