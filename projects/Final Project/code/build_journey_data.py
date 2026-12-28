#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge Week 8's 21 elements / 28 passages / 19 sources with Week 9's five-scene plan
(18 ledger evidence entries, 5 new classical texts, 8 new passages) into:

  sources/processed/journey_data.json      (36 passages, 39 elements, acts metadata)
  sources/raw/manifest.json                (25 sources; originals + 6 Week 9 texts)

Run from the project root:

    python -X utf8 code/build_journey_data.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "sources" / "raw" / "manifest.json"
W08_DATA_PATH = ROOT / "sources" / "processed" / "ask_rites_data.json"
W09_DATA_PATH = ROOT / "sources" / "processed" / "five_scenes_data.json"
OUT_DATA_PATH = ROOT / "sources" / "processed" / "journey_data.json"


NEW_SOURCES = [
    {
        "id": "SRC-LY-09",
        "kind": "classical_text",
        "work": "《论语·子罕第九》",
        "author": "孔子弟子及再传弟子（春秋战国）",
        "period_written": "约战国初期",
        "local_path": "sources/raw/texts/lunyu_09_zihan.txt",
        "source_title": "论语·子罕第九",
        "source_url": "https://zh.wikisource.org/wiki/論語/子罕第九",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "9.16 子在川上曰“逝者如斯夫”——后世回响，标 era_accessible_to_agents=0，不入前 518 年角色之口",
    },
    {
        "id": "SRC-LY-17",
        "kind": "classical_text",
        "work": "《论语·阳货第十七》",
        "author": "孔子弟子及再传弟子（春秋战国）",
        "period_written": "约战国初期",
        "local_path": "sources/raw/texts/lunyu_17_yanghuo.txt",
        "source_title": "论语·阳货第十七",
        "source_url": "https://zh.wikisource.org/wiki/論語/陽貨第十七",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "17.22 “不有博弈者乎？为之，犹贤乎已”——第四幕“礼弈”的弈之存在依据",
    },
    {
        "id": "SRC-ZZ-ZHAO",
        "kind": "classical_text",
        "work": "《春秋左氏传·昭公》",
        "author": "左丘明（传）／战国秦汉传抄",
        "period_written": "战国至秦汉传抄",
        "local_path": "sources/raw/texts/zuozhuan_zhao.txt",
        "source_title": "春秋左氏传·昭公",
        "source_url": "https://zh.wikisource.org/wiki/春秋左氏傳/昭公",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "昭公十七年（前525）“天子失官，学在四夷，犹信”——第二幕郑之野乡校见闻的引文依据",
    },
    {
        "id": "SRC-ZZ-XIANG25",
        "kind": "classical_text",
        "work": "《春秋左氏传·襄公二十五年》",
        "author": "左丘明（传）／战国秦汉传抄",
        "period_written": "战国至秦汉传抄",
        "local_path": "sources/raw/texts/zuozhuan_xiang25.txt",
        "source_title": "春秋左氏传·襄公二十五年",
        "source_url": "https://zh.wikisource.org/wiki/春秋左氏傳/襄公/廿五年",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "襄公二十五年（前548）“弈者举棋不定，不胜其耦”——春秋已证“弈”存在",
    },
    {
        "id": "SRC-ZZ-ZHAO-17",
        "kind": "classical_text",
        "work": "《春秋左氏传·昭公十七年》节录",
        "author": "据维基文库《春秋左氏传·昭公》节录",
        "period_written": "战国至秦汉传抄",
        "local_path": "sources/raw/texts/zuozhuan_zhao17_extract.txt",
        "source_title": "春秋左氏传·昭公十七年节录",
        "source_url": "https://zh.wikisource.org/wiki/春秋左氏傳/昭公",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "便于课堂核对“天子失官，学在四夷”原文的节录副本",
    },
    {
        "id": "SRC-HS-030",
        "kind": "classical_text",
        "work": "《汉书·艺文志》",
        "author": "班固（东汉）",
        "period_written": "约公元1世纪（东汉）",
        "local_path": "sources/raw/texts/hanshu_030_yiwenzhi.txt",
        "source_title": "汉书·艺文志",
        "source_url": "https://zh.wikisource.org/wiki/漢書_(維基文庫點校本)/卷030",
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "used_for": "“仲尼有言：礼失而求诸野”为东汉文本；仅作第二幕“后世回响”卡，标 era_accessible_to_agents=0",
    },
]


NEW_PASSAGES = [
    {
        "passage_id": "PAS-29",
        "source_id": "SRC-LY-03",
        "work": "《论语·八佾第三》",
        "topic": "君子无所争与射礼揖让（其争也君子）",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "子曰：「君子無所爭，必也射乎！揖讓而升，下而飲，其爭也君子。」",
        "quote": "子曰：「君子無所爭，必也射乎！揖讓而升，下而飲，其爭也君子。」",
        "keywords": ["君子无所争", "揖让", "射", "争", "君子", "礼"],
    },
    {
        "passage_id": "PAS-30",
        "source_id": "SRC-LY-03",
        "work": "《论语·八佾第三》",
        "topic": "殷礼宋不足征·文献不足故也",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "子曰：「夏禮，吾能言之，杞不足徵也；殷禮，吾能言之，宋不足徵也。文獻不足故也。足，則吾能徵之矣。」",
        "quote": "子曰：「夏禮，吾能言之，杞不足徵也；殷禮，吾能言之，宋不足徵也。文獻不足故也。足，則吾能徵之矣。」",
        "keywords": ["宋不足征", "文献不足", "殷礼", "夏礼", "宋", "杞"],
    },
    {
        "passage_id": "PAS-31",
        "source_id": "SRC-LY-07",
        "work": "《论语·述而第七》",
        "topic": "志于道游于艺·自行束脩以上",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "子曰：「志於道，據於德，依於仁，游於藝。」……子曰：「自行束脩以上，吾未嘗無誨焉。」",
        "quote": "子曰：「志於道，據於德，依於仁，游於藝。」……子曰：「自行束脩以上，吾未嘗無誨焉。」",
        "keywords": ["游于艺", "束脩", "志于道", "据于德", "依于仁", "艺"],
    },
    {
        "passage_id": "PAS-32",
        "source_id": "SRC-LY-17",
        "work": "《论语·阳货第十七》",
        "topic": "不有博弈者乎·为之犹贤乎已",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "子曰：「飽食終日，無所用心，難矣哉！不有博弈者乎？為之，猶賢乎已。」",
        "quote": "子曰：「飽食終日，無所用心，難矣哉！不有博弈者乎？為之，猶賢乎已。」",
        "keywords": ["博弈", "弈", "无所用心", "游于艺", "博"],
    },
    {
        "passage_id": "PAS-33",
        "source_id": "SRC-ZZ-ZHAO",
        "work": "《春秋左氏传·昭公十七年》",
        "topic": "天子失官·学在四夷",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "仲尼聞之，見於郯子而學之。既而告人曰：「吾聞之，天子失官，學在四夷，猶信。」",
        "quote": "秋，郯子來朝……仲尼聞之，見於郯子而學之。既而告人曰：「吾聞之，天子失官，學在四夷，猶信。」",
        "keywords": ["天子失官", "学在四夷", "郯子", "官名", "四夷", "学"],
    },
    {
        "passage_id": "PAS-34",
        "source_id": "SRC-ZZ-XIANG25",
        "work": "《春秋左氏传·襄公二十五年》",
        "topic": "弈者举棋不定·不胜其耦",
        "era_accessible_to_agents": True,
        "agent_memory_summary": "……弈者舉棋不定，不勝其耦。……",
        "quote": "……今寧子視君不如弈棋，弈者舉棋不定，不勝其耦……",
        "keywords": ["弈", "举棋不定", "棋", "不胜其耦"],
    },
    {
        "passage_id": "PAS-35",
        "source_id": "SRC-HS-030",
        "work": "《汉书·艺文志》（东汉·后世回响）",
        "topic": "“礼失而求诸野”为东汉总结，不入前518年角色之口",
        "era_accessible_to_agents": False,
        "agent_memory_summary": "仲尼有言：「禮失而求諸野。」方今去聖久遠，道術缺廢，無所更索，彼九家者，不猶瘉於野乎？",
        "quote": "諸子十家，其可觀者九家而已。……仲尼有言：「禮失而求諸野。」方今去聖久遠，道術缺廢，無所更索，彼九家者，不猶瘉於野乎？",
        "keywords": ["礼失求诸野", "后世回响", "汉书", "艺文志"],
    },
    {
        "passage_id": "PAS-36",
        "source_id": "SRC-LY-09",
        "work": "《论语·子罕第九》（后世回响）",
        "topic": "逝者如斯夫·不舍昼夜（仅作第五幕后世回响，不入场）",
        "era_accessible_to_agents": False,
        "agent_memory_summary": "子在川上，曰：「逝者如斯夫！不舍晝夜。」",
        "quote": "子在川上，曰：「逝者如斯夫！不舍晝夜。」",
        "keywords": ["逝者如斯", "川上", "水", "不舍昼夜", "后世回响"],
    },
]


# element_id -> extra structured metadata + hand-written bilingual description
ELEMENT_META: dict[str, dict] = {
    "gate-carriage": {
        "name": "鲁君赐一乘车、两马、一竖子",
        "english_name": "Duke of Lu's grant: one carriage, two horses, one servant",
        "category": "object",
        "source_ids": ["SRC-SJ-047", "SRC-KZJY-03"],
        "basis_quote": "《史记·孔子世家》：“鲁君与之一乘车，两马，一竖子俱，适周问礼。”",
        "reasoning": "车、马与随行竖子有《史记·孔子世家》明确记载；它们在场景中是可点选、可入账的实物与人物，是“适周问礼”得以成行的物质条件。",
        "scene_node": "obj_lu_carriage",
        "detail": "一乘独辀双轮木车，驾二褐马，御车竖子执辔候于鲁城门外。三件皆为“据”，行囊中缺一不可启程。",
    },
    "gate-place": {
        "name": "鲁城门与驻车场",
        "english_name": "Lu city gate & carriage yard",
        "category": "place",
        "source_ids": ["SRC-SJ-047"],
        "basis_quote": "《史记·孔子世家》：“鲁君与之一乘车，两马，一竖子俱，适周问礼。”",
        "reasoning": "出发地鲁国有据；具体城门、城楼、驻车场与道路的形制属合理推论（inferred），并非考古复原。",
        "scene_node": "place_lucheng_gate",
        "detail": "夯土城墙、门洞、重檐城楼与门南土路。鲁君所赐车马即停驻门南，候孔子与南宫敬叔辞行。",
    },
    "gate-kit": {
        "name": "行囊清单（礼简／束脩／蓑衣）",
        "english_name": "Travel kit checklist (slips / dried meat / straw raincoat)",
        "category": "object",
        "source_ids": ["SRC-LY-07"],
        "basis_quote": "《论语·述而》7.7：“自行束脩以上，吾未尝无诲焉。”（思想底色；是否携带属设计）",
        "reasoning": "带什么上路本身是一次取舍。礼简（路上温习）、束脩（贽礼）、蓑衣（野行备雨）三件皆无“前518年行囊”的直接记载，整体标为 invented，为玩家提供可玩的选择。",
        "scene_node": "obj_pack_slips",
        "detail": "三件可选行装：礼简（推：路上温习）、束脩（设：贽礼，借《论语》7.7 为思想底色）、蓑衣（设：野行备雨，无史料记载）。",
    },
    "wilds-song": {
        "name": "观风·宋之野—社树",
        "english_name": "Song wilds: altar tree",
        "category": "place",
        "source_ids": ["SRC-LY-03"],
        "basis_quote": "《论语·八佾》3.9：“殷礼，吾能言之，宋不足征也；文献不足故也。”",
        "reasoning": "孔子论宋“文献不足”有明确引文；把宋之野的社树设为一处可停靠的观风点则是推论（inferred），社树下的追忆为设计拟构。",
        "scene_node": "place_wilds_song",
        "detail": "殷后裔旧土的大社树与石坛。树下只可“观”与“录”：见闻入账，但不构成“足征”的定论。",
    },
    "wilds-zheng": {
        "name": "观风·郑之野—乡校",
        "english_name": "Zheng wilds: village school",
        "category": "place",
        "source_ids": ["SRC-ZZ-ZHAO"],
        "basis_quote": "《左传·昭公十七年》（前525）：“天子失官，学在四夷，犹信。”",
        "reasoning": "“学在四夷”有据；郑地乡校里还留着旧仪、乡人弦诵的图像为推论（inferred），无直接记载。",
        "scene_node": "place_wilds_zheng",
        "detail": "郑之野的乡校：夯土台基、白墙、红柱、灰瓦小堂，阶前摊着旧简。乡校本身无直接记载，是“学在四夷”的具体化推论。",
    },
    "wilds-ford": {
        "name": "观风·野渡—残简（后世回响）",
        "english_name": "Wild ford: broken slips (later echo)",
        "category": "place",
        "source_ids": ["SRC-HS-030"],
        "basis_quote": "《汉书·艺文志》（东汉）：“仲尼有言：礼失而求诸野。”",
        "reasoning": "“礼失而求诸野”出自东汉《汉书·艺文志》，是后世对“野中有礼”的总结；若写成前518年的现场口号即时代错置。故野渡与残简标为 invented，此语只作“后世回响卡”，不进入角色之口与 Agent 记忆。",
        "scene_node": "place_wilds_ford",
        "detail": "溪畔野渡、木桥与半埋泥中的残简。这里不给“可核实”的答案，只给一张标明年代的“后世回响”卡。",
    },
    "archive-place": {
        "name": "周守藏室之史",
        "english_name": "Zhou royal archive & its historian",
        "category": "place",
        "source_ids": ["SRC-SJ-063", "SRC-SJ-047"],
        "basis_quote": "《史记·老子韩非列传》：“老子者……周守藏室之史也。”",
        "reasoning": "老聃为“周守藏室之史”有明确记载；成周礼院中守藏室的具体位置与建筑形制为教学需要而设。",
        "scene_node": "place_archive_hall",
        "detail": "四阿重屋之下，木格简架层叠，黑漆低案前铺两领蒲席——老聃在案后校理周室礼典。",
    },
    "archive-eclipse": {
        "name": "问礼·助葬遇日食（止柩就道右，止哭听变）",
        "english_name": "Ritual case: funeral & solar eclipse",
        "category": "rule",
        "source_ids": ["SRC-LJ-ZZW"],
        "basis_quote": "《礼记·曾子问》：“昔者吾从老聃助葬于巷党，及堩，日有食之。老聃曰：‘丘！止柩就道右，止哭以听变。’既明反，而后行，曰：‘礼也。’”",
        "reasoning": "《礼记·曾子问》保存孔子四引“吾闻诸老聃”的变礼问答；本则原文直引入账。",
        "scene_node": "obj_slip_eclipse",
        "quote": "昔者吾從老聃助葬於巷黨，及堩，日有食之。老聃曰：「丘！止柩就道右，止哭以聽變。」既明反，而後行，曰：「禮也。」",
        "gloss": "送葬路上遇到日食：老聃让孔子停柩于路右、止哭等天变；天亮了再走，说“这就是礼”。",
        "source_label": "《礼记·曾子问》",
    },
    "archive-masters": {
        "name": "问礼·迁主必跸（群庙之主藏于祖庙）",
        "english_name": "Ritual case: ancestral tablets & cleared road",
        "category": "rule",
        "source_ids": ["SRC-LJ-ZZW"],
        "basis_quote": "《礼记·曾子问》：“祝取群庙之主而藏诸祖庙，礼也。卒哭成事，而后主各反其庙……主出庙、入庙，必跸。”",
        "reasoning": "原文直引入账；问礼的核心是旧典如何用于例外情形。",
        "scene_node": "obj_slip_masters",
        "quote": "吾聞諸老聃曰：「天子崩，國君薨，則祝取羣廟之主而藏諸祖廟，禮也。卒哭成事，而後主各反其廟……主出廟、入廟，必蹕。」",
        "gloss": "天子崩、国君薨时，祝官把群庙神主集中藏到祖庙；卒哭之后各归本庙；神主出入都要清道。",
        "source_label": "《礼记·曾子问》",
    },
    "archive-shiyi": {
        "name": "问礼·史佚下殇用棺（变礼从何时开始）",
        "english_name": "Ritual case: Shi Yi's premature-child burial",
        "category": "rule",
        "source_ids": ["SRC-LJ-ZZW"],
        "basis_quote": "《礼记·曾子问》：“下殇用棺衣棺，自史佚始也。”",
        "reasoning": "原文直引入账；展示礼制在具体个案中如何开出新例。",
        "scene_node": "obj_slip_shiyi",
        "quote": "昔者史佚有子而死，下殤也，墓遠。召公謂之曰：「何以不棺斂於宮中？」……周公曰：「豈不可。」史佚行之。下殤用棺衣棺，自史佚始也。",
        "gloss": "下殇（八至十一岁）本不备棺；史佚之子葬得远，召公、周公认可后，史佚用棺，从此开了先例。",
        "source_label": "《礼记·曾子问》",
    },
    "archive-boqin": {
        "name": "问礼·伯禽金革变礼（三年之丧可否从军）",
        "english_name": "Ritual case: Boqin & military emergency",
        "category": "rule",
        "source_ids": ["SRC-LJ-ZZW"],
        "basis_quote": "《礼记·曾子问》：“昔者鲁公伯禽有为为之也。今以三年之丧，从其利者，吾弗知也。”",
        "reasoning": "原文直引入账；伯禽因特殊缘故变礼，不可被后人借“利”援例。",
        "scene_node": "obj_slip_boqin",
        "quote": "吾聞諸老聃曰：「昔者魯公伯禽有爲爲之也。今以三年之喪，從其利者，吾弗知也。」",
        "gloss": "子夏问居丧遇战事可否不从军；孔子引老聃说：伯禽当年有特殊缘故才那样做；今天为利而借丧从军，我就不知道了。",
        "source_label": "《礼记·曾子问》",
    },
    "archive-shelf": {
        "name": "竹简木架与漆几案",
        "english_name": "Bamboo-slip racks & lacquer desk",
        "category": "object",
        "source_ids": [],
        "basis_quote": "",
        "reasoning": "据先秦韦编竹简档案制度与席地凭几礼俗推论（inferred）；四枚礼案竹简摆在黑漆几案上，是交互设计。",
        "scene_node": "obj_bamboo_slips",
        "detail": "分层木架陈列周室礼典韦编竹简，黑漆低案上铺开散简与削刀。",
    },
    "go-game": {
        "name": "弈之存在（《左传》《论语》）",
        "english_name": "Evidence that yi (board game) existed",
        "category": "rule",
        "source_ids": ["SRC-ZZ-XIANG25", "SRC-LY-17", "SRC-LY-03"],
        "basis_quote": "《左传·襄公二十五年》（前548）：“弈者举棋不定，不胜其耦。”《论语·阳货》17.22：“不有博弈者乎？为之，犹贤乎已。”",
        "reasoning": "春秋已证“弈”存在；这是全幕唯一“据”的层级。",
        "scene_node": "obj_go_board",
        "detail": "春秋只证“弈”存在：前548年《左传》已以“弈者举棋不定”设喻，《论语》17.22 亦言“博弈”。",
    },
    "go-style": {
        "name": "汉魏 17 道与隋唐以后 19 道盘制、材质与棋风",
        "english_name": "17-line (Han–Wei) & 19-line (post-Tang) boards, materials & playing styles",
        "category": "object",
        "source_ids": ["SRC-LY-03", "SRC-DDJ"],
        "basis_quote": "东汉望都一号墓石棋盘 17×17（69 cm 见方）；邯郸淳《艺经》：“纵横十七道，合二百八十九道”。隋唐以后 19 道（361 点）通行。棋风据《论语·八佾》3.7 与《道德经》第8/22/78章推论。",
        "reasoning": "春秋棋盘的盘制与材质无实物可考；汉魏通行 17 道，隋唐以后 19 道通行，均属推论。本幕为呈现老聃与孔丘在庭院对弈而设十九道盘（推），盘制与材质并非考古复原；棋风（孔子揖让而争、老聃贵不争）为思想推论，非史料。",
        "scene_node": "obj_go_board",
        "detail": "3D 场景中的 19×19 木枰为对弈而设：盘制与材质属推（春秋无实物可考），棋风属思想推论。",
    },
    "go-board": {
        "name": "老聃孔丘对弈一局与落子交互（19 路 · 43 手）",
        "english_name": "Laozi–Confucius game (19×19, 43 moves) & stone-placement interface",
        "category": "rule",
        "source_ids": [],
        "basis_quote": "",
        "reasoning": "设计层：设老聃（白）与孔丘（黑）在庭院对弈一局十九道——四枚座子、白先、43 手，终局黑 23 子、白 23 子，共 46 子，黑提白 1（第 36 手）、白提黑 0。逐手「下一手」、回退「上一手」、自动落子、从头重来，以及按棋理（气、提子、禁自杀、简单劫）校验每一手合法性，均属设计（invented），不是史料所载的真实棋局；43 手着法在模拟中作为二人的对局进程给定。",
        "scene_node": "obj_go_board",
        "detail": "十九道棋枰（361 点），开局四枚座子（黑白各二，对角星位），白先，共 43 手。可用「下一手 / 上一手 / 自动落子 / 从头重来」逐手推进；每一手按棋理校验合法性并计子；白子由老聃、黑子由孔丘亲手落到盘上，提子亦由落子者亲手拿起。",
    },
    "river-words": {
        "name": "临别赠言",
        "english_name": "Farewell words at the river",
        "category": "rule",
        "source_ids": ["SRC-SJ-063", "SRC-SJ-047"],
        "basis_quote": "《史记·老子韩非列传》：“去子之骄气与多欲，态色与淫志……”“良贾深藏若虚，君子盛德容貌若愚。”；“孔子去，谓弟子曰：……吾今日见老子，其犹龙邪！”《史记·孔子世家》：“富贵者送人以财，仁人者送人以言。”",
        "reasoning": "三句赠言与“犹龙”之叹皆有《史记》原文出处；玩家只选一句带走，是解释性取舍而非史料。",
        "scene_node": "obj_river_sayings",
        "sayings": [
            {
                "key": "pride",
                "q": "去子之驕氣與多欲，態色與淫志，是皆無益於子之身。",
                "g": "去掉你的骄气与贪欲、神气与过高的志向——这些都对你自己没有好处。",
                "short": "去骄气，少多欲",
                "src": "《史记·老子韩非列传》",
            },
            {
                "key": "hidden",
                "q": "良賈深藏若虛，君子盛德容貌若愚。",
                "g": "好商人把货深藏，好像空无所有；君子有盛德，容貌却像愚钝之人。",
                "short": "深藏若虚",
                "src": "《史记·老子韩非列传》",
            },
            {
                "key": "words",
                "q": "富貴者送人以財，仁人者送人以言。",
                "g": "富贵的人送人财物，仁人送人言语——我不能富贵，就借“仁人”之名送你几句话。",
                "short": "送人以言",
                "src": "《史记·孔子世家》",
            },
        ],
        "you_long_quote": "鳥，吾知其能飛；魚，吾知其能游；獸，吾知其能走。……至於龍，吾不能知，其乘風雲而上天。吾今日見老子，其猶龍邪！",
        "you_long_source": "《史记·老子韩非列传》",
    },
    "river-bank": {
        "name": "洛邑河边送别场景",
        "english_name": "Luoyi riverside farewell",
        "category": "place",
        "source_ids": ["SRC-SJ-063", "SRC-SJ-047"],
        "basis_quote": "《史记·老子韩非列传》：“孔子去，谓弟子曰……其犹龙邪！”；《史记·孔子世家》：“辞去，而老子送之曰……”",
        "reasoning": "洛邑、送别与赠言有据；具体在洛水边送别、河岸、渡船、芦苇与远处城郭为推论（inferred）。",
        "scene_node": "place_river_bank",
        "detail": "洛水之滨、芦苇、垂柳、渡船与对岸洛邑城墙剪影。赠言有据，河边实景为推论。",
    },
    "river-rite": {
        "name": "三选一与涟漪",
        "english_name": "Choose one of three & ripple (interaction design)",
        "category": "rule",
        "source_ids": [],
        "basis_quote": "",
        "reasoning": "为让玩家作出取舍而设计的交互（invented）：三句赠言只能带走一句；选择后水面起涟漪，并展开五幕行旅账本，以“不带定论”收束。",
        "scene_node": "obj_river_sayings",
        "detail": "三句赠言只能选一句带走；选择后水面泛起涟漪、孔子叹“其犹龙邪”，随后揭晓全旅程账本。",
    },
}


# Act 4 presents Laozi (white) and Confucius (black) playing their own 19-line game;
# the ledger labels and source notes for the board / game are authored accordingly.
LEDGER_LABEL_OVERRIDES = {
    "go-style": "汉魏 17 道与隋唐以后 19 道盘制、材质与棋风",
    "go-board": "老聃孔丘对弈一局（19 路 · 43 手）与落子交互",
}
LEDGER_SOURCE_OVERRIDES = {
    "go-style": "东汉望都石盘 17×17、邯郸淳《艺经》“纵横十七道”；隋唐以后 19 道通行。本幕为孔老对弈设十九道盘（推）；材质与棋风为推。",
    "go-board": "设老聃（白）与孔丘（黑）对弈一局十九道：四枚座子、白先、43 手，终局黑 23、白 23（共 46 子），黑提白 1、白提黑 0；逐手、自动、回退、重来与按棋理校验均为设。",
}


def main() -> int:
    w08 = json.loads(W08_DATA_PATH.read_text(encoding="utf-8"))
    w09 = json.loads(W09_DATA_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # ---- 1. manifest: merge new sources (idempotent) ------------------------
    existing_ids = {s["id"] for s in manifest["sources"]}
    for s in NEW_SOURCES:
        if s["id"] in existing_ids:
            continue
        path = ROOT / s["local_path"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing new source text: {s['local_path']}")
        raw = path.read_bytes()
        entry = dict(s)
        entry["bytes"] = len(raw)
        entry["sha256"] = hashlib.sha256(raw).hexdigest()
        manifest["sources"].append(entry)
    manifest["source_count"] = len(manifest["sources"])
    manifest["note"] = (
        "Week 8 的 19 条来源 + Week 9 新增 6 条原始文本（《论语·子罕》《论语·阳货》《左传·昭公》《左传·襄公二十五年》"
        "及节录、《汉书·艺文志》）共同组成五幕行旅证据库。"
    )
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    source_ids = {s["id"] for s in manifest["sources"]}

    # ---- 2. passages ---------------------------------------------------------
    passages = list(w08["historical_passages"])
    have_pids = {p["passage_id"] for p in passages}
    for p in NEW_PASSAGES:
        if p["passage_id"] not in have_pids:
            if p["source_id"] not in source_ids:
                raise ValueError(f"Unknown source {p['source_id']} for {p['passage_id']}")
            passages.append(p)

    # ---- 3. elements ---------------------------------------------------------
    elements = list(w08["elements"])
    have_eids = {e["element_id"] for e in elements}
    route_by_id = {r["id"]: r for r in w09["route"]}
    added = 0
    for r in w09["route"]:
        for ev in r["evidence"]:
            eid = ev["id"]
            meta = ELEMENT_META[eid]
            if eid in have_eids:
                continue
            for sid in meta.get("source_ids", []):
                if sid not in source_ids:
                    raise ValueError(f"Element {eid} references unknown source {sid}")
            el = {
                "element_id": eid,
                "category": meta["category"],
                "name": meta["name"],
                "english_name": meta["english_name"],
                "status": ev["tier"],
                "source_ids": meta.get("source_ids", []),
                "basis_quote": meta.get("basis_quote", ""),
                "reasoning": meta["reasoning"],
                "detail": meta.get("detail", ""),
                "act": r["id"],
                "act_n": r["n"],
                "act_name": r["name"],
                "tier_zh": {"evidenced": "据", "inferred": "推", "invented": "设"}[ev["tier"]],
                "ledger_label": LEDGER_LABEL_OVERRIDES.get(eid, ev["label"]),
                "week09_source_note": LEDGER_SOURCE_OVERRIDES.get(eid, ev["source"]),
                "scene_node": meta.get("scene_node", ""),
                "is_ledger": True,
            }
            for k in ("quote", "gloss", "source_label", "sayings", "you_long_quote", "you_long_source"):
                if k in meta:
                    el[k] = meta[k]
            elements.append(el)
            have_eids.add(eid)
            added += 1

    expected_ids = {ev["id"] for r in w09["route"] for ev in r["evidence"]}
    missing = expected_ids - have_eids
    if missing:
        raise ValueError(f"Missing Week 9 evidence elements: {sorted(missing)}")

    # ---- 4. assemble journey_data.json --------------------------------------
    # Act 4 is Laozi and Confucius's own game on the courtyard board: 4 setup stones, white first, 43 moves.
    ACT_META_OVERRIDES = {
        "go": {
            "subtitle": "对弈",
            "claim": "",
            "design": (
                "老聃与孔丘在庭院棋枰北/南席跽坐、隔枰面对面；老聃执白、孔丘执黑，对弈一局十九道"
                "（四枚座子、白先、共 43 手着法）。南宫敬叔在东席观弈，用「上一手 / 下一手 / 自动落子 / 从头重来」逐手推进；"
                "白子由老聃、黑子由孔丘亲手落到盘上，提子时由落子者亲手提起；可随时与二老谈“弈之道”。"
            ),
            "history": (
                "弈之存在有据（《左传》襄25 前548；《论语》17.22）；汉魏通行 17 道（望都石盘、《艺经》），隋唐以后 19 道通行。"
                "本幕以十九道棋枰呈现孔老对弈：盘制、材质与棋风属推；对弈与落子交互为设。"
            ),
        }
    }
    acts = []
    for r in w09["route"]:
        rec = {
            "id": r["id"],
            "n": r["n"],
            "name": r["name"],
            "subtitle": r["subtitle"],
            "claim": r["claim"],
            "design": r["design"],
            "history": r["history"],
            "scholar": r["scholar"],
            "contribution": r["contribution"],
            "evidence_ids": [ev["id"] for ev in r["evidence"]],
        }
        if r["id"] in ACT_META_OVERRIDES:
            rec.update(ACT_META_OVERRIDES[r["id"]])
        acts.append(rec)

    out = {
        "project": "DHG508 · 孔子适周问礼 · 五幕行旅 3D 历史模拟（Week 8 × Week 9 扩展）",
        "simulated_year_note": w08["simulated_year_note"],
        "core_statement": w08["core_statement"],
        "player_role": w09.get("player_role"),
        "based_on": w09.get("based_on"),
        "prototype_ledger_note": w09.get("prototype_ledger_note"),
        "acts": acts,
        "scholarly_works": w09.get("scholarly_works", []),
        "historical_passages": passages,
        "elements": elements,
    }
    OUT_DATA_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    by_status = {"evidenced": 0, "inferred": 0, "invented": 0}
    for e in elements:
        by_status[e["status"]] += 1
    accessible = sum(1 for p in passages if p["era_accessible_to_agents"])
    print(
        f"Wrote {OUT_DATA_PATH.relative_to(ROOT)}: {len(manifest['sources'])} sources, "
        f"{len(passages)} passages ({accessible} era-accessible), {len(elements)} elements "
        f"({by_status['evidenced']}/{by_status['inferred']}/{by_status['invented']}), +{added} ledger elements."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
