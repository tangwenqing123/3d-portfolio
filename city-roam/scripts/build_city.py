#!/usr/bin/env python3
"""build_city.py — 城市漫游数据管线第 2 段：Blender headless 读 city.json → city.glb + city_meta.json

用法（建模必须在 Blender 内运行）：
  "D:/04_工具/Blender/5.0.0/blender.exe" -b -P scripts/build_city.py -- \
      --in assets/data/city.json --out assets/city.glb --meta assets/city_meta.json
  "D:/04_工具/Blender/5.0.0/blender.exe" -b -P scripts/build_city.py -- --check
"""
import argparse
import hashlib
import json
import math
import os
import struct
import sys
from datetime import datetime, timezone

NOISE_AMP = 0.15          # levels/est 来源建筑的 ±15% 噪声（tag 来源不动）
GLASS_AREA_M2 = 2000.0    # 占地 >2000m² → 玻璃
ROAD_WIDTH = {"trunk": 12.0, "primary": 10.0, "secondary": 8.0, "tertiary": 6.0}
RENDER_ROADS = ("trunk", "primary", "secondary", "tertiary")
LAMP_CLASSES = ("trunk", "primary", "secondary")
LAMP_SPACING = 30.0
MATERIALS = ("glass", "concrete", "road", "water", "pole", "lamphead", "ground", "grass", "roofcap")


# ---------------------------------------------------------------------------
# 纯函数：侧壁 UV（窗距 3m；闭合面接缝取周长值；极小楼 clamp 每向 ≥1 窗）
# ---------------------------------------------------------------------------
def face_side_uv(ring_id, z, cum, n, h, closing_zero_corner):
    """单 loop 的侧壁 UV。closing_zero_corner: 该 loop 属于闭合面且 ring_id==0。"""
    per = cum[n]
    u = cum[n] if (closing_zero_corner and ring_id == 0) else cum[ring_id]
    # 每向窗数 clamp ≥1（plan Review Focus #2）：周长/高不足 3m 时整面归一为一窗
    u_out = (u / 3.0) if per >= 3.0 else (u / per)
    v_out = (z / 3.0) if h >= 3.0 else (z / h)
    return (u_out, v_out)
MAX_TRIS = 3_000_000
MAX_GLB_MB = 20.0
LAMP_POLE_R, LAMP_POLE_H, LAMP_HEAD_R = 0.12, 6.0, 0.35


def force_utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def id_noise01(osm_id):
    """确定性 [0,1) 噪声：按建筑 id 种子（替代 mathutils.noise.simplex，后者在 Blender API 中不存在）。"""
    h = int(hashlib.md5(str(osm_id).encode("utf-8")).hexdigest()[:8], 16)
    return h / 0xFFFFFFFF


def final_height(b):
    """tag 来源原值不动；levels/est 施 ±15% 确定性噪声（设计文档 §5 诚实性规则）。"""
    h = b["heightM"]
    if b["heightSrc"] == "tag":
        return h
    sign = id_noise01(b["id"]) * 2.0 - 1.0
    return h * (1.0 + NOISE_AMP * sign)


# ---------------------------------------------------------------------------
# 2D 几何：耳裁剪三角化（对非凸轮廓稳健；退化时扇形兜底保证 tris>0）
# ---------------------------------------------------------------------------
def signed_area2(pts):
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def triangulate(pts2d):
    """简单多边形（不含重复首点）→ 索引三角形列表（输入自动归一为逆时针）。"""
    pts = list(pts2d)
    if signed_area2(pts) < 0:
        pts.reverse()
    n = len(pts)
    if n < 3:
        return []
    idx = list(range(n))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1
        ear_found = False
        m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[(k - 1) % m], idx[k % m], idx[(k + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if cross <= 1e-12:
                continue
            bad = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                p = pts[j]
                d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
                d2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
                d3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
                if d1 >= -1e-12 and d2 >= -1e-12 and d3 >= -1e-12:
                    bad = True
                    break
            if not bad:
                tris.append((i0, i1, i2))
                idx.pop(k)
                ear_found = True
                break
        if not ear_found:
            break
    if len(idx) >= 3:  # 退化兜底：扇形
        for k in range(1, len(idx) - 1):
            tris.append((idx[0], idx[k], idx[k + 1]))
    return tris


# ---------------------------------------------------------------------------
# glb --check（stdlib，无 bpy 依赖）
# ---------------------------------------------------------------------------
def read_glb_json(path):
    with open(path, "rb") as f:
        magic, _version, _length = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError("不是 glTF 文件")
        clen, ctype = struct.unpack("<I4s", f.read(8))
        if ctype != b"JSON":
            raise ValueError("chunk0 非 JSON")
        return json.loads(f.read(clen).decode("utf-8"))


def node_tri_counts(gltf):
    """node name → 三角形数（仅含 mesh 节点）。"""
    acc = gltf.get("accessors", [])
    mesh_tris = []
    for mesh in gltf.get("meshes", []):
        t = 0
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                t += acc[prim["indices"]]["count"] // 3
            else:
                t += acc[prim["attributes"]["POSITION"]]["count"] // 3
        mesh_tris.append(t)
    out = {}
    for node in gltf.get("nodes", []):
        if "mesh" in node:
            out[node.get("name", "")] = out.get(node.get("name", ""), 0) + mesh_tris[node["mesh"]]
    return out


def check(glb_path, meta_path, city_path):
    errors = []
    report = {}
    if not os.path.exists(glb_path):
        return False, [f"city.glb 不存在: {glb_path}"], report

    try:
        gltf = read_glb_json(glb_path)
    except Exception as e:
        return False, [f"glb 解析失败: {e}"], report

    size_mb = os.path.getsize(glb_path) / 1e6
    tri_by_node = node_tri_counts(gltf)
    bld = {k: v for k, v in tri_by_node.items() if k.startswith("bld_")}
    lamps = sum(1 for k in tri_by_node if k.startswith("lamp"))

    meta = None
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        meta_keys = set(meta.get("buildings", {}).keys())
        if meta_keys != set(bld):
            diff = list(set(bld) ^ meta_keys)[:5]
            errors.append(f"glb bld_ 键集({len(bld)}) 与 meta 键集({len(meta_keys)}) 不一致，样例: {diff}")
    else:
        errors.append(f"city_meta.json 不存在: {meta_path}")

    zero = [k for k, v in bld.items() if v <= 0]
    if zero:
        errors.append(f"{len(zero)} 栋建筑三角形数=0（非凸挤出失败），样例: {zero[:5]}")

    mats = {m.get("name") for m in gltf.get("materials", [])}
    missing = set(MATERIALS) - mats
    if missing:
        errors.append(f"缺材质: {sorted(missing)}")

    total = sum(tri_by_node.values())
    if total > MAX_TRIS:
        errors.append(f"三角形 {total} > 预算 {MAX_TRIS}")
    if size_mb > MAX_GLB_MB:
        errors.append(f"glb {size_mb:.1f}MB > 预算 {MAX_GLB_MB}MB")

    report.update({
        "meshNodes": len(tri_by_node),
        "buildings": len(bld),
        "lamps": lamps,
        "totalTris": total,
        "materials": sorted(m for m in mats if m),
        "sizeMB": round(size_mb, 2),
    })

    if city_path and os.path.exists(city_path):
        with open(city_path, encoding="utf-8") as f:
            model = json.load(f)
        if model.get("buildings"):
            top = max(model["buildings"], key=lambda b: len(b["footprint"]))
            report["maxFootprintId"] = top["id"]
            report["maxFootprintVerts"] = len(top["footprint"])
    return not errors, errors, report


def print_check_report(report, errors):
    print("== glb 校验报告 ==")
    print(f"网格节点:    {report.get('meshNodes')}")
    print(f"建筑节点:    {report.get('buildings')}")
    print(f"路灯节点:    {report.get('lamps')}")
    print(f"三角形合计:  {report.get('totalTris')}")
    print(f"材质:        {report.get('materials')}")
    print(f"文件体积:    {report.get('sizeMB')} MB")
    if "maxFootprintId" in report:
        print(f"最复杂轮廓:  bld_{report['maxFootprintId']}（{report['maxFootprintVerts']} 顶点，Task 6 目视对象）")
    if errors:
        print(f"校验失败 {len(errors)} 项:")
        for e in errors:
            print(f"  - {e}")
    else:
        print("校验: PASS")


# ---------------------------------------------------------------------------
# Blender 建模（bpy 在 run_build 内导入；--check 无需 Blender）
# ---------------------------------------------------------------------------
def make_mat(bpy, name, color, metallic, roughness, alpha=1.0, emission=None, emis_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    if emission:
        for iname in ("Emission Color", "Emission"):
            if iname in bsdf.inputs:
                bsdf.inputs[iname].default_value = (*emission, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emis_strength
    return mat


def mesh_from_tris(bpy, name, verts, tris):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], tris)
    me.validate()
    me.update()
    return me


def link_obj(bpy, name, me, mat, location=(0.0, 0.0, 0.0)):
    ob = bpy.data.objects.new(name, me)
    ob.location = location
    if mat:
        me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_building_meshes(bpy, model, mats):
    """每建筑：Blender 原生 Z-up——底环 z=0、顶环 z=h + 耳裁剪顶盖 + 侧壁。
    材质分组：侧壁 group0（glass/concrete，窗格贴图载体）、顶/底盖 group1（roofcap 素色）。
    UV：窗距 3m——侧面沿周长/高度立方投影，顶盖平面投影。"""
    meta = {"buildings": {}}
    tris_total = 0
    for b in model["buildings"]:
        ring = [(p[0], p[1]) for p in b["footprint"]]   # 城市坐标 (x=东, y=北) → Blender (X, Y)
        h = final_height(b)
        n = len(ring)
        caps = triangulate(ring)
        verts = [(x, y, 0.0) for (x, y) in ring] + [(x, y, h) for (x, y) in ring]
        tris = []
        for (i, j, k) in caps:                       # 顶盖（法线 +Z）
            tris.append((n + i, n + j, n + k))
        for (i, j, k) in caps:                       # 底盖（反转，法线 -Z）
            tris.append((i, k, j))
        for i in range(n):                           # 侧壁
            j = (i + 1) % n
            tris.append((i, j, n + j))
            tris.append((i, n + j, n + i))
        name = f"bld_{b['id']}"
        me = mesh_from_tris(bpy, name, verts, tris)

        # 材质分组：faces 顺序 = 顶盖 + 底盖（2*len(caps) 个）在前，侧壁在后
        n_cap_faces = 2 * len(caps)
        me.materials.append(mats["glass" if b["areaM2"] > GLASS_AREA_M2 else "concrete"])  # 0 侧壁
        me.materials.append(mats["roofcap"])                                                # 1 顶/底盖
        for pi, poly in enumerate(me.polygons):
            poly.material_index = 1 if pi < n_cap_faces else 0

        # UV（窗距 3m）：顶/底盖平面投影；侧面走 face_side_uv（闭合面接缝/clamp 修复）
        uv = me.uv_layers.new(name="UVMap")
        cum = [0.0]
        for i in range(1, n):
            cum.append(cum[-1] + math.dist(ring[i], ring[i - 1]))
        cum.append(cum[-1] + math.dist(ring[0], ring[n - 1]))   # ring[0] 闭合处 = cum[n]
        for pi, poly in enumerate(me.polygons):
            is_cap = pi < n_cap_faces
            ring_ids = [me.loops[li].vertex_index % n for li in poly.loop_indices]
            closing = (0 in ring_ids) and ((n - 1) in ring_ids)
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                x, y, z = verts[vi]
                if is_cap:
                    uv.data[li].uv = (x / 3.0, y / 3.0)
                else:
                    ri = vi % n
                    uv.data[li].uv = face_side_uv(ri, z, cum, n, h, closing and ri == 0)

        link_obj(bpy, name, me, None)
        meta["buildings"][name] = {
            "name": b.get("name"),
            "finalHeightM": round(h, 2),
            "heightSrc": b["heightSrc"],
            "areaM2": b["areaM2"],
            "levels": b.get("levels"),
            "osmId": b["id"],
        }
        tris_total += len(tris)
    return meta, tris_total


def build_roads(bpy, model, mats):
    """折线 → 条带 mesh（XY 平面，z=0.05；逐段法线偏移，无斜接），合并为单一节点。"""
    verts, tris, base = [], [], 0
    z = 0.05    # 与水面(0.15)保持 0.1m 间距：远距离深度缓冲精度下不与水面 z-fighting
    for r in model["roads"]:
        cls = r["class"]
        if cls not in RENDER_ROADS:
            continue
        hw = ROAD_WIDTH[cls] / 2.0
        pts = [(p[0], p[1]) for p in r["points"]]
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            dx, dy = x2 - x1, y2 - y1
            L = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / L * hw, dx / L * hw
            verts.extend([(x1 + nx, y1 + ny, z), (x1 - nx, y1 - ny, z),
                          (x2 + nx, y2 + ny, z), (x2 - nx, y2 - ny, z)])
            a, b_, c, d = base, base + 1, base + 2, base + 3
            tris.extend([(a, d, c), (a, b_, d)])   # +Z 朝上
            base += 4
    me = mesh_from_tris(bpy, "roads", verts, tris)
    link_obj(bpy, "roads", me, mats["road"])
    return len(tris)


def build_water(bpy, model, mats):
    """水面：n-gon 交给 Blender 原生三角化（bmesh.ops.triangulate）。
    自研耳裁剪在巨环+大量近共线河岸点上会停滞并触发扇形兜底，产生越界碎片（评审后修复轮发现）。"""
    import bmesh
    verts, faces, base = [], [], 0
    z = 0.15    # 与路面(0.05)保持 0.1m 间距：桥面过江段在水面之下不透出
    for w in model["water"]:
        ring = [(p[0], p[1]) for p in w["outer"]]
        n = len(ring)
        if n < 3:
            continue
        for (x, y) in ring:
            verts.append((x, y, z))
        faces.append(list(range(base, base + n)))
        base += n
    me = bpy.data.meshes.new("water")
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.update()
    link_obj(bpy, "water", me, mats["water"])
    return len(me.polygons)


def build_green(bpy, model, mats):
    """绿地：n-gon 交 Blender 原生三角化（水面同款工艺，Review Focus #1），z=0.03 低于道路。"""
    import bmesh
    verts, faces, base = [], [], 0
    z = 0.03
    for g in model["greenAreas"]:
        ring = [(p[0], p[1]) for p in g["outer"]]
        n = len(ring)
        if n < 3:
            continue
        for (x, y) in ring:
            verts.append((x, y, z))
        faces.append(list(range(base, base + n)))
        base += n
    me = bpy.data.meshes.new("green")
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.update()
    link_obj(bpy, "green", me, mats["grass"])
    return len(me.polygons)


def build_ground(bpy, model, mats):
    s, w, n, e = model["meta"]["bbox"]
    lat0 = (s + n) / 2.0
    # X 轴=东西（Δlon），Y 轴=南北（Δlat），各留 15% 余量；Z=0 水平面
    W = (e - w) * 111320.0 * math.cos(math.radians(lat0)) * 1.15   # X 跨度
    D = (n - s) * 110540.0 * 1.15                                   # Y 跨度
    verts = [(-W / 2, -D / 2, 0), (-W / 2, D / 2, 0), (W / 2, D / 2, 0), (W / 2, -D / 2, 0)]
    me = mesh_from_tris(bpy, "ground", verts, [(0, 2, 1), (0, 3, 2)])   # +Z 朝上
    link_obj(bpy, "ground", me, mats["ground"])
    return 2


def build_lamps(bpy, model, mats):
    """主干道每 30m 一盏：灯杆圆柱(h6, r0.12) + 灯头球(r0.35, y=6)，交替两侧。"""
    import bmesh

    def cyl_mesh(name, r, depth, segments):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments,
                              radius1=r, radius2=r, depth=depth)
        for v in bm.verts:
            v.co.z += depth / 2.0     # 原点移到杆底（Blender Z-up）
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return me

    pole_me = cyl_mesh("pole_mesh", LAMP_POLE_R, LAMP_POLE_H, 8)
    pole_me.materials.append(mats["pole"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=LAMP_HEAD_R)
    head_me = bpy.data.meshes.new("head_mesh")
    bm.to_mesh(head_me)
    bm.free()
    head_me.materials.append(mats["lamphead"])

    count = 0
    for r in model["roads"]:
        if r["class"] not in LAMP_CLASSES:
            continue
        hw = ROAD_WIDTH[r["class"]] / 2.0 + 1.0
        pts = [(p[0], p[1]) for p in r["points"]]
        acc, side = 0.0, 1.0
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            seg = math.hypot(x2 - x1, y2 - y1)
            if seg < 1e-6:
                continue
            dx, dy = (x2 - x1) / seg, (y2 - y1) / seg
            nx, ny = -dy, dx
            # 每段按全局弧长相位取点，保证跨段 30m 均匀
            start_phase = acc % LAMP_SPACING
            t = (LAMP_SPACING - start_phase) if start_phase > 0 else 0.0
            while t <= seg:
                x, y = x1 + dx * t + nx * hw * side, y1 + dy * t + ny * hw * side
                ob = bpy.data.objects.new("lamp", pole_me)
                ob.location = (x, y, 0.0)
                bpy.context.scene.collection.objects.link(ob)
                ob2 = bpy.data.objects.new("lamp", head_me)
                ob2.location = (x, y, LAMP_POLE_H)
                bpy.context.scene.collection.objects.link(ob2)
                count += 1
                side = -side
                t += LAMP_SPACING
            acc += seg
    return count


def run_build(args):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)

    with open(args.in_, encoding="utf-8") as f:
        model = json.load(f)

    mats = {
        "glass": make_mat(bpy, "glass", (0.75, 0.85, 0.95), 0.9, 0.12, alpha=0.78,
                          emission=(1.0, 0.85, 0.55), emis_strength=0.15),
        "concrete": make_mat(bpy, "concrete", (0.72, 0.70, 0.66), 0.0, 0.9),
        "road": make_mat(bpy, "road", (0.20, 0.21, 0.23), 0.0, 1.0),
        "ground": make_mat(bpy, "ground", (0.55, 0.54, 0.52), 0.0, 1.0),   # 评审 I-1：与道路分色
        "water": make_mat(bpy, "water", (0.10, 0.30, 0.45), 0.2, 0.15),
        "grass": make_mat(bpy, "grass", (0.32, 0.52, 0.28), 0.0, 0.95),
        "roofcap": make_mat(bpy, "roofcap", (0.35, 0.35, 0.37), 0.0, 0.9),
        "pole": make_mat(bpy, "pole", (0.15, 0.15, 0.17), 0.0, 0.7),
        "lamphead": make_mat(bpy, "lamphead", (1.0, 0.95, 0.8), 0.0, 0.5,
                             emission=(1.0, 0.9, 0.6), emis_strength=2.0),
    }

    meta, bld_tris = build_building_meshes(bpy, model, mats)
    print(f"[build] 建筑 {len(model['buildings'])} 栋，三角形小计 {bld_tris}")

    road_tris = build_roads(bpy, model, mats)
    water_tris = build_water(bpy, model, mats)
    green_tris = build_green(bpy, model, mats)
    ground_tris = build_ground(bpy, model, mats)
    print(f"[build] 道路 {len(model['roads'])} 条（三角形 {road_tris}）｜水面 {len(model['water'])}（三角形 {water_tris}）｜绿地 {len(model['greenAreas'])}（三角形 {green_tris}）｜地面三角形 {ground_tris}")

    lamp_count = build_lamps(bpy, model, mats)
    print(f"[build] 路灯 {lamp_count} 盏")

    # 取向探针：最高建筑必须 Z 轴最长（Blender Z-up；否则 glTF 导出后城市侧躺）
    tallest = max(model["buildings"], key=final_height)
    ob = bpy.data.objects.get(f"bld_{tallest['id']}")
    dims = tuple(round(d, 1) for d in ob.dimensions) if ob else None
    orient_ok = bool(ob) and ob.dimensions.z > ob.dimensions.x and ob.dimensions.z > ob.dimensions.y
    print(f"[build] 取向探针: 最高建筑 bld_{tallest['id']} 维度(X,Y,Z)={dims} → {'OK' if orient_ok else '错误：高度不在 Z 轴！'}")
    if not orient_ok:
        print("校验失败: 城市取向错误（高度轴不在 Z）")
        sys.exit(1)

    meta["generatedAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(args.meta, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))

    bpy.ops.export_scene.gltf(filepath=args.out, export_format="GLB", export_yup=True)
    print(f"[build] 导出 {args.out}（{os.path.getsize(args.out)/1e6:.2f} MB）+ {args.meta}")

    ok, errors, report = check(args.out, args.meta, args.in_)
    print_check_report(report, errors)
    sys.exit(0 if ok else 1)


def main():
    force_utf8_stdio()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    here = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.normpath(os.path.join(here, "..", "assets"))
    ap = argparse.ArgumentParser(description="city.json → city.glb（Blender headless）")
    ap.add_argument("--in", dest="in_", default=os.path.join(assets, "data", "city.json"))
    ap.add_argument("--out", default=os.path.join(assets, "city.glb"))
    ap.add_argument("--meta", default=os.path.join(assets, "city_meta.json"))
    ap.add_argument("--check", action="store_true", help="仅校验已生成的 glb+meta（无需 Blender 依赖）")
    ap.add_argument("--uvtest", action="store_true", help="侧壁 UV 纯函数回归锁（无需 Blender）")
    args = ap.parse_args(argv)

    if args.uvtest:
        # 终审 Critical#1 回归锁：闭合面接缝 ring[0] 角点必须取周长 cum[n]
        cum = [0.0, 20.0, 40.0, 60.0, 80.0]
        u = face_side_uv(0, 30.0, cum, 4, 30.0, True)[0]
        assert abs(u - 80.0 / 3) < 1e-9, f"闭合角 u={u:.3f}, 期望 {80/3:.3f}"
        u = face_side_uv(3, 30.0, cum, 4, 30.0, True)[0]
        assert abs(u - 60.0 / 3) < 1e-9
        u = face_side_uv(1, 30.0, cum, 4, 30.0, False)[0]
        assert abs(u - 20.0 / 3) < 1e-9
        # Review Focus #2 回归锁：极小楼（周长 1.5m、高 1m）——整环/全高归一为 ≥1 窗
        cum3 = [0.0, 0.5, 1.0, 1.5]
        u_end = face_side_uv(0, 0.5, cum3, 3, 1.0, True)     # 闭合面 ring0 角：u=周长/周长=1
        assert abs(u_end[0] - 1.0) < 1e-9, f"tiny u 端点: {u_end}"
        u_mid = face_side_uv(1, 0.5, cum3, 3, 1.0, False)
        assert 0.0 < u_mid[0] < 1.0, f"tiny u 中段越界: {u_mid}"
        v_top = face_side_uv(1, 1.0, cum3, 3, 1.0, False)    # 楼顶 v=1（全高恰一窗）
        assert abs(v_top[1] - 1.0) < 1e-9, f"tiny v top: {v_top}"
        uv = face_side_uv(1, 2.0, cum, 4, 2.0, False)        # 低楼（h2<3）：楼顶 v=1
        assert abs(uv[1] - 1.0) < 1e-9, f"低楼 v clamp 失效: {uv}"
        print("uvtest: PASS")
        sys.exit(0)

    if args.check:
        ok, errors, report = check(args.out, args.meta, args.in_)
        print_check_report(report, errors)
        sys.exit(0 if ok else 1)

    run_build(args)


if __name__ == "__main__":
    main()
