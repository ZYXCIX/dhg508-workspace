#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从多部正史中抽取关于长城的记载，生成 records_corpus.json。

数据源
------
    sources/raw/<书名>.txt      —— 殆知阁古代文献（github.com/garychowcmu/daizhigev20）
                                   二十四史原文，简体，公有领域

与 extract.py 的区别
--------------------
    extract.py   只处理《明史》，用人工校订的「行号 → 类别」白名单，precision 最高。
    本脚本       处理多部正史，用词表 + 规则自动抽取，recall 高但需复核，
                 故每条记录标 status="auto"；《明史》79 条仍由 extract.py 产出，
                 标 status="reviewed"。

收录规则
--------
    * 逐句切分（。！？），只收含「长城本体用词」的句子；
    * 用词随时代变化：长城/边墙/边垣/塞垣/大墙/长堑/塞围/障塞/故塞/
      亭障/列燧/钜防/界壕/壕堑；
    * 排除比喻与同名地名：倚之若长城、长城岭/山/岛、墙子岭、蒙墙口等；
    * 「方城」歧义太大（楚方城 vs 方城县），不自动收录，留待人工。

用法
----
    python extract_corpus.py                 # -> records_corpus.json
    python extract_corpus.py --stats         # 只打印统计，不写文件
"""

import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(HERE, "sources", "raw")
DEFAULT_OUTPUT = os.path.join(HERE, "records_corpus.json")

# ---------------------------------------------------------------------------
# 文献清单：id / 书名 / 作者 / 成书朝代 / 记述时代 / 文件名
# ---------------------------------------------------------------------------
WORKS = [
    dict(id="SJ",  title="史记",   author="司马迁", dynasty="西汉", era="秦汉", period="qin",      file="史记.txt"),
    dict(id="HS",  title="汉书",   author="班固",   dynasty="东汉", era="汉",   period="han",      file="汉书.txt"),
    dict(id="HHS", title="后汉书", author="范晔",   dynasty="南朝宋", era="汉", period="han",      file="后汉书.txt"),
    dict(id="WS",  title="魏书",   author="魏收",   dynasty="北齐", era="北朝", period="beichao",  file="魏书.txt"),
    dict(id="BQS", title="北齐书", author="李百药", dynasty="唐",   era="北朝", period="beichao",  file="北齐书.txt"),
    dict(id="ZS",  title="周书",   author="令狐德棻", dynasty="唐", era="北朝", period="beichao",  file="周书.txt"),
    dict(id="SS",  title="隋书",   author="魏征",   dynasty="唐",   era="隋",   period="sui",      file="隋书.txt"),
    dict(id="JS",  title="金史",   author="脱脱",   dynasty="元",   era="金",   period="jin",      file="金史.txt"),
]

SOURCE_URL = "https://github.com/garychowcmu/daizhigev20"
SOURCE_LICENSE = "公有领域（二十四史原文）"

# 长城本体用词（按时代覆盖；不含歧义过大的「方城」「塞」单字）
WALL_TERMS = [
    "长城", "边墙", "边垣", "塞垣", "大墙",
    "长堑", "塞围", "障塞", "故塞", "亭障", "列燧", "钜防",
    "界壕", "壕堑",
]

# 排除：比喻用法、同名地名、人名与专名
EXCLUDE_PATTERNS = [
    # 比喻
    "倚之若长城", "若长城", "长城之固", "坏汝万里长城",
    # 地名
    "长城岭", "长城山", "长城岛", "墙子岭", "蒙墙口", "塞围镇",
    # 人名 / 封号
    "长城公主", "长城弟", "弟长城",
    # 专名：塞王（秦末司马欣）、塞种（Saka）
    "塞王", "塞种",
]

JUAN_RES = [
    # 卷一 五帝本纪第一 ／ 卷一上 高帝纪第一上
    re.compile(r"^卷([一二三四五六七八九十百零〇]+[上下]?)[\s　]*(.*)$"),
    # 第一卷　　补帝纪第一
    re.compile(r"^第([一二三四五六七八九十百零〇]+)卷[\s　]*(.*)$"),
    # 周书卷一　　帝纪第一
    re.compile(r"^[^\s　]{1,6}卷([一二三四五六七八九十百零〇]+[上下]?)[\s　]*(.*)$"),
]
SENT_RE = re.compile(r"[^。！？]*[。！？]?")

CRITERIA = (
    "收录明确记载长城/边墙本体的句子：修筑、增建、损毁、战事、地理建置、关隘、"
    "方略议论、戍守作用等；排除比喻用法（倚之若长城）与同名地名"
    "（长城岭/山/岛、墙子岭、蒙墙口），以及城/宫/庙/围/狱等普通墙垣。"
)

_DIGITS = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
           "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def zh_num(s: str) -> int:
    section = num = 0
    for ch in s:
        if ch in _DIGITS:
            num = _DIGITS[ch]
        elif ch == "十":
            section += (num or 1) * 10
            num = 0
        elif ch == "百":
            section += (num or 1) * 100
            num = 0
    return section + num


def parse_juan(line: str):
    """识别卷标题，返回 (卷号文本, 标题)；不是卷标题则返回 None。"""
    s = line.strip()
    if not s or len(s) > 40:
        return None
    for pat in JUAN_RES:
        m = pat.match(s)
        if m:
            return "卷" + m.group(1), m.group(2).strip()
    return None


def section_of(title: str) -> str:
    if "本纪" in title or "帝纪" in title:
        return "本纪"
    if title.endswith("表") or "表第" in title:
        return "表"
    if "志" in title:
        return "志"
    if "传" in title:
        return "列传"
    return "其他"


def has_wall_term(text: str):
    return [t for t in WALL_TERMS if t in text]


def excluded(text: str) -> bool:
    return any(p in text for p in EXCLUDE_PATTERNS)


def categorize(text: str) -> str:
    """按句中动词推断记载类别。"""
    if any(w in text for w in ("筑", "修", "缮", "浚", "堑", "版筑")):
        return "修筑"
    if any(w in text for w in ("圮", "坏", "毁", "堕", "颓", "决", "陷")):
        return "损毁"
    if any(w in text for w in ("寇", "攻", "入寇", "犯", "围", "战", "击")):
        return "战事"
    if any(w in text for w in ("关", "口", "堡", "戍")):
        return "关隘"
    return "记载"


def split_sentences(line: str):
    out = []
    for s in SENT_RE.findall(line):
        s = s.strip()
        if s:
            out.append(s)
    return out


def parse_toc(lines):
    """识别卷首目录（连续的「卷N 篇名」行），返回 (目录条目, 正文起始下标)。"""
    i = 0
    while i < min(len(lines), 300) and not parse_juan(lines[i]):
        i += 1
    start = i
    entries = []
    while i < len(lines):
        ju = parse_juan(lines[i])
        if not ju:
            break
        entries.append((i, ju[0], ju[1]))
        i += 1
    if len(entries) < 5:          # 不像目录，说明篇名内嵌在正文里
        return [], 0
    return entries, i


def norm(s):
    return re.sub(r"[\s　>＞]+", "", s)


def build(stats_only=False):
    works, records = [], []
    for w in WORKS:
        path = os.path.join(RAW_DIR, w["file"])
        if not os.path.isfile(path):
            print("WARN: 缺少 %s，跳过 %s" % (path, w["title"]))
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()

        toc, body_start = parse_toc(lines)
        title2vol = {}
        for _, vol, title in toc:
            k = norm(title)
            if k and k not in title2vol:
                title2vol[k] = vol

        volume, vtitle = "", ""
        n = 0
        for idx, line in enumerate(lines, start=1):
            if idx - 1 < body_start:          # 跳过卷首目录
                continue
            ju = parse_juan(line)
            if ju:
                volume, vtitle = ju
                continue
            if not line.strip():
                continue

            # 正文中的篇名行（如「帝纪第一　高祖上」）用于定位卷次
            s = line.strip().lstrip(">")
            if 0 < len(s) <= 24:
                key = norm(s)
                vol = title2vol.get(key)
                if not vol:
                    for t, v in title2vol.items():
                        if key.startswith(t):
                            vol = v
                            break
                if vol:
                    volume, vtitle = vol, s
                    continue

            for sent in split_sentences(line):
                terms = has_wall_term(sent)
                if not terms or excluded(sent):
                    continue
                if len(sent) < 8:          # 过短多半是残句
                    continue
                n += 1
                records.append({
                    "id": "%s-%03d" % (w["id"], n),
                    "work_id": w["id"],
                    "work": w["title"],
                    "volume": volume or "卷?",
                    "section": section_of(vtitle) if vtitle else "其他",
                    "line": idx,
                    "dynasty": w["era"],
                    "period": w["period"],
                    "category": categorize(sent),
                    "status": "auto",
                    "terms": terms,
                    "text": sent,
                })
        works.append({
            "id": w["id"], "title": w["title"], "author": w["author"],
            "dynasty": w["dynasty"], "era": w["era"], "period": w["period"],
            "url": SOURCE_URL, "license": SOURCE_LICENSE, "n": n,
        })
        print("  %-6s %-4s  记录 %3d" % (w["id"], w["title"], n))

    doc = {
        "source": "sources/raw/*.txt（二十四史，殆知阁古代文献）",
        "source_path": SOURCE_URL,
        "topic": "历代长城称谓不同：战国与秦称长城，汉称塞/障塞/亭障，"
                 "北朝称长堑/塞围，隋称长城，金称界壕/壕堑，明称边墙/边垣/塞垣",
        "criteria": CRITERIA,
        "generated": date.today().isoformat(),
        "count": len(records),
        "works": works,
        "records": records,
    }
    return doc


def main(argv):
    stats_only = "--stats" in argv
    doc = build()
    print("合计 %d 条（status=auto，待复核）" % doc["count"])
    if stats_only:
        return 0
    with open(DEFAULT_OUTPUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("Wrote -> %s" % DEFAULT_OUTPUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
