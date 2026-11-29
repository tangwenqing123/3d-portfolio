#!/usr/bin/env python3
"""download_osm.py — 城市漫游数据管线第 1 段：Overpass 下载 → 解析 → 投影 → city.json

用法：
  python -I scripts/download_osm.py            # 全流程：下载 osm_raw.json + 生成 city.json + 自检报告
  python -I scripts/download_osm.py --check    # 仅校验已有 city.json（Task 6 复跑）
  python -I scripts/download_osm.py --selftest # 高度解析白名单样例断言
  python -I scripts/download_osm.py --bbox s,w,n,e  # 覆盖默认 bbox
"""
import argparse
import json
import math
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ENDPOINT = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
BBOX = (31.2280, 121.4800, 31.2440, 121.5080)  # (s, w, n, e) — 设计文档 §5 实测基线
MAX_TRIES = 3
HTTP_TIMEOUT = 180
M_PER_DEG_LAT = 110540.0
M_PER_DEG_LON_EQ = 111320.0
ROAD_CLASSES = ("trunk", "primary", "secondary", "tertiary", "residential")
MIN_BUILDINGS = 1000          # V1 门禁（首次构建）
MIN_COVERAGE = 0.35           # tag+levels 高度覆盖率门禁
MIN_WATER_AREA_M2 = 500.0     # 过滤数据噪声
MIN_GREEN_AREA_M2 = 30.0      # 绿地碎片过滤
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ZCodePortfolio/1.0"}
_NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")


def force_utf8_stdio():
    """Windows 控制台默认 GBK：中文/特殊字符输出必须强制 UTF-8。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def project(lat, lon, origin_lat, origin_lon):
    """等距圆柱局部米制投影（Global Constraints 公式），保留 3 位小数。"""
    x = (lon - origin_lon) * M_PER_DEG_LON_EQ * math.cos(math.radians(origin_lat))
    y = (lat - origin_lat) * M_PER_DEG_LAT
    return [round(x, 3), round(y, 3)]


def shoelace_area(ring):
    """投影后坐标的多边形面积（m²，取绝对值）。"""
    n = len(ring)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def polyline_length(points):
    total = 0.0
    for a, b in zip(points, points[1:]):
        total += math.hypot(b[0] - a[0], b[1] - a[1])
    return total


# ---------------------------------------------------------------------------
# 高度解析白名单（Step A2）
# ---------------------------------------------------------------------------
def parse_height(value):
    """height 标签 → 米。白名单：45 / "45.5 m" / "45米"；拒绝 <=0、>1000、多值/非数值。"""
    if value is None:
        return None
    s = str(value).strip().lower()
    if ";" in s or "," in s:
        return None
    s = s.replace("meters", "").replace("meter", "").replace("米", "").replace("m", "").strip()
    if not _NUM_RE.match(s):
        return None
    v = float(s)
    return v if 0.0 < v <= 1000.0 else None


def parse_levels(value):
    """building:levels → 层数。接受整数/浮点 ∈ (0, 200]；其余拒绝。"""
    if value is None:
        return None
    s = str(value).strip().lower()
    if ";" in s or "," in s:
        return None
    if not _NUM_RE.match(s):
        return None
    v = float(s)
    return v if 0.0 < v <= 200.0 else None


# ---------------------------------------------------------------------------
# 校验器（Step A1）—— 同时是本脚本与 Task 6 复跑的测试
# ---------------------------------------------------------------------------
def check(path):
    """校验 city.json：schema / 门禁 / 几何健全性。返回 (ok, errors, report_dict)。"""
    errors = []
    if not os.path.exists(path):
        return False, [f"city.json 不存在: {path}"], {}

    with open(path, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            return False, [f"JSON 解析失败: {e}"], {}

    for key in ("meta", "buildings", "roads", "water", "greenAreas", "trees", "busStops", "signals"):
        if key not in data:
            errors.append(f"缺少顶层键: {key}")
    if errors:
        return False, errors, {}

    buildings, roads, water = data["buildings"], data["roads"], data["water"]
    green_areas, trees, bus_stops, signals = data["greenAreas"], data["trees"], data["busStops"], data["signals"]
    counts = data["meta"].get("counts", {})

    if len(buildings) < MIN_BUILDINGS:
        errors.append(f"建筑数 {len(buildings)} < 门禁 {MIN_BUILDINGS}")

    tagged = sum(1 for b in buildings if b.get("heightSrc") in ("tag", "levels"))
    coverage = tagged / len(buildings) if buildings else 0.0
    if coverage < MIN_COVERAGE:
        errors.append(f"高度覆盖率 {coverage:.1%} < 门禁 {MIN_COVERAGE:.0%}")

    seen_ids = set()
    for b in buildings:
        fp = b.get("footprint") or []
        if len(fp) < 3:
            errors.append(f"建筑 {b.get('id')} footprint 点数 <3")
            continue
        if not (0.0 < b.get("areaM2", 0.0)):
            errors.append(f"建筑 {b.get('id')} areaM2 无效")
        h = b.get("heightM", 0.0)
        if not (0.0 < h <= 1000.0):
            errors.append(f"建筑 {b.get('id')} heightM 越界: {h}")
        if b.get("heightSrc") not in ("tag", "levels", "est"):
            errors.append(f"建筑 {b.get('id')} heightSrc 非法: {b.get('heightSrc')}")
        if b.get("id") in seen_ids:
            errors.append(f"建筑 id 重复: {b.get('id')}")
        seen_ids.add(b.get("id"))

    for r in roads:
        if r.get("class") not in ROAD_CLASSES:
            errors.append(f"道路 {r.get('id')} class 非法: {r.get('class')}")
        if len(r.get("points") or []) < 2:
            errors.append(f"道路 {r.get('id')} 折线点数 <2")
        if r.get("tunnel"):
            errors.append(f"道路 {r.get('id')} 为隧道（tunnel），不得作为地面道路渲染（评审 I-2）")

    water_area = sum(shoelace_area(w.get("outer") or []) for w in water)
    if water_area <= 0:
        errors.append("水系面积 <= 0（黄浦江缺失？）")

    green_area = sum(shoelace_area(g.get("outer") or []) for g in green_areas)
    if green_area <= 0:
        errors.append("绿地面积 <= 0（公园缺失？）")

    if counts.get("buildings") != len(buildings):
        errors.append("meta.counts.buildings 与实际不符")

    report = {
        "buildings": len(buildings),
        "coverage": coverage,
        "roads": len(roads),
        "water": len(water),
        "waterAreaM2": water_area,
        "greenAreas": len(green_areas),
        "greenAreaM2": green_area,
        "trees": len(trees),
        "busStops": len(bus_stops),
        "signals": len(signals),
    }
    return not errors, errors, report


def print_report(report, errors):
    print("== 自检报告 ==")
    print(f"建筑数:      {report.get('buildings')}")
    print(f"高度覆盖率:  {report.get('coverage', 0):.1%} (tag+levels)")
    print(f"道路条数:    {report.get('roads')}")
    print(f"水面多边形:  {report.get('water')}  面积 {report.get('waterAreaM2', 0)/1e6:.2f} km2")
    print(f"绿地多边形:  {report.get('greenAreas')}  面积 {report.get('greenAreaM2', 0)/1e4:.1f} 万m2")
    print(f"行道树点位:  {report.get('trees')}  公交站: {report.get('busStops')}  信号灯: {report.get('signals')}")
    if report.get("trees", 0) == 0:
        print("警告: OSM 无树点，页面将沿次干道程序化补植（README 注明）")
    if errors:
        print(f"校验失败 {len(errors)} 项:")
        for e in errors[:20]:
            print(f"  - {e}")
    else:
        print("校验: PASS")


# ---------------------------------------------------------------------------
# 主流程（Step A3）
# ---------------------------------------------------------------------------
def fetch_overpass(ql):
    """带重试退避的 Overpass 查询；返回响应字节。失败抛 RuntimeError。"""
    payload = urllib.parse.urlencode({"data": ql}).encode("utf-8")
    delays = (5, 15, 30)
    last_err = None
    for attempt in range(MAX_TRIES):
        if attempt:
            time.sleep(delays[min(attempt - 1, len(delays) - 1)])
        try:
            req = urllib.request.Request(ENDPOINT, data=payload, headers=UA)
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                return resp.read()
        except Exception as e:  # 网络/HTTP 错误统一重试
            last_err = e
            print(f"[retry] Overpass 第 {attempt + 1}/{MAX_TRIES} 次失败: {e}")
    raise RuntimeError(f"Overpass 查询失败（已重试 {MAX_TRIES} 次）: {last_err}")


def stitch_segments(segs, tol=1e-6):
    """端点匹配拼接折段为闭合环；无法闭合的链丢弃。输入/输出均为投影点列。"""

    def near(p, q):
        return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol

    segs = [list(s) for s in segs]
    rings = []
    while segs:
        chain = segs.pop()
        extended = True
        while extended:
            extended = False
            for i, seg in enumerate(segs):
                if near(chain[-1], seg[0]):
                    chain.extend(seg[1:])
                elif near(chain[-1], seg[-1]):
                    chain.extend(list(reversed(seg))[1:])
                elif near(chain[0], seg[-1]):
                    chain = seg[:-1] + chain
                elif near(chain[0], seg[0]):
                    chain = list(reversed(seg))[:-1] + chain
                else:
                    continue
                segs.pop(i)
                extended = True
                break
        if len(chain) >= 4 and near(chain[0], chain[-1]):
            rings.append(chain[:-1])
    return rings


def build_city_model(raw, bbox):
    """Overpass `out geom` 响应 → city.json 模型（投影到局部米制）。"""
    s, w, n, e = bbox
    origin_lat, origin_lon = (s + n) / 2.0, (w + e) / 2.0
    root = json.loads(raw)
    elements = root.get("elements", [])

    def way_points(geometry):
        return [project(g["lat"], g["lon"], origin_lat, origin_lon)
                for g in geometry if g.get("lat") is not None and g.get("lon") is not None]

    buildings, roads, water_rings = [], [], []
    green_rings, trees, bus_stops, signals = [], [], [], []

    for el in elements:
        if el.get("type") not in ("way", "relation", "node"):
            continue
        tags = el.get("tags") or {}

        if el["type"] == "way" and "building" in tags:
            pts = way_points(el.get("geometry") or [])
            if len(pts) >= 4:
                ring = pts[:-1] if pts[0] == pts[-1] else pts
                if len(ring) >= 3:
                    buildings.append({
                        "id": el["id"],
                        "name": tags.get("name"),
                        "heightM": None,
                        "heightSrc": None,
                        "areaM2": round(shoelace_area(ring), 2),
                        "levels": parse_levels(tags.get("building:levels")),
                        "footprint": ring,
                        "_h": parse_height(tags.get("height") or tags.get("building:height")),
                    })

        elif el["type"] == "way" and tags.get("highway") in ROAD_CLASSES:
            if tags.get("tunnel") not in (None, "no", "false"):
                continue                      # 隧道不渲染：路面沉江底、路灯立江面（评审 I-2）
            pts = way_points(el.get("geometry") or [])
            if len(pts) >= 2:
                roads.append({"id": el["id"], "class": tags["highway"], "points": pts})

        elif el["type"] == "way" and tags.get("natural") == "water":
            pts = way_points(el.get("geometry") or [])
            if len(pts) >= 4 and pts[0] == pts[-1]:
                water_rings.append({"id": el["id"], "outer": pts[:-1]})

        elif el["type"] == "relation" and tags.get("natural") == "water":
            segs, closed = [], []
            for m in el.get("members") or []:
                if m.get("type") == "way" and m.get("role") == "outer" and m.get("geometry"):
                    pts = way_points(m["geometry"])
                    if len(pts) >= 2:
                        if pts[0] == pts[-1]:
                            closed.append(pts[:-1])
                        else:
                            segs.append(pts)
            for ring in closed + stitch_segments(segs):
                if len(ring) >= 3:
                    water_rings.append({"id": el["id"], "outer": ring})

        elif el["type"] == "way" and (tags.get("leisure") in ("park", "garden")
                                      or tags.get("landuse") in ("grass", "forest")
                                      or tags.get("natural") == "wood"):
            cls = tags.get("leisure") or tags.get("landuse") or "forest"
            pts = way_points(el.get("geometry") or [])
            if len(pts) >= 4 and pts[0] == pts[-1]:
                green_rings.append({"id": el["id"], "class": cls, "outer": pts[:-1]})

        elif el["type"] == "relation" and (tags.get("leisure") in ("park", "garden") or tags.get("natural") == "wood"):
            cls = tags.get("leisure") or "forest"
            segs, closed = [], []
            for m in el.get("members") or []:
                if m.get("type") == "way" and m.get("role") == "outer" and m.get("geometry"):
                    pts = way_points(m["geometry"])
                    if len(pts) >= 2:
                        if pts[0] == pts[-1]:
                            closed.append(pts[:-1])
                        else:
                            segs.append(pts)
            for ring in closed + stitch_segments(segs):
                if len(ring) >= 3:
                    green_rings.append({"id": el["id"], "class": cls, "outer": ring})

        elif el["type"] == "node":
            ntags = tags
            if ntags.get("natural") == "tree":
                p = project(el["lat"], el["lon"], origin_lat, origin_lon)
                trees.append({"x": p[0], "y": p[1]})
            elif ntags.get("highway") == "bus_stop":
                p = project(el["lat"], el["lon"], origin_lat, origin_lon)
                bus_stops.append({"x": p[0], "y": p[1], "name": ntags.get("name")})
            elif ntags.get("highway") == "traffic_signals":
                p = project(el["lat"], el["lon"], origin_lat, origin_lon)
                signals.append({"x": p[0], "y": p[1]})

    # 高度三级规则：tag → levels×3 → 中位数兜底（噪声 ±15% 在 Blender 侧施加）
    known = []
    for b in buildings:
        h = b.pop("_h")
        if h is not None:
            b["heightM"], b["heightSrc"] = h, "tag"
            known.append(h)
        elif b["levels"] is not None:
            b["heightM"], b["heightSrc"] = round(b["levels"] * 3.0, 2), "levels"
            known.append(b["heightM"])
    median = sorted(known)[len(known) // 2] if known else 12.0
    est_count = 0
    for b in buildings:
        if b["heightSrc"] is None:
            b["heightM"], b["heightSrc"] = median, "est"
            est_count += 1

    water = [w for w in water_rings if shoelace_area(w["outer"]) > MIN_WATER_AREA_M2]
    green = [g for g in green_rings if shoelace_area(g["outer"]) > MIN_GREEN_AREA_M2]
    road_len_m = sum(polyline_length(r["points"]) for r in roads)

    model = {
        "meta": {
            "source": "overpass",
            "endpoint": ENDPOINT,
            "bbox": [s, w, n, e],
            "originLat": round(origin_lat, 6),
            "originLon": round(origin_lon, 6),
            "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "counts": {"buildings": len(buildings), "roads": len(roads), "water": len(water),
                       "greenAreas": len(green), "trees": len(trees),
                       "busStops": len(bus_stops), "signals": len(signals)},
            "roadLengthM": round(road_len_m, 1),
            "estBuildings": est_count,
        },
        "buildings": buildings,
        "roads": roads,
        "water": water,
        "greenAreas": green,
        "trees": trees,
        "busStops": bus_stops,
        "signals": signals,
    }
    return model


def atomic_write_bytes(path, payload):
    """临时文件 + os.replace 原子落盘；失败不产生半截文件。"""
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def main_download(bbox, data_dir):
    s, w, n, e = bbox
    ql = (
        "[out:json][timeout:120];("
        f'way["building"]({s},{w},{n},{e});'
        f'relation["building"]({s},{w},{n},{e});'
        f'way["highway"~"^(trunk|primary|secondary|tertiary|residential)$"]["tunnel"!~"yes"]({s},{w},{n},{e});'
        f'way["natural"="water"]({s},{w},{n},{e});'
        f'relation["natural"="water"]({s},{w},{n},{e});'
        f'way["leisure"~"^(park|garden)$"]({s},{w},{n},{e});'
        f'relation["leisure"~"^(park|garden)$"]({s},{w},{n},{e});'
        f'way["landuse"~"^(grass|forest)$"]({s},{w},{n},{e});'
        f'way["natural"="wood"]({s},{w},{n},{e});'
        f'relation["natural"="wood"]({s},{w},{n},{e});'
        f'node["natural"="tree"]({s},{w},{n},{e});'
        f'node["highway"="bus_stop"]({s},{w},{n},{e});'
        f'node["highway"="traffic_signals"]({s},{w},{n},{e});'
        ");out geom;"
    )
    city_json = os.path.join(data_dir, "city.json")
    raw_path = os.path.join(data_dir, "osm_raw.json")

    raw = fetch_overpass(ql)
    print(f"[dl] Overpass 响应 {len(raw)/1e6:.1f} MB")
    atomic_write_bytes(raw_path, raw)

    model = build_city_model(raw, bbox)
    payload = json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    atomic_write_bytes(city_json, payload)
    print(f"[dl] city.json {len(payload)/1e6:.1f} MB")

    ok, errors, report = check(city_json)
    report["roads"] = report.get("roads")
    extra = model["meta"]
    print(f"[dl] 道路总长 {extra['roadLengthM']/1000:.1f} km")
    print_report(report, errors)
    sys.exit(0 if ok else 1)


def main():
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="OSM → city.json 数据管线")
    ap.add_argument("--check", action="store_true", help="仅校验已有 city.json")
    ap.add_argument("--selftest", action="store_true", help="高度解析样例断言")
    ap.add_argument("--bbox", type=str, default=None, help="s,w,n,e 覆盖默认值")
    ap.add_argument("--data-dir", type=str,
                    default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "data"))
    args = ap.parse_args()

    city_json = os.path.join(args.data_dir, "city.json")

    if args.check:
        ok, errors, report = check(city_json)
        print_report(report, errors)
        sys.exit(0 if ok else 1)

    if args.selftest:
        # Step A2 样例断言
        cases_h = [("45", 45.0), ("45.5 m", 45.5), ("45米", 45.0), ("15.5m", 15.5),
                   ("0", None), ("-3", None), ("1200", None), ("3;4", None), ("high", None)]
        for raw, want in cases_h:
            got = parse_height(raw)
            assert got == want, f"parse_height({raw!r}) = {got!r}, 期望 {want!r}"
        cases_l = [("12", 12.0), ("12.5", 12.5), ("0", None), ("250", None), ("ground", None), ("3;4", None)]
        for raw, want in cases_l:
            got = parse_levels(raw)
            assert got == want, f"parse_levels({raw!r}) = {got!r}, 期望 {want!r}"

        # 评审 I-2 回归锁：隧道不得进入城市模型（否则路面沉江底、路灯立江面）
        raw = json.dumps({"elements": [
            {"type": "way", "id": 1, "tags": {"highway": "primary", "tunnel": "yes"},
             "geometry": [{"lat": 31.230, "lon": 121.490}, {"lat": 31.2305, "lon": 121.4905}]},
            {"type": "way", "id": 2, "tags": {"highway": "primary"},
             "geometry": [{"lat": 31.231, "lon": 121.490}, {"lat": 31.2315, "lon": 121.4905}]},
        ]}).encode()
        model = build_city_model(raw, BBOX)
        ids = [r["id"] for r in model["roads"]]
        assert ids == [2], f"隧道未过滤: roads={ids}"

        # V2 数据四类合成样例（Task V2-0）
        raw2 = json.dumps({"elements": [
            {"type": "way", "id": 10, "tags": {"leisure": "park"},
             "geometry": [{"lat": 31.232, "lon": 121.492}, {"lat": 31.232, "lon": 121.493},
                          {"lat": 31.2325, "lon": 121.493}, {"lat": 31.2325, "lon": 121.492},
                          {"lat": 31.232, "lon": 121.492}]},
            {"type": "node", "id": 11, "lat": 31.233, "lon": 121.491, "tags": {"natural": "tree"}},
            {"type": "node", "id": 12, "lat": 31.234, "lon": 121.491, "tags": {"highway": "bus_stop", "name": "测试站"}},
            {"type": "node", "id": 13, "lat": 31.235, "lon": 121.491, "tags": {"highway": "traffic_signals"}},
        ]}).encode()
        m2 = build_city_model(raw2, BBOX)
        assert len(m2["greenAreas"]) == 1 and m2["greenAreas"][0]["class"] == "park", f"公园未解析: {m2['greenAreas']}"
        assert len(m2["trees"]) == 1 and abs(m2["trees"][0]["y"]) > 0, f"树未解析: {m2['trees']}"
        assert len(m2["busStops"]) == 1 and m2["busStops"][0]["name"] == "测试站", f"公交站未解析: {m2['busStops']}"
        assert len(m2["signals"]) == 1, f"信号灯未解析: {m2['signals']}"

        print("selftest: PASS")
        sys.exit(0)

    bbox = BBOX
    if args.bbox:
        parts = [float(p) for p in args.bbox.split(",")]
        assert len(parts) == 4, "--bbox 需 s,w,n,e 四值"
        bbox = tuple(parts)

    os.makedirs(args.data_dir, exist_ok=True)
    main_download(bbox, args.data_dir)


if __name__ == "__main__":
    main()
