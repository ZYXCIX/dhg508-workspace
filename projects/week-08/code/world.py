#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""World simulation engine for '孔子适周问礼' (Confucius Visits Zhou to Ask About Rites).

Core principle (from 要求.txt):
  "The world, not the language model, decides what actually happens.
   The character proposes 'walk to the door' or 'say X'; your page or game
   checks whether that is possible and reports the result back, so the model
   cannot simply claim it did something."
"""

from __future__ import annotations

import copy
import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any


PLACES: dict[str, dict[str, Any]] = {
    "gate_carriage": {
        "id": "gate_carriage",
        "name": "洛邑院门车马处",
        "element_id": "place:gate_carriage",
        "status": "inferred",
        "coords": [0.0, 0.0, 10.5],
        "connections": ["courtyard"],
        "ambient": "夯土院门外停着鲁君所赐一乘漆木车与两匹褐马，竖子执辔看守，北望可见成周礼院中庭。",
    },
    "courtyard": {
        "id": "courtyard",
        "name": "成周礼院中庭",
        "element_id": "place:courtyard",
        "status": "invented",
        "coords": [0.0, 0.0, 1.5],
        "connections": ["gate_carriage", "archive_hall", "ancestral_yard", "mingtang_wall"],
        "ambient": "十字石径交会于中庭古柏之下：正北夯土高台为周守藏室，东登太祖后稷庙右阶，西接明堂四门墉画廊，南出院门。",
    },
    "archive_hall": {
        "id": "archive_hall",
        "name": "周守藏室（藏书堂）",
        "element_id": "place:archive_hall",
        "status": "evidenced",
        "coords": [0.0, 0.6, -7.5],
        "connections": ["courtyard"],
        "ambient": "四阿重屋之下幽静微暗，木格简架层叠陈列周室礼典韦编竹简，黑漆低案前铺有两领蒲席。",
    },
    "ancestral_yard": {
        "id": "ancestral_yard",
        "name": "太祖后稷庙右阶前",
        "element_id": "place:ancestral_yard",
        "status": "evidenced",
        "coords": [8.5, 0.4, 0.5],
        "connections": ["courtyard"],
        "ambient": "宗庙崇阶肃穆，右阶前立着一尊三缄其口的青铜金人，旁设双柱悬吊的宥坐欹器与盛水铜鉴。",
    },
    "mingtang_wall": {
        "id": "mingtang_wall",
        "name": "明堂四门墉画廊",
        "element_id": "place:mingtang_wall",
        "status": "evidenced",
        "coords": [-8.5, 0.3, 0.5],
        "connections": ["courtyard"],
        "ambient": "长廊白灰墉壁上以朱墨绘有尧舜垂拱之容、桀纣倾覆之象，正中为周公抱幼主成王负斧扆南面朝诸侯之图。",
    },
}

OBJECTS: dict[str, dict[str, Any]] = {
    "lu_carriage": {
        "id": "lu_carriage",
        "name": "鲁君所赐一乘车两马",
        "element_id": "object:lu_carriage",
        "status": "evidenced",
        "place_id": "gate_carriage",
        "summary": "独辀双轮木车，驾二褐马，载自鲁适周之通关符节与束脩贽礼。",
        "detail": "据《史记·孔子世家》，南宫敬叔言于鲁昭公，鲁君赐一乘车、两马、一竖子俱适周问礼。马匹方歇息龁草。",
    },
    "courtyard_pine": {
        "id": "courtyard_pine",
        "name": "中庭古柏与指路石础",
        "element_id": "object:courtyard_pine",
        "status": "invented",
        "place_id": "courtyard",
        "summary": "庭中苍柏与方位石础，标示北守藏室、东后稷庙阶、西明堂廊、南院门。",
        "detail": "石础刻方位：北入守藏室，东诣后稷庙阶，西观明堂墉画，南返车马院门。",
    },
    "bamboo_slips": {
        "id": "bamboo_slips",
        "name": "守藏室周礼竹简与木架",
        "element_id": "object:bamboo_slips",
        "status": "inferred",
        "place_id": "archive_hall",
        "summary": "分层木架陈列韦编竹简，签牌题有宗庙迁主、丧葬日食变礼与史佚旧章。",
        "detail": "简册墨迹古朴，其中数卷载：『天子崩、国君薨，祝取群庙之主藏诸祖庙，主出庙入庙必跸』『助葬及堩遇日食，止柩就道右，止哭以听变』『下殇用棺衣棺，自史佚始』。",
    },
    "writing_desk": {
        "id": "writing_desk",
        "name": "守藏史漆几案与坐席",
        "element_id": "object:writing_desk",
        "status": "inferred",
        "place_id": "archive_hall",
        "summary": "黑漆朱纹低案，置削刀与散简，案前对铺两领蒲席。",
        "detail": "案上一枚竹简墨迹未干，似为守藏史日常校理旧典所用；主宾两席相距数尺，合于先秦跽坐请益之度。",
    },
    "golden_man": {
        "id": "golden_man",
        "name": "三缄其口金人",
        "element_id": "object:golden_man",
        "status": "evidenced",
        "place_id": "ancestral_yard",
        "summary": "庙堂右阶前的青铜立人，唇口封以三道横缄，背部刻满铭文。",
        "detail": "金人背铭曰：『古之慎言人也，戒之哉！无多言，多言多败；无多事，多事多患。安乐必戒，无所行悔……诚能慎之，福之根也；口是何伤，祸之门也。强梁者不得其死，好胜者必遇其敌……执雌持下，人莫逾之；江海虽左，长于百川，以其卑也。天道无亲，而能下人。戒之哉！』",
    },
    "yiqi_vessel": {
        "id": "yiqi_vessel",
        "name": "宥坐欹器",
        "element_id": "object:yiqi_vessel",
        "status": "inferred",
        "place_id": "ancestral_yard",
        "summary": "双柱横枢悬吊的青铜尖底戒器，旁有铜鉴与水勺，可挹水注之。",
        "detail": "此即先王宥坐之器：虚则欹（空器斜倾），中则正（注水适中则端平），满则覆（注水盈满则翻转倾泻复归虚欹）。",
    },
    "mingtang_murals": {
        "id": "mingtang_murals",
        "name": "明堂四门墉画",
        "element_id": "object:mingtang_murals",
        "status": "evidenced",
        "place_id": "mingtang_wall",
        "summary": "白灰壁面绘尧舜之容、桀纣之象，以及周公相成王抱之负斧扆朝诸侯之图。",
        "detail": "墉壁左绘尧舜端拱安民之容，右绘桀纣骄纵危亡之象，各有善恶兴废之诫；正中绘周公辅佐幼主成王，背负斧纹屏风（斧扆）南面以朝诸侯，尽显周初制礼作乐之盛。",
    },
}

CHARACTERS_INIT: dict[str, dict[str, Any]] = {
    "confucius": {
        "id": "confucius",
        "name": "孔丘（仲尼）",
        "short_name": "孔子",
        "role": "agent",
        "element_id": "person:confucius",
        "status": "evidenced",
        "place_id": "gate_carriage",
        "pose": "idle",
        "last_utterance": "",
        "focus": None,
        "bowed_to_laozi": False,
        "inspected": [],
    },
    "laozi": {
        "id": "laozi",
        "name": "老聃（守藏室之史）",
        "short_name": "老聃",
        "role": "agent",
        "element_id": "person:laozi",
        "status": "evidenced",
        "place_id": "archive_hall",
        "pose": "seated",
        "last_utterance": "",
        "focus": None,
        "bowed_to_confucius": False,
        "inspected": ["bamboo_slips"],
    },
    "nangong": {
        "id": "nangong",
        "name": "南宫敬叔（你 / 随行弟子）",
        "short_name": "南宫敬叔",
        "role": "player",
        "element_id": "person:nangong",
        "status": "evidenced",
        "place_id": "gate_carriage",
        "pose": "idle",
        "last_utterance": "",
        "focus": None,
        "inspected": [],
    },
    "servant": {
        "id": "servant",
        "name": "御车竖子",
        "short_name": "竖子",
        "role": "scripted",
        "element_id": "person:servant",
        "status": "evidenced",
        "place_id": "gate_carriage",
        "pose": "guarding",
        "last_utterance": "夫子与孟氏大夫放心入内考礼，小人在此看守鲁君所赐车马。",
        "focus": None,
        "inspected": ["lu_carriage"],
    },
}

# Anachronism terms forbidden in 518 BCE dialogue
ANACHRONISM_TERMS = [
    "道德经",
    "论语",
    "史记",
    "礼记",
    "孔子家语",
    "庄子",
    "荀子",
    "秦始皇",
    "汉朝",
    "大汉",
    "佛教",
    "道教",
    "儒家学派",
    "道家学派",
    "函谷关著书",
    "五千言已成",
    "曾子问",
]


@dataclass
class WorldSim:
    turn: int = 0
    yiqi_state: str = "empty"  # empty (虚而欹) | half (中而正) | overturned (满而覆->复虚)
    yiqi_angle_deg: float = 26.0
    characters: dict[str, dict[str, Any]] = field(default_factory=lambda: copy.deepcopy(CHARACTERS_INIT))
    events: list[dict[str, Any]] = field(default_factory=list)
    agent_memories: dict[str, list[str]] = field(
        default_factory=lambda: {"confucius": [], "laozi": []}
    )

    def __post_init__(self) -> None:
        if not self.events:
            self._record_event(
                actor_id="world",
                place_id="gate_carriage",
                action="init",
                accepted=True,
                narrative=(
                    "【序幕 · 鲁昭公二十四年（约前518年）秋 · 东周洛邑】"
                    "南宫敬叔奉孟僖子遗命师事孔丘，请于鲁君，获赐一乘车、两马、一竖子，同抵周王城。"
                    "此刻车马初停院门外，周守藏室之史老聃正在北堂守藏室校理典籍简策。"
                ),
                detail={"yiqi_state": self.yiqi_state},
            )

    def reset(self) -> dict[str, Any]:
        self.turn = 0
        self.yiqi_state = "empty"
        self.yiqi_angle_deg = 26.0
        self.characters = copy.deepcopy(CHARACTERS_INIT)
        self.events = []
        self.agent_memories = {"confucius": [], "laozi": []}
        self.__post_init__()
        return self.snapshot()

    def _record_event(
        self,
        actor_id: str,
        place_id: str,
        action: str,
        accepted: bool,
        narrative: str,
        detail: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ev = {
            "event_id": len(self.events) + 1,
            "turn": self.turn,
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S"),
            "actor_id": actor_id,
            "actor_name": self.characters[actor_id]["short_name"] if actor_id in self.characters else "世界裁判",
            "place_id": place_id,
            "place_name": PLACES[place_id]["name"] if place_id in PLACES else place_id,
            "action": action,
            "accepted": accepted,
            "narrative": narrative,
            "detail": detail or {},
        }
        self.events.append(ev)
        return ev

    def _remember(self, agent_id: str, note: str) -> None:
        mem = self.agent_memories.setdefault(agent_id, [])
        mem.append(f"[第{self.turn}步] {note}")
        if len(mem) > 10:
            del mem[:-10]

    def yiqi_label(self) -> str:
        if self.yiqi_state == "half":
            return "中而正（水量适中，器身端平，倾角 0°）"
        if self.yiqi_state == "overturned":
            return "满而覆（方才盈满倾覆泻空，今复斜欹，倾角 +26°）"
        return "虚而欹（腹中空虚，器身斜倾，倾角 +26°）"

    def available_actions_for(self, actor_id: str) -> dict[str, Any]:
        ch = self.characters[actor_id]
        pid = ch["place_id"]
        place = PLACES[pid]
        co_present = [
            {"id": cid, "name": c["name"]}
            for cid, c in self.characters.items()
            if c["place_id"] == pid and cid != actor_id
        ]
        here_objects = [
            {"id": oid, "name": o["name"]}
            for oid, o in OBJECTS.items()
            if o["place_id"] == pid
        ]
        neighbors = [
            {"id": nid, "name": PLACES[nid]["name"]}
            for nid in place["connections"]
        ]
        can_pour = any(o["id"] == "yiqi_vessel" for o in here_objects)
        return {
            "move_to_targets": neighbors,
            "inspect_targets": here_objects,
            "co_present_people": co_present,
            "can_pour_yiqi": can_pour,
            "can_remain_silent": True,
        }

    def perceive(self, agent_id: str) -> dict[str, Any]:
        """Return ONLY what `agent_id` can perceive right now at their location."""
        ch = self.characters[agent_id]
        pid = ch["place_id"]
        place = PLACES[pid]

        visible_people = []
        for cid, other in self.characters.items():
            if cid == agent_id:
                continue
            if other["place_id"] == pid:
                visible_people.append(
                    {
                        "id": cid,
                        "name": other["name"],
                        "pose": other["pose"],
                        "recent_utterance": other["last_utterance"],
                    }
                )

        visible_objects = []
        for oid, obj in OBJECTS.items():
            if obj["place_id"] != pid:
                continue
            entry = {
                "id": oid,
                "name": obj["name"],
                "summary": obj["summary"],
                "already_inspected_by_you": oid in ch["inspected"],
            }
            if oid == "yiqi_vessel":
                entry["current_physical_state"] = self.yiqi_label()
            if oid in ch["inspected"]:
                entry["inspected_detail"] = obj["detail"]
            visible_objects.append(entry)

        # Hearing filter: agent only perceives events that occurred in their current place
        # (plus movement arrivals/departures involving their current place) within last 8 events.
        audible_events = []
        for ev in self.events[-10:]:
            ev_place = ev["place_id"]
            from_place = ev.get("detail", {}).get("from_place")
            to_place = ev.get("detail", {}).get("to_place")
            if ev_place == pid or from_place == pid or to_place == pid:
                if ev["accepted"]:
                    audible_events.append(
                        {
                            "turn": ev["turn"],
                            "actor": ev["actor_name"],
                            "action": ev["action"],
                            "what_happened": ev["narrative"],
                        }
                    )

        return {
            "turn": self.turn,
            "you": {
                "id": ch["id"],
                "name": ch["name"],
                "current_place_id": pid,
                "current_place_name": place["name"],
                "pose": ch["pose"],
                "current_focus_target": ch.get("focus"),
                "objects_you_have_inspected": list(ch["inspected"]),
            },
            "surroundings": {
                "ambient_description": place["ambient"],
                "adjacent_places_you_can_walk_to": [
                    {"id": nid, "name": PLACES[nid]["name"]} for nid in place["connections"]
                ],
                "people_here_with_you": visible_people,
                "objects_visible_here": visible_objects,
            },
            "recent_audible_or_visible_events_here": audible_events[-6:],
            "your_short_term_memory": list(self.agent_memories.get(agent_id, []))[-6:],
            "available_actions": self.available_actions_for(agent_id),
        }

    def apply_action(self, actor_id: str, proposal: dict[str, Any]) -> dict[str, Any]:
        """Validate and execute one proposed action in the world.

        If invalid (e.g. non-adjacent move, speaking to someone not in the room,
        anachronistic speech, or pouring water where there is no vessel), the
        world REJECTS the proposal and records the rejection honestly.
        """
        if actor_id not in self.characters:
            raise ValueError(f"Unknown actor_id: {actor_id}")

        ch = self.characters[actor_id]
        pid = ch["place_id"]
        actor_label = ch["short_name"]
        action = str(proposal.get("action") or "").strip().lower()
        target = str(proposal.get("target") or "").strip()
        reason = str(proposal.get("reason") or "").strip()

        # 1. WAIT / REMAIN SILENT
        if action in {"remain_silent", "wait", "observe"}:
            thought = str(proposal.get("thought") or "").strip()
            ch["pose"] = "contemplating"
            ch["focus"] = None
            if actor_id == "nangong" and action in {"wait", "observe"}:
                nar = f"{actor_label}敛手静立于{PLACES[pid]['name']}，默观堂下动静。"
            else:
                nar = f"{actor_label}默然不语，敛容静思。"
            ev = self._record_event(
                actor_id,
                pid,
                "remain_silent",
                True,
                nar,
                {"thought": thought, "reason": reason},
            )
            if actor_id in self.agent_memories:
                self._remember(actor_id, f"在{PLACES[pid]['name']}保持沉默（{thought or '静观其变'}）。")
            return ev

        # 2. MOVE_TO
        if action == "move_to":
            allowed = PLACES[pid]["connections"]
            if target not in PLACES:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：{actor_label}欲前往未知地点“{target}”，该地点不存在。",
                    proposal,
                )
            if target == pid:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：{actor_label}已在{PLACES[pid]['name']}，无需重复移动。",
                    proposal,
                )
            if target not in allowed:
                allowed_names = "、".join(f"{PLACES[n]['name']}({n})" for n in allowed)
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：{PLACES[pid]['name']}与{PLACES[target]['name']}不直接相邻（当前仅可步行至：{allowed_names}）。",
                    proposal,
                )
            old_pid = pid
            ch["place_id"] = target
            ch["pose"] = "walking"
            ch["focus"] = None
            nar = f"{actor_label}自{PLACES[old_pid]['name']}缓步移至{PLACES[target]['name']}。"
            ev = self._record_event(
                actor_id,
                target,
                "move_to",
                True,
                nar,
                {"from_place": old_pid, "to_place": target, "reason": reason},
            )
            if actor_id in self.agent_memories:
                self._remember(actor_id, f"从{PLACES[old_pid]['name']}走到{PLACES[target]['name']}。")
            return ev

        # 3. INSPECT
        if action == "inspect":
            if target not in OBJECTS:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：不存在器物“{target}”。",
                    proposal,
                )
            obj = OBJECTS[target]
            if obj["place_id"] != pid:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：“{obj['name']}”位于{PLACES[obj['place_id']]['name']}，不在{actor_label}当前所在的{PLACES[pid]['name']}。",
                    proposal,
                )
            if target not in ch["inspected"]:
                ch["inspected"].append(target)
            ch["pose"] = "inspecting"
            ch["focus"] = target
            extra_state = f"（当前器态：{self.yiqi_label()}）" if target == "yiqi_vessel" else ""
            nar = f"{actor_label}走近细观【{obj['name']}】{extra_state}：{obj['detail']}"
            ev = self._record_event(
                actor_id,
                pid,
                "inspect",
                True,
                nar,
                {"object_id": target, "object_name": obj["name"], "reason": reason},
            )
            if actor_id in self.agent_memories:
                self._remember(actor_id, f"审视了{obj['name']}，得知：{obj['detail'][:90]}…")
            return ev

        # 4. POUR_WATER (Yiqi tilting vessel hydrostatics)
        if action == "pour_water":
            if pid != "ancestral_yard":
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：宥坐欹器设于太祖后稷庙右阶前，{actor_label}身在{PLACES[pid]['name']}，无法注水。",
                    proposal,
                )
            amount = str(proposal.get("amount") or "half").strip().lower()
            ch["pose"] = "pouring"
            ch["focus"] = "yiqi_vessel"
            prev_state = self.yiqi_state
            if amount in {"empty", "drain", "reset"}:
                self.yiqi_state = "empty"
                self.yiqi_angle_deg = 26.0
                effect = "倾出余水，器腹复空，宥坐欹器向一侧斜欹（虚则欹，+26°）。"
            elif amount in {"half", "moderate", "medium"} and prev_state != "half":
                self.yiqi_state = "half"
                self.yiqi_angle_deg = 0.0
                effect = "以铜勺挹水徐注至半满，原本斜倾的欹器渐渐稳立端平（中则正，0°）！"
            else:
                # Pouring more into an already half-full vessel, or pouring 'full' directly -> overturns!
                self.yiqi_state = "overturned"
                self.yiqi_angle_deg = 26.0
                effect = "继续注水至盈满器口，欹器重心骤失，轰然翻转倾覆，水尽泻于阶石，器身复归斜欹（满则覆，虚而欹）！"

            if "yiqi_vessel" not in ch["inspected"]:
                ch["inspected"].append("yiqi_vessel")

            nar = f"{actor_label}执勺向【宥坐欹器】注水——{effect}"
            ev = self._record_event(
                actor_id,
                pid,
                "pour_water",
                True,
                nar,
                {
                    "previous_state": prev_state,
                    "requested_amount": amount,
                    "new_state": self.yiqi_state,
                    "angle_deg": self.yiqi_angle_deg,
                    "reason": reason,
                },
            )
            for cid, c in self.characters.items():
                if c["place_id"] == pid and cid in self.agent_memories:
                    self._remember(cid, f"亲见{actor_label}注水试宥坐欹器：{effect}")
            return ev

        # 5. BOW (Zhou greeting ritual)
        if action == "bow":
            if target not in self.characters or target == actor_id:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：行揖礼对象“{target}”无效。",
                    proposal,
                )
            other = self.characters[target]
            if other["place_id"] != pid:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：{other['short_name']}此刻在{PLACES[other['place_id']]['name']}，不在{PLACES[pid]['name']}，无法当面行揖礼。",
                    proposal,
                )
            ch["pose"] = "bowing"
            ch["focus"] = target
            if actor_id == "confucius" and target == "laozi":
                ch["bowed_to_laozi"] = True
            elif actor_id == "laozi" and target == "confucius":
                ch["bowed_to_confucius"] = True
            nar = f"{actor_label}整冠敛袖，向{other['short_name']}恭敬拱手行揖礼。"
            ev = self._record_event(
                actor_id,
                pid,
                "bow",
                True,
                nar,
                {"target_id": target, "target_name": other["short_name"], "reason": reason},
            )
            if actor_id in self.agent_memories:
                self._remember(actor_id, f"在{PLACES[pid]['name']}向{other['short_name']}行揖礼。")
            return ev

        # 6. SPEAK
        if action == "speak":
            utterance = re.sub(r"\s+", " ", str(proposal.get("utterance") or "").strip())
            tone = str(proposal.get("tone") or "平实").strip()
            if not utterance:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界裁决拒绝：{actor_label}提议发言但内容为空。",
                    proposal,
                )
            # Epistemic horizon / anachronism check
            bad_terms = [t for t in ANACHRONISM_TERMS if t in utterance]
            if bad_terms:
                return self._reject(
                    actor_id,
                    pid,
                    action,
                    f"世界史观防越界拦截：台词含公元前518年尚不存在的后世词汇（{'、'.join(bad_terms)}），已退回。",
                    proposal,
                )

            co_ids = [cid for cid, c in self.characters.items() if c["place_id"] == pid and cid != actor_id]
            if target and target not in {"all", "here", ""} and target in self.characters:
                if self.characters[target]["place_id"] != pid:
                    other_name = self.characters[target]["short_name"]
                    return self._reject(
                        actor_id,
                        pid,
                        action,
                        f"世界裁决拒绝：{other_name}不在{PLACES[pid]['name']}（而在{PLACES[self.characters[target]['place_id']]['name']}），隔室不可闻。",
                        proposal,
                    )
                listener_label = f"对{self.characters[target]['short_name']}"
            elif co_ids:
                listener_label = "对在场众人"
            else:
                listener_label = "独处自语"

            if len(utterance) > 140:
                utterance = utterance[:139] + "…"

            ch["pose"] = "speaking"
            ch["last_utterance"] = utterance
            ch["focus"] = (
                target
                if (target and target in self.characters and target != actor_id)
                else None
            )
            nar = f"{actor_label}{listener_label}言（{tone}）：「{utterance}」"
            ev = self._record_event(
                actor_id,
                pid,
                "speak",
                True,
                nar,
                {
                    "target": target or "all",
                    "utterance": utterance,
                    "tone": tone,
                    "listeners": co_ids,
                    "reason": reason,
                },
            )
            if actor_id in self.agent_memories:
                self._remember(actor_id, f"我{listener_label}说：「{utterance}」")

            # Ambient scripted reply if player speaks directly to the chariot servant boy
            if actor_id == "nangong" and target == "servant" and pid == "gate_carriage":
                reply = "竖子拱手应道：「大夫放心，两马草料俱足，车轮轴辖已验，只候夫子与大夫考礼毕归鲁。」"
                self.characters["servant"]["last_utterance"] = "两马草料俱足，只候夫子与大夫考礼毕归鲁。"
                self._record_event(
                    "servant",
                    pid,
                    "speak",
                    True,
                    reply,
                    {"target": "nangong", "scripted": True},
                )
            return ev

        return self._reject(
            actor_id,
            pid,
            action or "unknown",
            f"世界裁决拒绝：未知动作类型“{action}”。",
            proposal,
        )

    def _reject(
        self,
        actor_id: str,
        place_id: str,
        action: str,
        message: str,
        proposal: dict[str, Any],
    ) -> dict[str, Any]:
        if actor_id in self.agent_memories:
            self._remember(actor_id, f"动作未获世界允许：{message}")
        return self._record_event(
            actor_id=actor_id,
            place_id=place_id,
            action=action,
            accepted=False,
            narrative=message,
            detail={"rejected_proposal": proposal},
        )

    def snapshot(self) -> dict[str, Any]:
        return {
            "turn": self.turn,
            "yiqi": {
                "state": self.yiqi_state,
                "angle_deg": self.yiqi_angle_deg,
                "label": self.yiqi_label(),
            },
            "places": list(PLACES.values()),
            "objects": [
                {
                    **obj,
                    "dynamic_state": self.yiqi_label() if oid == "yiqi_vessel" else None,
                }
                for oid, obj in OBJECTS.items()
            ],
            "characters": list(self.characters.values()),
            "player_available_actions": self.available_actions_for("nangong"),
            "events": self.events[-40:],
        }
