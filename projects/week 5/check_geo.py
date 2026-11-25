#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
校验 geo/*.geojson 是否满足入库要求。

检查项
------
    * 是合法 GeoJSON（FeatureCollection）
    * 几何是 LineString / MultiLineString / Point
    * 坐标在经纬度范围内（EPSG:4326），防止把投影坐标当成经纬度
    * 线段至少 2 个点；无连续重复点
    * 每层必填属性：name / period / wall_type / confidence
    * 用 shapely（若已安装）检查自相交、估算总长度
    * 属性重复度：同一层内 name 是否全都一样（描线时容易忘记分段命名）

用法
----
    python check_geo.py                 # 检查 geo/ 下全部
    python check_geo.py geo/wall_qin.geojson
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEO_DIR = os.path.join(HERE, "geo")

REQUIRED = ["name", "period", "wall_type", "confidence"]
OK_GEOMS = {"LineString", "MultiLineString", "Point", "MultiPoint"}


def hav(a, b):
    la1, lo1 = math.radians(a[1]), math.radians(a[0])
    la2, lo2 = math.radians(b[1]), math.radians(b[0])
    dla, dlo = la2 - la1, lo2 - lo1
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * 6371000 * math.asin(min(1.0, math.sqrt(h)))


def coords_of(geom):
    t, c = geom.get("type"), geom.get("coordinates")
    if t == "LineString":
        return [c]
    if t == "MultiLineString":
        return c
    if t in ("Point", "MultiPoint"):
        return [[c]] if t == "Point" else [[p] for p in c]
    return []


def check_file(path):
    name = os.path.basename(path)
    errors, warns = [], []
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            fc = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        return [("ERROR", "无法解析：%s" % exc)], []

    if fc.get("type") != "FeatureCollection":
        errors.append("顶层不是 FeatureCollection")
        return errors, warns

    feats = fc.get("features", [])
    if not feats:
        errors.append("没有任何要素")

    total_km = 0.0
    names = set()
    bad_geom = 0

    for i, f in enumerate(feats):
        geom = f.get("geometry") or {}
        props = f.get("properties") or {}
        gt = geom.get("type")

        if gt not in OK_GEOMS:
            bad_geom += 1
            errors.append("#%d 几何类型不支持：%s" % (i, gt))
            continue

        for k in REQUIRED:
            if not str(props.get(k, "")).strip():
                errors.append("#%d 缺少属性 %s" % (i, k))
        names.add(str(props.get("name", "")))

        for line in coords_of(geom):
            if len(line) < 2:
                errors.append("#%d 线段点数 < 2" % i)
                continue
            for j, p in enumerate(line):
                if len(p) < 2:
                    errors.append("#%d 坐标格式异常" % i)
                    break
                lon, lat = p[0], p[1]
                if not (-180.5 <= lon <= 180.5 and -90.5 <= lat <= 90.5):
                    errors.append("#%d 坐标超出经纬度范围 (%.1f, %.1f) —— 是否导成了投影坐标？"
                                  % (i, lon, lat))
                    break
                if 1 <= j and p[:2] == line[j - 1][:2]:
                    warns.append("#%d 存在连续重复点" % i)
            for j in range(1, len(line)):
                total_km += hav(line[j - 1], line[j]) / 1000.0

    if len(names) == 1 and len(feats) > 3:
        warns.append("整层 name 完全相同（%s）——描线时建议按段落命名" % list(names)[0])

    # shapely 可选
    try:
        from shapely.geometry import shape
        invalid = sum(1 for f in feats if not shape(f["geometry"]).is_valid)
        if invalid:
            warns.append("%d 个要素几何无效（自相交等）" % invalid)
    except ImportError:
        pass

    return errors, warns


def main(argv):
    paths = argv[1:] or [
        os.path.join(GEO_DIR, f) for f in sorted(os.listdir(GEO_DIR))
        if f.lower().endswith(".geojson")
    ] if os.path.isdir(GEO_DIR) else []

    if not paths:
        print("没有找到 GeoJSON")
        return 1

    total_err = 0
    for p in paths:
        errors, warns = check_file(p)
        print("== %s" % os.path.basename(p))
        for kind, msg in errors:
            print("   ERROR  %s" % msg)
        for msg in warns[:8]:
            print("   WARN   %s" % msg)
        if len(warns) > 8:
            print("   WARN   …共 %d 条" % len(warns))
        if not errors and not warns:
            print("   OK")
        total_err += len(errors)
    print("\n%d 个文件，%d 个错误" % (len(paths), total_err))
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
