"""Download the source images and documents for the week-07 project.

Run from the project root:

    python code/fetch_sources.py

Every file is written to sources/raw/ and described in
sources/raw/manifest.json together with its provenance and licence.
The script is idempotent: existing files are skipped unless --force is given.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "sources" / "raw"
IMG_DIR = RAW / "images"
TXT_DIR = RAW / "texts"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
UA = (
    "DHG508-week07-student-research/1.0 "
    "(educational coursework; contact: zyxz0130@gmail.com)"
)

# Wikimedia Commons files used as visual references. Metadata (author,
# licence, source page) is fetched from the Commons API and stored in the
# manifest so the provenance travels with the file.
COMMONS_FILES = [
    {
        "id": "IMG-THD-01",
        "title": "File:Hall of Supreme Harmony 2010.jpg",
        "file": "images/taihedian_panorama_marcin_bialek_2010.jpg",
        "kind": "photograph",
        "subject": "太和殿正立面全景（清代现存建筑）",
        "used_for": "清代太和殿的面阔比例、重檐庑殿顶轮廓、门窗与彩画参考",
    },
    {
        "id": "IMG-THD-02",
        "title": "File:Hall of Supreme Harmony (20220218131450).jpg",
        "file": "images/taihedian_front_n509fz_2022.jpg",
        "kind": "photograph",
        "subject": "太和殿正面（含三层汉白玉台基与丹陛）",
        "used_for": "台基、栏杆、殿身与斗栱细部参考",
    },
    {
        "id": "IMG-THD-03",
        "title": "File:Sign of the Hall of Supreme Harmony.JPG",
        "file": "images/taihedian_plaque_immrdrake_2010.jpg",
        "kind": "photograph",
        "subject": "太和殿竖匾",
        "used_for": "确定牌匾为竖匾、蓝底金字；说明清乾隆以后匾额位置变化",
    },
    {
        "id": "IMG-THD-04",
        "title": "File:20200110 Hall of Supreme Harmony close up-2.jpg",
        "file": "images/taihedian_closeup_balon_greyjoy_2020.jpg",
        "kind": "photograph",
        "subject": "太和殿近景（檐下斗栱与瓦面）",
        "used_for": "斗栱、琉璃瓦与彩画细部参考",
    },
    {
        "id": "IMG-LED-01",
        "title": "File:明长陵祾恩殿全景.jpg",
        "file": "images/lingendian_panorama_history_research.jpg",
        "kind": "photograph",
        "subject": "明长陵祾恩殿全景（现存明代九间重檐庑殿顶大殿）",
        "used_for": "作为已毁永乐奉天殿的明代同等级大殿实物类比：面阔九间、进深五间、三层台基",
    },
    {
        "id": "IMG-LED-02",
        "title": "File:长陵祾恩殿.jpg",
        "file": "images/lingendian_front_patrick20242023.jpg",
        "kind": "photograph",
        "subject": "明长陵祾恩殿正面",
        "used_for": "明代九间大殿开间节奏与柱网参考",
    },
]

# Web pages kept as ground for the historical description. We save the raw
# HTML and a plain-text extraction.
WEB_PAGES = [
    {
        "id": "DOC-DPM-01",
        "url": "http://www.dpm.org.cn/explore/building/236465.html",
        "file": "texts/dpm_taihedian_official.html",
        "text_file": "texts/dpm_taihedian_official.txt",
        "publisher": "故宫博物院",
        "title": "太和殿",
        "used_for": "官方数据：面阔11间、进深5间、面积2377㎡、通高35.05m、台基8.13m、重檐庑殿顶、大吻与走兽",
    },
    {
        "id": "DOC-GMW-01",
        "url": "https://epaper.gmw.cn/wzb/html/2012-05/12/nw.D110000wzb_20120512_2-08.htm",
        "file": "texts/gmw_taihedian_fires_2012.html",
        "text_file": "texts/gmw_taihedian_fires_2012.txt",
        "publisher": "光明网《文摘报》",
        "title": "太和殿：四遭火焚",
        "used_for": "火灾与重修年表；奉天殿/皇极殿竖匾与改名经过",
    },
    {
        "id": "DOC-GMW-02",
        "url": "https://www.gmw.cn/02sz/2008-03/01/content_785795.htm",
        "file": "texts/gmw_digital_rules_2008.html",
        "text_file": "texts/gmw_digital_rules_2008.txt",
        "publisher": "光明网（摘自《紫禁城：无处不住的数字准则》）",
        "title": "紫禁城：无处不住的数字准则",
        "used_for": "明代奉天殿面阔九间、进深五间；康熙重建改为十一间的说法",
    },
    {
        "id": "DOC-CHINADAILY-01",
        "url": "http://ex.chinadaily.com.cn/exchange/partners/77/rss/channel/cn/columns/pi5y80/stories/WS5f5ad7afa31009ff9fddf998.html",
        "file": "texts/chinadaily_exhibition_2020.html",
        "text_file": "texts/chinadaily_exhibition_2020.txt",
        "publisher": "中新社 / 中国日报网转载",
        "title": "乾隆用的纱窗长啥样？450余件文物讲述600年紫禁城",
        "used_for": "引《明世宗实录》卷470“原旧广三十丈，深十五丈云”；嘉靖重建缩小、清太和殿拆除斜廊改防火墙；太和殿十脊兽为康熙三十四年重建原件",
    },
    {
        "id": "DOC-DPM-02",
        "url": "https://www.dpm.org.cn/court/system/236400.html",
        "file": "texts/dpm_changling_official.html",
        "text_file": "texts/dpm_changling_official.txt",
        "publisher": "故宫博物院",
        "title": "长陵",
        "used_for": "长陵祾恩殿：明代帝陵中唯一保存至今的祾恩殿，面阔9间、进深5间，60根整材楠木大柱；作为已毁永乐奉天殿的明代实物类比",
    },
    {
        "id": "DOC-CHICULTURE-01",
        "url": "https://chiculture.org.hk/sc/china-five-thousand-years/3379",
        "file": "texts/chiculture_changling_2020.html",
        "text_file": "texts/chiculture_changling_2020.txt",
        "publisher": "中国文化研究院（灿烂的中国文明）",
        "title": "明十三陵内的三座著名陵寝",
        "used_for": "祾恩殿建于1427年，三层汉白玉台基，面阔九间、进深五间，面积1956㎡，60根金丝楠木柱",
    },
    {
        "id": "DOC-THEPAPER-01",
        "url": "https://www.thepaper.cn/newsDetail_forward_9707659",
        "file": "texts/thepaper_taihedian_plaques_2020.html",
        "text_file": "texts/thepaper_taihedian_plaques_2020.txt",
        "publisher": "澎湃新闻·私家历史（李琮，2020-10-29）",
        "title": "宫苑杂谈｜民国初年故宫太和殿的三次“换匾”",
        "used_for": "清代太和殿原装如意云纹满汉合璧斗匾：匾上左满右汉（从匾额自身角度，即观者左汉右满）纵向书写；满文名 amba hvwaliyambure deyen；1913 年袁世凯去满文",
    },
]

# Wikisource pages kept as plain-text excerpts with stable URLs and revisions.
WIKISOURCE_PAGES = [
    {
        "id": "DOC-MINGSHI-68",
        "url": "https://zh.wikisource.org/wiki/%E6%98%8E%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)/%E5%8D%B768",
        "api_page": "明史 (維基文庫點校本)/卷68",
        "file": "texts/mingshi_juan68_gongshi.txt",
        "publisher": "《明史》卷六十八 志第四十四 舆服四（维基文库点校本）",
        "title": "宫室之制",
        "start_marker": "宮室之制：",
        "end_marker": "親王府制：",
        "used_for": "原始文献：永乐十五年北京奉天殿、十八年营建北京、“悉如南京，壮丽过之”；嘉靖三十六年三殿灾、四十一年改名皇极殿、中极殿、建极殿",
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def commons_info(titles: list[str]) -> dict[str, dict]:
    params = {
        "action": "query",
        "format": "json",
        "titles": "|".join(titles),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1920,
    }
    r = requests.get(COMMONS_API, params=params, headers={"User-Agent": UA}, timeout=60)
    r.raise_for_status()
    pages = r.json()["query"]["pages"]
    out = {}
    for page in pages.values():
        if "imageinfo" not in page:
            continue
        ii = page["imageinfo"][0]
        em = ii.get("extmetadata", {})
        out[page["title"]] = {
            "canonical_title": page["title"],
            "descriptionurl": ii.get("descriptionurl"),
            "original_url": ii.get("url"),
            "thumb_url": ii.get("thumburl"),
            "width": ii.get("width"),
            "height": ii.get("height"),
            "mime": ii.get("mime"),
            "license": em.get("LicenseShortName", {}).get("value"),
            "license_url": em.get("LicenseUrl", {}).get("value"),
            "artist": em.get("Artist", {}).get("value"),
            "credit": em.get("Credit", {}).get("value"),
            "image_description": em.get("ImageDescription", {}).get("value"),
            "datetime_original": em.get("DateTimeOriginal", {}).get("value"),
        }
    return out


def strip_html(html: str) -> str:
    from html.parser import HTMLParser

    class TextExtractor(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.parts: list[str] = []
            self.skip = 0

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "noscript"):
                self.skip += 1
            elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "tr"):
                self.parts.append("\n")

        def handle_endtag(self, tag):
            if tag in ("script", "style", "noscript") and self.skip:
                self.skip -= 1

        def handle_data(self, data):
            if not self.skip:
                self.parts.append(data)

    p = TextExtractor()
    p.feed(html)
    text = "".join(p.parts)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    args = ap.parse_args()

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    TXT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"images": [], "documents": []}
    by_id = {item["id"]: item for item in manifest["images"] + manifest["documents"]}

    info = commons_info([c["title"] for c in COMMONS_FILES])
    for spec in COMMONS_FILES:
        m = info.get(spec["title"])
        if not m:
            print("MISSING on Commons:", spec["title"], file=sys.stderr)
            continue
        dest = RAW / spec["file"]
        url = m["thumb_url"] or m["original_url"]
        if args.force or not dest.exists():
            print("GET", url)
            r = requests.get(url, headers={"User-Agent": UA}, timeout=120)
            r.raise_for_status()
            dest.write_bytes(r.content)
            time.sleep(1.0)
        data = dest.read_bytes()
        entry = {
            **spec,
            "path": spec["file"],
            "source_page": m["descriptionurl"],
            "download_url": url,
            "original_url": m["original_url"],
            "downloaded_size_px": [m["width"], m["height"]],
            "license": m["license"],
            "license_url": m["license_url"],
            "author_html": m["artist"],
            "credit_html": m["credit"],
            "date": m["datetime_original"],
            "bytes": len(data),
            "sha256": sha256(data),
            "retrieved": time.strftime("%Y-%m-%d"),
        }
        by_id[spec["id"]] = entry
        print("OK", spec["file"], len(data), "bytes", "|", m["license"])

    browser_ua = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
    }
    for spec in WEB_PAGES:
        dest = RAW / spec["file"]
        if args.force or not dest.exists():
            print("GET", spec["url"])
            try:
                r = requests.get(spec["url"], headers=browser_ua, timeout=60)
                r.raise_for_status()
                r.encoding = r.apparent_encoding or r.encoding
                dest.write_text(r.text, encoding="utf-8")
            except Exception as exc:  # keep manifest honest about failures
                print("FAILED", spec["url"], exc, file=sys.stderr)
                continue
        html = dest.read_text(encoding="utf-8", errors="replace")
        text = strip_html(html)
        txt_dest = RAW / spec["text_file"]
        txt_dest.write_text(text, encoding="utf-8")
        data = dest.read_bytes()
        entry = {
            **spec,
            "path": spec["file"],
            "text_path": spec["text_file"],
            "bytes": len(data),
            "sha256": sha256(data),
            "text_chars": len(text),
            "retrieved": time.strftime("%Y-%m-%d"),
        }
        by_id[spec["id"]] = entry
        print("OK", spec["file"], len(data), "bytes, text", len(text), "chars")

    for spec in WIKISOURCE_PAGES:
        params = {
            "action": "parse",
            "format": "json",
            "page": spec["api_page"],
            "prop": "wikitext|revid",
            "formatversion": 2,
        }
        r = requests.get("https://zh.wikisource.org/w/api.php", params=params, headers={"User-Agent": UA}, timeout=60)
        r.raise_for_status()
        parsed = r.json()["parse"]
        wikitext = parsed["wikitext"]
        start = wikitext.find(spec["start_marker"])
        end = wikitext.find(spec["end_marker"], start + 1)
        excerpt = wikitext[start:end].strip() if start != -1 and end != -1 else wikitext
        dest = RAW / spec["file"]
        dest.write_text(excerpt, encoding="utf-8")
        data = dest.read_bytes()
        entry = {
            "id": spec["id"],
            "path": spec["file"],
            "url": spec["url"],
            "api_page": spec["api_page"],
            "revision_id": parsed.get("revid"),
            "publisher": spec["publisher"],
            "title": spec["title"],
            "used_for": spec["used_for"],
            "bytes": len(data),
            "sha256": sha256(data),
            "retrieved": time.strftime("%Y-%m-%d"),
        }
        by_id[spec["id"]] = entry
        print("OK", spec["file"], len(data), "bytes, rev", parsed.get("revid"))

    manifest = {
        "project": "明朝奉天殿和清朝太和殿的对比 (week-07)",
        "note": "Original source materials kept in sources/raw/. Provenance for every item below.",
        "images": [by_id[s["id"]] for s in COMMONS_FILES if s["id"] in by_id],
        "documents": [
            by_id[s["id"]]
            for s in WEB_PAGES + WIKISOURCE_PAGES
            if s["id"] in by_id
        ],
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote", manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
