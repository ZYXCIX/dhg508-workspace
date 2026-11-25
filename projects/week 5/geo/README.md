# geo/ —— 本地自绘图层目录

把在 QGIS 里描好的 GeoJSON 放进这个目录，`import_geo.py` 会自动登记，**不需要改代码**。

## 命名规则

```
<图层名>.geojson              单文件图层
<图层名>__<分段名>.geojson    同一图层的多个分段（双下划线）
```

示例：

```
geo/wall_jin.geojson              → 图层 wall_jin
geo/wall_han__hexi.geojson        ┐
geo/wall_han__liaodong.geojson    ├→ 合并为图层 wall_han
geo/wall_han__shuofang.geojson    ┘
```

## 坐标要求

**必须是经纬度（EPSG:4326）。** 若导出成投影坐标，脚本会报错并提示重新导出，
不会静默错位入库。

## 属性字段（建议统一）

| 字段 | 取值 | 用途 |
|---|---|---|
| `name` | 段落名，如「汉塞·酒泉段」 | 前端标注 |
| `period` | `zhanguo` / `qin` / `han` / `beichao` / `sui` / `jin` / `ming` | 时间轴 |
| `wall_type` | `wall` / `trench` / `beacon_line` / `fence` | 线型 |
| `confidence` | `A` 实测 / `B` 文献确指 / `C` 示意 | 实线/虚线 |
| `source` | 出处，如「吴礽骧《河西汉塞调查与研究》图 12」 | 溯源 |

本地图层的 `properties` 会**原样保留**到 `geo_features.props`，前端可直接读取分色分线型。

## 可选：标题与授权

在 `geo/layers.json` 里为图层补充元信息（可省略，缺省用图层名 / “自绘”）：

```json
{
  "wall_han": {
    "title": "汉长城",
    "license": "自绘，据《河西汉塞调查与研究》",
    "simplify": 0.0002
  }
}
```

`simplify` 为抽稀容差（单位：度）；线状要素建议 `0.0002`，点状要素用 `0`。

## 常用命令

```bash
python import_geo.py --list               # 看看有哪些图层、哪些文件
python import_geo.py --only wall_han      # 只重建这一层，其它层和地形不动
python import_geo.py --only wall_han,wall_jin
python import_geo.py                      # 全量重建（含地形，耗时）
python import_geo.py --no-terrain         # 全量重建但不重算地形
```
