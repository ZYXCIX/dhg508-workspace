#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download primary historical texts and visual reference images for Week 8:
'Confucius Visits Zhou to Ask About Rites' (孔子适周问礼).

Inherited from Week 8; run from this project's root (`projects/Final Project`)
if you ever need to re-fetch the original source manifest:

    python -X utf8 code/fetch_sources.py

Every downloaded file is stored untouched in `sources/raw/` and recorded in
`sources/raw/manifest.json` with its origin URL, licence, SHA-256 hash, and
purpose in the simulation.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "sources" / "raw"
TXT_DIR = RAW_DIR / "texts"
IMG_DIR = RAW_DIR / "images"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"

UA = (
    "DHG508-week08-historical-simulation/1.0 "
    "(educational coursework; Python requests)"
)

WIKISOURCE_TEXTS = [
    {
        "id": "SRC-SJ-047",
        "query_title": "史記/卷047",
        "file": "texts/shiji_047_kongzi_shijia.txt",
        "work": "《史记·孔子世家》",
        "author": "司马迁（西汉）",
        "period_written": "约前1世纪（西汉太初年间）",
        "used_for": (
            "核心叙事来源：南宫敬叔言于鲁君、赐一乘车两马一竖子俱适周问礼、"
            "盖见老子云、老子辞别赠言（聪明深察而近于死者……去子之骄气与多欲，态色与淫志）、"
            "孔子归谓弟子“至于龙，吾不能知，其乘风云而上天。吾今日见老子，其犹龙邪！”"
        ),
    },
    {
        "id": "SRC-SJ-063",
        "query_title": "史記/卷063",
        "file": "texts/shiji_063_laozi_hanfei.txt",
        "work": "《史记·老子韩非列传》",
        "author": "司马迁（西汉）",
        "period_written": "约前1世纪（西汉）",
        "used_for": (
            "老子身份与问礼异文：老子姓李氏，名耳，字聃，周守藏室之史也；"
            "孔子适周，将问礼于老子；老子曰“子所言者，其人与骨皆已朽矣，独其言在耳……"
            "良贾深藏若虚，君子盛德容貌若愚；去子之骄气与多欲，态色与淫志，是皆无益于子之身”；"
            "同时记载老莱子、太史儋等老子其人异说（收入 questions.md）。"
        ),
    },
    {
        "id": "SRC-LJ-ZZW",
        "query_title": "禮記/曾子問",
        "file": "texts/liji_zengzi_wen.txt",
        "work": "《礼记·曾子问》",
        "author": "先秦至西汉儒家礼学传本",
        "period_written": "战国至西汉编定",
        "used_for": (
            "最具体可考的“问礼”实质内容：孔子四次自述“昔者吾从老聃助葬于巷党，及堩，日有食之”、"
            "“吾闻诸老聃曰”（君薨世子生之礼、天子诸侯丧祭先后、下殇葬礼、宗庙主出庙入庙必跸等），"
            "支撑模拟中孔子与老聃关于周室丧祭变礼的专业对话。"
        ),
    },
    {
        "id": "SRC-KZJY-03",
        "query_title": "孔子家語/卷三",
        "file": "texts/kongzi_jiayu_juan03_guanzhou.txt",
        "work": "《孔子家语·卷三（含〈观周〉第十一）》",
        "author": "旧题孔门后学辑、三国魏王肃注",
        "period_written": "战国秦汉旧说汇编，曹魏王肃整理（3世纪）",
        "used_for": (
            "空间与器物细节来源：孔子谓南宫敬叔“吾闻老聃博古知今，通礼乐之原，明道德之归，则吾师也”；"
            "至周问礼于老聃，历郊社之所，考明堂之则（四门墉有尧舜之容、桀纣之象），察庙朝之度；"
            "入后稷之庙，右阶之前有金人焉，三缄其口，而铭其背（古之慎言人也，戒之哉！无多言，多言多败……）。"
        ),
    },
    {
        "id": "SRC-XZ-YZ",
        "query_title": "荀子/宥坐篇",
        "file": "texts/xunzi_youzuo.txt",
        "work": "《荀子·宥坐篇第二十八》",
        "author": "荀况及其后学（战国晚期）",
        "period_written": "约前3世纪",
        "used_for": (
            "宥坐欹器互动机制来源：“孔子观于鲁桓公之庙，有欹器焉……守庙者曰：此盖为宥坐之器。"
            "孔子曰：吾闻宥坐之器者，虚则欹，中则正，满则覆。孔子顾谓弟子曰：注水焉！弟子挹水而注之。"
            "中而正，满而覆，虚而欹。”（注：《荀子》《家语·三恕》记于鲁桓公庙，《文子》《淮南子》另有周庙等传述，"
            "本模拟将欹器置于周庙阶前供注水实验，并在证据表标明 inferred/invented 移置说明及 questions.md 辨析。）"
        ),
    },
    {
        "id": "SRC-ZZ-TY",
        "query_title": "莊子/天運",
        "file": "texts/zhuangzi_tianyun.txt",
        "work": "《庄子·外篇·天运》",
        "author": "庄周后学（战国中晚期）",
        "period_written": "约前4—前3世纪",
        "used_for": (
            "道家视角下的孔老论辩层累：“孔子行年五十有一而不闻道，乃南之沛见老聃”及论六经陈迹；"
            "用于对比《史记》“适周”与《庄子》“南之沛/行年五十一”两种叙事系统（记入 questions.md，不混入前518年洛邑场景台词）。"
        ),
    },
    {
        "id": "SRC-LY-01",
        "query_title": "論語/學而第一",
        "file": "texts/lunyu_01_xueer.txt",
        "work": "《论语·学而第一》",
        "author": "孔子弟子及再传弟子辑（春秋末至战国初）",
        "period_written": "约前5—前4世纪编定",
        "used_for": "孔子思想与语体参照：学而时习、孝弟为本、礼之用和为贵、君子务本、过则勿惮改、不患人之不己知等。",
    },
    {
        "id": "SRC-LY-02",
        "query_title": "論語/為政第二",
        "file": "texts/lunyu_02_weizheng.txt",
        "work": "《论语·为政第二》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "孔子德礼之治与为学次第：为政以德、道之以德齐之以礼、吾十有五而志于学三十而立、温故知新、学而不思则罔、知之为知之、君子不器、见义不为无勇等。",
    },
    {
        "id": "SRC-LY-03",
        "query_title": "論語/八佾第三",
        "file": "texts/lunyu_03_bayi.txt",
        "work": "《论语·八佾第三》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "孔子对周礼的推崇与礼意：周监于二代郁郁乎文哉吾从周、人而不仁如礼何、子入大庙每事问、君使臣以礼、乐而不淫哀而不伤、居上不宽为礼不敬等。",
    },
    {
        "id": "SRC-LY-04",
        "query_title": "論語/里仁第四",
        "file": "texts/lunyu_04_liren.txt",
        "work": "《论语·里仁第四》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "仁、义、忠恕与慎言：里仁为美、朝闻道夕死可矣、君子喻于义、见贤思齐、夫子之道忠恕、君子欲讷于言而敏于行、德不孤必有邻、不患无位患所以立等。",
    },
    {
        "id": "SRC-LY-05",
        "query_title": "論語/述而第七",
        "file": "texts/lunyu_07_shuer.txt",
        "work": "《论语·述而第七》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "孔子自述志向与学风：述而不作信而好古、学而不厌诲人不倦、德之不修学之不讲是吾忧、三人行必有我师、发愤忘食乐以忘忧、饭疏食饮水乐在其中、不义而富且贵如浮云、子不语怪力乱神等。",
    },
    {
        "id": "SRC-LY-06",
        "query_title": "論語/顏淵第十二",
        "file": "texts/lunyu_12_yanyuan.txt",
        "work": "《论语·颜渊第十二》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "克己复礼为仁、非礼勿视听言动、己所不欲勿施于人、君子成人之美、政者正也、民无信不立、君子以文会友以友辅仁等。",
    },
    {
        "id": "SRC-LY-07",
        "query_title": "論語/子路第十三",
        "file": "texts/lunyu_13_zilu.txt",
        "work": "《论语·子路第十三》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "正名、德政与君子品格：名不正则言不顺、其身正不令而行、庶富教、君子和而不同小人同而不和、君子泰而不骄、刚毅木讷近仁、无欲速无见小利、居处恭执事敬与人忠等。",
    },
    {
        "id": "SRC-LY-08",
        "query_title": "論語/衞靈公第十五",
        "file": "texts/lunyu_15_weilinggong.txt",
        "work": "《论语·卫灵公第十五》",
        "author": "孔子弟子及再传弟子辑",
        "period_written": "约前5—前4世纪编定",
        "used_for": "君子固穷、君子求诸己、己所不欲勿施于人、小不忍则乱大谋、人能弘道非道弘人、当仁不让于师、有教无类、道不同不相为谋、辞达而已等。",
    },
    {
        "id": "SRC-DDJ",
        "query_title": "道德真經",
        "file": "texts/daodejing.txt",
        "work": "《道德经（道藏〈道德真经〉本）》",
        "author": "老子（旧题春秋末李耳，战国至汉初成书传本）",
        "period_written": "战国至汉初成书，传统归于老聃",
        "used_for": (
            "老聃思想与语体参照：道法自然、上善若水、见素抱朴少私寡欲、无为而治、知者不言、柔弱胜刚强、"
            "江海下百川、慈俭不敢为天下先、祸福相倚、治大国若烹小鲜、礼者忠信之薄等（作为其思想底色，不得在台词中说出书名）。"
        ),
    },
    {
        "id": "SRC-LJ-LY",
        "query_title": "禮記/禮運",
        "file": "texts/liji_liyun.txt",
        "work": "《礼记·礼运》",
        "author": "先秦至西汉儒家礼学传本",
        "period_written": "战国至西汉编定",
        "used_for": "孔子论大同小康与礼之起源：大道之行天下为公、选贤与能讲信修睦；大道既隐天下为家、礼义以为纪；饮食男女之大欲与礼之所由起，支撑孔子对周礼与理想秩序的深层思考。",
    },
]

COMMONS_IMAGES = [
    {
        "id": "IMG-HAN-RELIEF",
        "commons_title": "File:孔子见老子00242.jpg",
        "file": "images/han_relief_confucius_meets_laozi.jpg",
        "thumb_width": 1280,
        "subject": "东汉画像石“孔子见老子”（江苏邳州占城乡出土祠堂右山墙，第三层刻孔子见老子，第五层车马）",
        "used_for": "汉代视觉记忆中的孔老相见揖礼姿态、冠服轮廓与随行车马构图参考",
    },
    {
        "id": "IMG-LUOYANG-CHARIOT",
        "commons_title": "File:Eastern Zhou Royal Chariot Pit, Luoyang 01.jpg",
        "file": "images/luoyang_eastern_zhou_chariot_pit.jpg",
        "thumb_width": 1280,
        "subject": "河南洛阳东周王城车马坑遗迹（东周王城考古实物）",
        "used_for": "东周洛邑（王城）车马尺度、双马独辀木车结构（“一乘车、两马”）考古参考",
    },
    {
        "id": "IMG-MING-QIQI",
        "commons_title": "File:Confucius qiqi.jpg",
        "file": "images/confucius_examining_qiqi.jpg",
        "thumb_width": 1000,
        "subject": "明版插图《孔子观欹器》（孔子与弟子注水试宥坐欹器）",
        "used_for": "宥坐欹器双轴悬吊支架与注水倾覆（虚则欹、中则正、满则覆）的器形与互动参考",
    },
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw or "")
    return html.unescape(text).strip()


def _replace_variant_blocks(text: str) -> str:
    """Resolve MediaWiki -{...}- variant wrappers with balanced nested braces.

    - Multi-line / pronunciation boxes (-{zh-hant;zh-hans| ... }-) are dropped entirely.
    - Inline variant markup (-{蜡}-, -{zh:顚;zh-hant:顛;zh-hans:颠}-) keeps one readable form.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("-{", i):
            depth = 1
            j = i + 2
            while j < n:
                if text.startswith("-{", j):
                    depth += 1
                    j += 2
                    continue
                if text.startswith("}-", j):
                    depth -= 1
                    if depth == 0:
                        break
                    j += 2
                    continue
                j += 1
            if depth == 0:
                content = text[i + 2 : j]
                if "\n" in content or content.startswith("zh-hant;zh-hans"):
                    i = j + 2
                    continue
                if ";" in content and "zh" in content:
                    parts: dict[str, str] = {}
                    for part in content.split(";"):
                        if ":" in part:
                            k, v = part.split(":", 1)
                            parts[k.strip()] = v.strip()
                    out.append(parts.get("zh-hant") or parts.get("zh-hans") or parts.get("zh") or content.split("|")[0])
                else:
                    out.append(content.split("|")[0])
                i = j + 2
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def clean_wikitext(raw: str) -> str:
    """Strip MediaWiki/HTML clutter from fetched classical texts while keeping full readable text."""
    text = raw.replace("\r\n", "\n")
    # Variant templates: {{另2|A|B}} / {{另|A|B}} -> keep the first readable variant
    text = re.sub(r"\{\{另2?\|([^|{}]+)(?:\|[^{}]*)?\}\}", r"\1", text)
    # Inline commentary notes {{*|...}} (e.g. Wang Su's notes in Kongzi Jiayu) are removed
    text = re.sub(r"\{\{\*\|([^{}]*)\}\}", "", text)
    # Resolve/drop -{...}- variant and multimedia boxes with balanced braces
    text = _replace_variant_blocks(text)
    # Templates (single-line, nested and multi-line such as headers / 道藏header / further / wikipedia)
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
        text = re.sub(r"\{\{[\s\S]*?\}\}", "", text)
    # External links [http://... label] -> label; bare links removed
    text = re.sub(r"\[https?://\S+\s+([^\]]+)\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\]", "", text)
    # Citation / footnote references
    text = re.sub(r"<ref[^>]*/>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<ref[^>]*>[\s\S]*?</ref>", "", text, flags=re.IGNORECASE)
    # Bold / italic quotes, keep link display text [[A|B]] -> B, [[A]] -> A
    text = re.sub(r"'{2,3}", "", text)
    text = re.sub(r"\[\[Category:[^\]]+\]\]\n*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", text)
    # Remaining HTML tags & entities
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)

    cleaned_lines: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            cleaned_lines.append("")
            continue
        if "校勘記" in s:
            break
        if s in {"}}", "zh-hant;zh-hans", "zh-hans;zh-hant"} or (s.startswith("|times=") and s.endswith("}}")):
            continue
        if s.startswith("*"):
            s = s.lstrip("*").strip()
            if not s or s in {"註疏", "注疏"}:
                continue
        s = re.sub(r"^=+\s*(.*?)\s*=+$", r"\1", s)
        s = re.sub(r"[ \t]+", " ", s).strip()
        cleaned_lines.append(s)
    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text


def fetch_wikisource(session: requests.Session, item: dict, force: bool) -> dict:
    dest = RAW_DIR / item["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.is_file() and not force:
        actual = dest.read_bytes()
        title_match = re.search(r"《([^》]+)》", actual.decode("utf-8", errors="replace")[:400])
        existing_title = title_match.group(1) if title_match else item["query_title"]
        return {
            "id": item["id"],
            "kind": "classical_text",
            "work": item["work"],
            "author": item["author"],
            "period_written": item["period_written"],
            "local_path": f"sources/raw/{item['file']}",
            "source_title": existing_title,
            "source_url": f"https://zh.wikisource.org/wiki/{existing_title}",
            "revision_id": None,
            "revision_timestamp": None,
            "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
            "bytes": len(actual),
            "sha256": sha256_bytes(actual),
            "used_for": item["used_for"],
        }

    raw_url = "https://zh.wikisource.org/w/index.php"
    resolved_title = item["query_title"]
    raw_wiki = ""
    for hop in range(4):
        resp = None
        for attempt in range(6):
            resp = session.get(raw_url, params={"title": resolved_title, "action": "raw"}, timeout=25)
            if resp.status_code == 429:
                wait = 8.0 * (attempt + 1)
                print(f"  [rate-limit] 429, waiting {wait:.0f}s (attempt {attempt + 1}/6) ...")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            break
        if resp is None or resp.status_code == 429:
            raise RuntimeError(f"Wikisource request failed for {resolved_title}")
        raw_wiki = resp.text
        m_redirect = re.match(r"\s*#(?:REDIRECT|重定向)\s*\[\[([^\]|#]+)", raw_wiki, flags=re.IGNORECASE)
        if m_redirect:
            resolved_title = m_redirect.group(1).strip()
            time.sleep(0.8)
            continue
        break
    if re.match(r"\s*#(?:REDIRECT|重定向)", raw_wiki, flags=re.IGNORECASE):
        raise RuntimeError(f"Wikisource raw title is still a redirect: {item['query_title']} -> {raw_wiki[:80]}")
    cleaned = clean_wikitext(raw_wiki)
    header = (
        f"# {item['work']}\n"
        f"# 来源：维基文库（Wikisource）《{resolved_title}》（action=raw 原文抓取）\n"
        f"# URL：https://zh.wikisource.org/wiki/{resolved_title}\n"
        f"# 许可：原文属公有领域（Public Domain），维基文库编校文本遵循 CC BY-SA 4.0\n\n"
    )
    payload = (header + cleaned).encode("utf-8")
    if force or not dest.is_file():
        dest.write_bytes(payload)

    actual = dest.read_bytes()
    return {
        "id": item["id"],
        "kind": "classical_text",
        "work": item["work"],
        "author": item["author"],
        "period_written": item["period_written"],
        "local_path": f"sources/raw/{item['file']}",
        "source_title": resolved_title,
        "source_url": f"https://zh.wikisource.org/wiki/{resolved_title}",
        "revision_id": None,
        "revision_timestamp": None,
        "licence": "Public Domain (classical text) / CC BY-SA 4.0 (Wikisource edition)",
        "bytes": len(actual),
        "sha256": sha256_bytes(actual),
        "used_for": item["used_for"],
    }


def fetch_commons_image(session: requests.Session, item: dict, force: bool) -> dict:
    dest = RAW_DIR / item["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)

    params = {
        "action": "query",
        "titles": item["commons_title"],
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": item["thumb_width"],
        "format": "json",
    }
    resp = session.get(COMMONS_API, params=params, timeout=25)
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise RuntimeError(f"Commons imageinfo missing: {item['commons_title']}")

    ii = page["imageinfo"][0]
    ext = ii.get("extmetadata", {})
    download_url = ii.get("thumburl") or ii.get("url")
    description_url = ii.get("descriptionurl", "")

    if force or not dest.is_file():
        img_resp = session.get(download_url, timeout=40)
        img_resp.raise_for_status()
        dest.write_bytes(img_resp.content)

    actual = dest.read_bytes()
    artist = strip_html(ext.get("Artist", {}).get("value", "Unknown"))
    licence_short = strip_html(ext.get("LicenseShortName", {}).get("value", "Public domain"))
    licence_url = strip_html(ext.get("LicenseUrl", {}).get("value", ""))
    desc = strip_html(ext.get("ImageDescription", {}).get("value", ""))

    return {
        "id": item["id"],
        "kind": "reference_image",
        "subject": item["subject"],
        "local_path": f"sources/raw/{item['file']}",
        "commons_title": page["title"],
        "source_url": description_url,
        "download_url": download_url,
        "author_or_credit": artist,
        "licence": licence_short,
        "licence_url": licence_url,
        "original_description": desc,
        "bytes": len(actual),
        "sha256": sha256_bytes(actual),
        "used_for": item["used_for"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch primary sources and reference images for Week 8.")
    parser.add_argument("--force", action="store_true", help="Re-download existing files.")
    args = parser.parse_args()

    TXT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": UA})

    entries: list[dict] = []
    for item in WIKISOURCE_TEXTS:
        print(f"[text] fetching {item['id']} ({item['work']}) ...")
        entries.append(fetch_wikisource(session, item, force=args.force))
        time.sleep(1.0)

    for item in COMMONS_IMAGES:
        print(f"[image] fetching {item['id']} ({item['commons_title']}) ...")
        entries.append(fetch_commons_image(session, item, force=args.force))
        time.sleep(0.4)

    manifest = {
        "project": "DHG508 Week 8 — 孔子适周问礼 (Confucius Visits Zhou to Ask About Rites)",
        "fetched_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_count": len(entries),
        "sources": entries,
    }
    manifest_path = RAW_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Done. Wrote {len(entries)} records to {manifest_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
