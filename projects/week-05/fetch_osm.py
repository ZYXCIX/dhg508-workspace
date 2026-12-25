#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 OpenStreetMap 抓取真实长城线位，生成 geo/*.geojson。

数据来源
--------
    OpenStreetMap（Overpass API），许可 ODbL-1.0
    © OpenStreetMap contributors — https://www.openstreetmap.org/copyright

说明
----
    * 只收 **way**（线状要素），relations 暂不展开；
    * 只收名称明确指向该时代长城的要素，避免把明长城误标成汉长城：
        - 汉：name 含「汉长城 / 阳关长城 / 汉塞」
        - 金：name 含「界壕 / 金初界壕」
    * 输出 EPSG:4326，交由 import_geo.py 入库；
    * 每条属性含 osm_id、name，便于回溯核对。

用法
----
    python fetch_osm.py            # 抓 汉 + 金
    python fetch_osm.py --han      # 只抓汉
    python fetch_osm.py --jin      # 只抓金
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "geo")

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

TARGETS = {
    "zhanguo": {
        "title": "齐长城",
        "bbox": (35.0, 116.0, 38.0, 122.0),
        "regex": "齐长城",
        "exclude": ["路", "街", "巷", "花园", "公园", "旅游区", "景区", "隧道",
                    "广场", "小区", "酒店", "公司", "幼儿园", "中学", "小学"],
        "period": "zhanguo",
        "wall_type": "wall",
        "confidence": "B",
        "file": "wall_zhanguo.geojson",
        "note": "OSM 中标注为齐长城的墙体段落（山东境内，西起平阴东至琅琊）；"
                "赵、燕、魏、中山、楚长城在 OSM 中无可用线位",
    },
    "qin": {
        "title": "秦长城",
        "bbox": (33.0, 100.0, 43.0, 120.0),
        "regex": "秦长城",
        "exclude": ["路", "街", "公园", "旅游区", "景区", "隧道", "广场",
                    "小区", "酒店", "公司", "博物馆", "遗址公园"],
        "period": "qin",
        "wall_type": "wall",
        "confidence": "B",
        "file": "wall_qin.geojson",
        "note": "OSM 中标注为秦长城的段落（内蒙古乌拉特前旗小佘太一带）；"
                "与赵北长城叠压，其余段落无开源线位",
    },
    "han": {
        "title": "汉长城（阳关段）",
        "bbox": (35.0, 85.0, 50.0, 130.0),
        "regex": "汉长城|阳关长城|汉塞",
        "exclude": ["路", "街", "公园", "旅游区", "景区", "隧道", "广场",
                    "小区", "酒店", "公司", "博物馆"],
        "period": "han",
        "wall_type": "wall",
        "confidence": "B",
        "file": "wall_han.geojson",
        "note": "OSM 中名称明确标注为汉长城的段落；其余河西汉塞尚无开源线位",
    },
    "beichao": {
        "title": "北齐长城（石峡段）",
        "bbox": (35.0, 100.0, 45.0, 122.0),
        "regex": "北齐长城|北魏长城|北朝长城",
        "exclude": ["路", "街", "公园", "旅游区", "景区", "隧道", "广场",
                    "小区", "酒店", "公司", "博物馆"],
        "period": "beichao",
        "wall_type": "wall",
        "confidence": "B",
        "file": "wall_beichao.geojson",
        "note": "OSM 中标注为北齐长城的段落（八达岭石峡段）；北朝长城整体测绘极少",
    },
    "sui": {
        "title": "隋长城",
        "bbox": (33.0, 100.0, 43.0, 118.0),
        "regex": "隋长城",
        "exclude": ["路", "街", "公园", "旅游区", "景区", "隧道", "广场",
                    "小区", "酒店", "公司", "博物馆"],
        "period": "sui",
        "wall_type": "wall",
        "confidence": "B",
        "file": "wall_sui.geojson",
        "note": "OSM 中标注为隋长城的段落",
    },
    "jin": {
        "title": "金界壕（东北路·临潢路等）",
        "bbox": (42.0, 114.0, 50.0, 128.0),
        "regex": "界壕",
        "period": "jin",
        "wall_type": "trench",
        "confidence": "B",
        "file": "wall_jin.geojson",
        "note": "OSM 中标注为金界壕/金初界壕的段落，覆盖内蒙古东部至黑龙江",
    },
}

QUERY = """
[out:json][timeout:120];
(
  way["name"~"{regex}"]({s},{w},{n},{e});
);
out geom;
"""


def overpass(query):
    last = None
    for url in ENDPOINTS:
        try:
            body = urllib.parse.urlencode({"data": query}).encode("utf-8")
            req = urllib.request.Request(
                url, data=body,
                headers={"User-Agent": "dhg508-course/1.0 (student project)"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("   %s 失败：%s" % (url.split("/")[2], exc))
            time.sleep(2)
    raise SystemExit("ERROR: 所有 Overpass 端点均不可用：%s" % last)


def stitch(ways, tol=3e-3):
    """把首尾相接的 way 拼成连续折线。

    tol=0.003° ≈ 330 m：仅桥接极短的数字化断点（OSM 里一条长城常被切成几十段），
    更大的空缺保留，不臆造连线。
    """
    from collections import defaultdict

    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))

    ends = defaultdict(list)
    for i, (coords, _meta) in enumerate(ways):
        ends[key(coords[0])].append((i, 0))
        ends[key(coords[-1])].append((i, 1))

    used = [False] * len(ways)
    out = []
    for i in range(len(ways)):
        if used[i]:
            continue
        used[i] = True
        coords = list(ways[i][0])
        ids = [ways[i][1]]

        while True:                                    # 向后接
            nxt = None
            for j, side in ends[key(coords[-1])]:
                if used[j]:
                    continue
                c2 = ways[j][0]
                nxt = (j, c2[1:] if side == 0 else list(reversed(c2))[1:])
                break
            if not nxt:
                break
            used[nxt[0]] = True
            ids.append(ways[nxt[0]][1])
            coords += nxt[1]

        while True:                                    # 向前接
            nxt = None
            for j, side in ends[key(coords[0])]:
                if used[j]:
                    continue
                c2 = ways[j][0]
                nxt = (j, list(reversed(c2))[:-1] if side == 0 else c2[:-1])
                break
            if not nxt:
                break
            used[nxt[0]] = True
            ids.append(ways[nxt[0]][1])
            coords = nxt[1] + coords

        out.append((coords, ids))
    return out


def to_geojson(cfg, elements):
    excl = cfg.get("exclude") or []
    raw, names, dropped = [], {}, 0
    for el in elements:
        tags = el.get("tags") or {}
        nm = (tags.get("name") or "").strip()
        if any(x in nm for x in excl):
            dropped += 1
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        coords = [[round(p["lon"], 6), round(p["lat"], 6)] for p in geom]
        raw.append((coords, el.get("id")))
        names[el.get("id")] = nm

    merged = stitch(raw)
    feats = []
    for coords, ids in merged:
        nm = next((names[i] for i in ids if names.get(i)), cfg["title"])
        feats.append({
            "type": "Feature",
            "properties": {
                "name": nm or cfg["title"],
                "period": cfg["period"],
                "wall_type": cfg["wall_type"],
                "confidence": cfg["confidence"],
                "source": "OpenStreetMap (ODbL), %d 个 osm way（首个 way/%s）"
                          % (len(ids), ids[0]),
                "osm_ways": len(ids),
                "note": cfg["note"],
            },
            "geometry": {"type": "LineString", "coordinates": coords},
        })
    if dropped:
        print("   已按名称排除 %d 个同名非墙体要素（路/公园/隧道等）" % dropped)
    return {"type": "FeatureCollection", "features": feats}


def bbox_of(fc):
    xs = [c[0] for f in fc["features"] for c in f["geometry"]["coordinates"]]
    ys = [c[1] for f in fc["features"] for c in f["geometry"]["coordinates"]]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def main(argv):
    explicit = [k for k in TARGETS if ("--" + k) in argv]
    want = explicit or list(TARGETS)
    os.makedirs(OUT_DIR, exist_ok=True)

    for key in want:
        cfg = TARGETS[key]
        s, w, n, e = cfg["bbox"]
        q = QUERY.format(regex=cfg["regex"], s=s, w=w, n=n, e=e)
        print("== %s  (%s)" % (key, cfg["title"]))
        data = overpass(q)
        els = data.get("elements", [])
        fc = to_geojson(cfg, els)
        if not fc["features"]:
            print("   0 段 —— OSM 中无此名称的线位，跳过（不生成空图层）")
            time.sleep(3)
            continue
        path = os.path.join(OUT_DIR, cfg["file"])
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(fc, fh, ensure_ascii=False, separators=(",", ":"))
        bb = bbox_of(fc)
        print("   ways=%d  segments=%d  bbox=%s" % (len(els), len(fc["features"]), bb))
        print("   -> %s" % path)
        time.sleep(3)

    print("\n完成。下一步：python import_geo.py --only <layer>")
    print("数据许可：© OpenStreetMap contributors, ODbL-1.0")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
