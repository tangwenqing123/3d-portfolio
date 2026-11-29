#!/usr/bin/env python
"""
机械零件参数化生成器 — 生成 10 个代表性零件 OBJ（对标 ABC 数据集格式）

几何策略（无 CSG 依赖，纯 numpy）:
  revolve   : 2D 闭合轮廓 (r,y) 绕 Y 轴旋转 —— 覆盖垫圈/螺母/螺栓头/法兰/皮带轮/轴/轴承套圈
  ring_gear : 外径随角度变化的环形拉伸 —— 齿轮
  sphere    : UV 球 —— 轴承滚珠
  box       : 盒体 —— L 支架
  elbow_tube: 四分之一环管 + 端环 —— 弯管接头

自检（每个 shell 必须 100% 通过，任一失败即退出非零）:
  1. 无退化三角形           2. 水密: 每条边恰好被 2 个三角形共享
  3. 有向体积 > 0（法线朝外，否则自动翻转）  4. 整件最大边归一化为 1.0

用法: python generate_parts.py [--out ../assets] [--check-only]
"""
import argparse
import json
import math
import pathlib
import sys
from collections import Counter

import numpy as np

# ---------------------------------------------------------------- primitives

def revolve(profile, segments=48):
    """闭合 2D 轮廓 [(r,y)...] 绕 Y 轴旋转成封闭网格。自动按 shoelace 归一化方向。"""
    p = np.asarray(profile, dtype=float)
    x, y = p[:, 0], p[:, 1]
    area = 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]) + 0.5 * (x[-1] * y[0] - x[0] * y[-1])
    if area < 0:
        p = p[::-1]
    n = len(p)
    theta = np.arange(segments) * 2 * math.pi / segments
    ct, st = np.cos(theta), np.sin(theta)
    verts = np.empty((n, segments, 3))
    verts[:, :, 0] = p[:, 0][:, None] * ct[None, :]
    verts[:, :, 1] = p[:, 1][:, None]
    verts[:, :, 2] = p[:, 0][:, None] * st[None, :]
    verts = verts.reshape(-1, 3)
    tris = []
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(segments):
            j2 = (j + 1) % segments
            a = i * segments + j
            b = i * segments + j2
            c = i2 * segments + j2
            d = i2 * segments + j
            tris.append((a, b, c))
            tris.append((a, c, d))
    return verts, tris


def ring_gear(r_out_fn, r_in, height, n_angle):
    """外径随角度变化的环形拉伸（齿轮）。返回单一封闭 shell。"""
    theta = np.arange(n_angle) * 2 * math.pi / n_angle
    r_out = np.array([r_out_fn(t) for t in theta])
    ct, st = np.cos(theta), np.sin(theta)
    v_bo = np.stack([r_out * ct, np.zeros(n_angle), r_out * st], 1)
    v_bi = np.stack([r_in * ct, np.zeros(n_angle), r_in * st], 1)
    v_to = np.stack([r_out * ct, np.full(n_angle, height), r_out * st], 1)
    v_ti = np.stack([r_in * ct, np.full(n_angle, height), r_in * st], 1)
    verts = np.concatenate([v_bo, v_bi, v_to, v_ti])
    n = n_angle
    bo, bi, to, ti = 0, n, 2 * n, 3 * n
    tris = []
    for j in range(n):
        j2 = (j + 1) % n
        tris += [(bo + j, bi + j, bi + j2), (bo + j, bi + j2, bo + j2)]        # bottom (-y)
        tris += [(to + j, to + j2, ti + j2), (to + j, ti + j2, ti + j)]        # top (+y)
        tris += [(bo + j, bo + j2, to + j2), (bo + j, to + j2, to + j)]        # outer wall
        tris += [(bi + j, ti + j, ti + j2), (bi + j, ti + j2, bi + j2)]        # inner wall
    return verts, tris


def sphere(center, r, n_seg=28, n_ring=16):
    """UV 球，封闭 shell。中间环 1..n_ring-1，上下各一个极点顶点。"""
    verts = []
    for i in range(1, n_ring):          # 中间纬环（不含极点重合环）
        phi = math.pi * i / n_ring
        y, rr = r * math.cos(phi), r * math.sin(phi)
        for j in range(n_seg):
            t = 2 * math.pi * j / n_seg
            verts.append((rr * math.cos(t), y, rr * math.sin(t)))
    verts.append((0, r, 0))             # top pole
    verts.append((0, -r, 0))            # bottom pole
    n_mid = n_ring - 1                  # 中间环数量
    top, bot = n_mid * n_seg, n_mid * n_seg + 1
    tris = []
    for j in range(n_seg):              # 顶极点扇面 -> 环 0 (phi=π/n_ring)
        j2 = (j + 1) % n_seg
        tris += [(top, j, j2)]
    for i in range(n_mid - 1):          # 中间环之间的四边形
        for j in range(n_seg):
            j2 = (j + 1) % n_seg
            a, b = i * n_seg + j, i * n_seg + j2
            c, d = (i + 1) * n_seg + j, (i + 1) * n_seg + j2
            tris += [(a, b, d), (a, d, c)]
    last0 = (n_mid - 1) * n_seg         # 最下面一个中间环
    for j in range(n_seg):              # 底极点扇面
        j2 = (j + 1) % n_seg
        tris += [(bot, last0 + j2, last0 + j)]
    return np.asarray(verts) + np.asarray(center), tris


def box(pmin, pmax):
    """轴对齐盒体，封闭 shell。"""
    x0, y0, z0 = pmin
    x1, y1, z1 = pmax
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    tris = []
    for a, b, c, d in quads:
        tris += [(a, b, c), (a, c, d)]
    return np.asarray(v, dtype=float), tris


def elbow_tube(r_out, r_in, bend_r, n_phi=24, n_tube=24):
    """90° 弯管: 外壁+内壁+两端环形封口 = 单一封闭 shell（xy 平面内弯曲）。
    圆心 (bend_r, 0)，phi 从 180° 到 270°: 起点竖直向上，终点水平向 +x。"""
    vs_o, vs_i = [], []
    for k in range(n_phi + 1):
        phi = math.pi + 0.5 * math.pi * k / n_phi
        cx, sy = math.cos(phi), math.sin(phi)   # 径向方向 (cx, sy) 于 xy 平面
        for j in range(n_tube):
            t = 2 * math.pi * j / n_tube
            vs_o.append(((bend_r + r_out * math.cos(t)) * cx,
                         (bend_r + r_out * math.cos(t)) * sy,
                         r_out * math.sin(t)))
            vs_i.append(((bend_r + r_in * math.cos(t)) * cx,
                         (bend_r + r_in * math.cos(t)) * sy,
                         r_in * math.sin(t)))
    verts = vs_o + vs_i
    o_of = lambda k, j: k * n_tube + j
    i_of = lambda k, j: (n_phi + 1) * n_tube + k * n_tube + j
    tris = []
    for k in range(n_phi):
        for j in range(n_tube):
            j2 = (j + 1) % n_tube
            tris += [(o_of(k, j), o_of(k, j2), o_of(k + 1, j2)), (o_of(k, j), o_of(k + 1, j2), o_of(k + 1, j))]
            tris += [(i_of(k, j), i_of(k + 1, j2), i_of(k, j2)), (i_of(k, j), i_of(k + 1, j), i_of(k + 1, j2))]
    for j in range(n_tube):                       # 起端封口 (k=0)
        j2 = (j + 1) % n_tube
        tris += [(o_of(0, j), i_of(0, j), i_of(0, j2)), (o_of(0, j), i_of(0, j2), o_of(0, j2))]
    for j in range(n_tube):                       # 末端封口 (k=n_phi)
        j2 = (j + 1) % n_tube
        tris += [(o_of(n_phi, j), o_of(n_phi, j2), i_of(n_phi, j2)), (o_of(n_phi, j), i_of(n_phi, j2), i_of(n_phi, j))]
    return np.asarray(verts), tris


def transform(shell, rot=None, trans=(0.0, 0.0, 0.0)):
    verts, tris = shell
    v = np.asarray(verts, dtype=float)
    if rot is not None:
        v = v @ np.asarray(rot, dtype=float).T
    return v + np.asarray(trans, dtype=float), list(tris)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

# ---------------------------------------------------------------- part builders
# 原始尺寸单位: mm（工程图纸习惯），最后统一归一化 max 边长 = 1.0

def build_washer():
    # 平垫圈 M10: 外径 30, 内径 16.5, 厚 3
    return [revolve([(8.25, 0), (15, 0), (15, 3), (8.25, 3)], 48)]


def build_hex_nut():
    # 六角螺母 M12: 对边 19 -> 外接半径 ~10.97, 高 10.4, 孔 r5, 顶部 30° 倒角
    R, ri, h, ch = 10.97, 5.0, 10.4, 2.2
    prof = [(ri, 0), (R, 0), (R, h - ch), (R - ch * 0.5, h), (ri, h)]
    return [revolve(prof, 6)]


def build_hex_bolt():
    # 六角螺栓 M10x35: 头对边 17 (外接 9.82), 头高 6.4, 杆 r5 长 35, 杆端倒角
    shells = []
    R, h0, ch = 9.82, 6.4, 1.6
    shells.append(revolve([(0, 0), (R, 0), (R, h0 - ch), (R - ch * 0.5, h0), (0, h0)], 6))
    L, r, c = 35.0, 5.0, 1.2
    shank = revolve([(0, 0), (r - c, 0), (r, c), (r, L), (0, L)], 36)
    shells.append(transform(shank, trans=(0, -L, 0)))       # 头顶 y=0, 杆向下
    return shells


def build_gear():
    # 直齿轮: 齿数 18, 齿顶 r28, 齿根 r23, 孔 r8, 厚 12, 梯形齿廓
    T, r_tip, r_root, r_hole, h = 18, 28.0, 23.0, 8.0, 12.0

    def r_out(theta):
        p = (theta % (2 * math.pi / T)) / (2 * math.pi / T)
        if p < 0.35:
            return r_tip
        if p < 0.50:
            return r_tip + (r_root - r_tip) * (p - 0.35) / 0.15
        if p < 0.85:
            return r_root
        return r_root + (r_tip - r_root) * (p - 0.85) / 0.15

    return [ring_gear(r_out, r_hole, h, T * 16)]


def build_bearing():
    # 深沟球轴承 6204 风格: 外径 47, 内径 20, 总宽 14
    shells = []
    Ro, Ri, w = 23.5, 10.0, 7.0
    r_in_surf, r_out_surf = 19.0, 14.0      # 外圈内表面 / 内圈外表面
    g = 1.6
    prof_o = [(r_in_surf, -w), (Ro, -w), (Ro, w), (r_in_surf, w),
              (r_in_surf + g * 0.55, w * 0.62), (r_in_surf + g, 0), (r_in_surf + g * 0.55, -w * 0.62)]
    shells.append(revolve(prof_o, 48))
    prof_i = [(Ri, -w), (r_out_surf, -w), (r_out_surf, w), (Ri, w),
              (r_out_surf - g * 0.55, w * 0.62), (r_out_surf - g, 0), (r_out_surf - g * 0.55, -w * 0.62)]
    shells.append(revolve(prof_i, 48))
    orbit, rb = (r_in_surf + r_out_surf) / 2, 3.4
    for k in range(9):
        a = 2 * math.pi * k / 9
        shells.append(sphere((orbit * math.cos(a), 0, orbit * math.sin(a)), rb, 24, 12))
    return shells


def build_flange():
    # 法兰盘: 板外径 50, 中心孔 12, 厚 6; 中心管颈 r9 向下伸出 16; 6 个带孔螺栓凸环
    shells = []
    shells.append(revolve([(6, 0), (25, 0), (25, 6), (6, 6)], 64))
    neck = revolve([(0, 0), (9, 0), (9, 16), (0, 16)], 40)
    shells.append(transform(neck, trans=(0, -16, 0)))
    for k in range(6):
        a = 2 * math.pi * k / 6
        ring = revolve([(3.0, 0), (4.8, 0), (4.8, 4.5), (3.0, 4.5)], 24)
        shells.append(transform(ring, trans=(19 * math.cos(a), 6, 19 * math.sin(a))))
    return shells


def build_l_bracket():
    # L 型支架: 板厚 5, 两边长 40
    t, L = 5.0, 40.0
    return [box((-L / 2, -t, -t), (L / 2, 0, t)),
            box((L / 2 - t, -t, -t), (L / 2, L, t))]


def build_stepped_shaft():
    # 台阶轴: 5 段直径变化, 总长 60, 轴向 y
    prof = [(0, 0), (7, 0), (7, 12), (10, 12), (10, 30), (6.5, 30),
            (6.5, 44), (9, 44), (9, 58), (5, 58), (5, 60), (0, 60)]
    return [revolve(prof, 48)]


def build_v_pulley():
    # 双槽 V 带轮: 外径 60, 孔 16, 厚 32
    r_o, r_hole, g_dip = 30.0, 8.0, 4.0
    prof = [(r_hole, 0), (r_o, 0), (r_o, 7), (r_o - g_dip, 11), (r_o, 15),
            (r_o, 17), (r_o - g_dip, 21), (r_o, 25), (r_o, 32), (r_hole, 32)]
    return [revolve(prof, 56)]


def build_pipe_elbow():
    # 90° 弯管接头: 管外 r8 内 r6.5, 弯曲半径 32, 两端加强环; 整体居中
    shells = []
    shells.append(elbow_tube(8.0, 6.5, 32.0))
    collar = revolve([(6.5, 0), (13, 0), (13, 5), (6.5, 5)], 40)
    shells.append(transform(collar, trans=(0, -2.0, 0)))
    shells.append(transform(collar, rot=rot_z(-math.pi / 2), trans=(34.0, -32.0, 0)))
    out = []
    for s in shells:
        out.append(transform(s, trans=(-14.0, 16.0, 0)))
    return out


BUILDERS = {
    "washer": build_washer, "hex_nut": build_hex_nut, "hex_bolt": build_hex_bolt,
    "gear": build_gear, "bearing": build_bearing, "flange": build_flange,
    "l_bracket": build_l_bracket, "stepped_shaft": build_stepped_shaft,
    "v_pulley": build_v_pulley, "pipe_elbow": build_pipe_elbow,
}

META = {
    "washer": {"name_zh": "平垫圈", "name_en": "Flat Washer", "category": "紧固件", "spec": "M10 · 65Mn 弹簧钢"},
    "hex_nut": {"name_zh": "六角螺母", "name_en": "Hex Nut", "category": "紧固件", "spec": "M12 · 8 级 · 45 钢"},
    "hex_bolt": {"name_zh": "六角螺栓", "name_en": "Hex Bolt", "category": "紧固件", "spec": "M10×35 · 8.8 级"},
    "gear": {"name_zh": "直齿轮", "name_en": "Spur Gear", "category": "齿轮类", "spec": "z=18 · m=2.5 · 45 钢调质"},
    "bearing": {"name_zh": "深沟球轴承", "name_en": "Deep Groove Bearing", "category": "轴承类", "spec": "6204 · GCr15"},
    "flange": {"name_zh": "法兰盘", "name_en": "Flange Plate", "category": "法兰类", "spec": "DN25 · Q235B"},
    "l_bracket": {"name_zh": "L 型支架", "name_en": "L-Bracket", "category": "板类", "spec": "40×40 · 钣金 Q235"},
    "stepped_shaft": {"name_zh": "台阶轴", "name_en": "Stepped Shaft", "category": "轴类", "spec": "5 段 · 40Cr 调质"},
    "v_pulley": {"name_zh": "V 带轮", "name_en": "V-Belt Pulley", "category": "传动类", "spec": "双槽 A 型 · HT200"},
    "pipe_elbow": {"name_zh": "90° 弯管接头", "name_en": "Pipe Elbow 90°", "category": "管路类", "spec": "DN15 · 20 钢"},
}

PART_ORDER = ["gear", "bearing", "flange", "hex_bolt", "l_bracket",
              "stepped_shaft", "v_pulley", "pipe_elbow", "hex_nut", "washer"]

# ---------------------------------------------------------------- validation

def check_shell(verts, tris, name):
    """水密 + 体积自检。返回 (修正 winding 后的 tris, 面数, 体积)。"""
    v = np.asarray(verts, dtype=float)
    key = np.round(v / 1e-6).astype(np.int64)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    good = []
    for (a, b, c) in tris:
        ia, ib, ic = inv[a], inv[b], inv[c]
        if ia == ib or ib == ic or ia == ic:
            continue
        if np.linalg.norm(np.cross(v[b] - v[a], v[c] - v[a])) * 0.5 < 1e-10:
            continue
        good.append((a, b, c))
    cnt = Counter()
    for (a, b, c) in good:
        # 按合并位置后的代表索引计数（轴/极点处构造性重复顶点视为同一点）
        ma, mb, mc = int(inv[a]), int(inv[b]), int(inv[c])
        for e in ((ma, mb), (mb, mc), (mc, ma)):
            cnt[tuple(sorted(e))] += 1
    bad = [e for e, n in cnt.items() if n != 2]
    if bad:
        sys.exit(f"[FAIL] {name}: {len(bad)} 条边不是恰好 2 面共享（非水密） 示例: {bad[:5]}")
    vol = sum(np.dot(v[a], np.cross(v[b], v[c])) / 6.0 for (a, b, c) in good)
    if abs(vol) < 1e-6:
        sys.exit(f"[FAIL] {name}: 有向体积≈0 (vol={vol:.3e})，shell 未封闭")
    if vol < 0:
        good = [(a, c, b) for (a, b, c) in good]
    return good, len(good), abs(vol)

# ---------------------------------------------------------------- OBJ output

def write_obj(path, part_id, shells, shell_names, scale, center_offset):
    """非索引 OBJ: 每面独立顶点 + 面法线（flat 机械外观）。坐标已归一化并居中。"""
    lines = [f"# parametric mechanical part: {part_id} (normalized max-dim=1.0)",
             f"o {part_id}"]
    vbase = 1
    for (verts, tris), name in zip(shells, shell_names):
        lines.append(f"g {part_id}_{name}")
        v = (verts - center_offset) * scale
        for (a, b, c) in tris:
            pa, pb, pc = v[a], v[b], v[c]
            n = np.cross(pb - pa, pc - pa)
            ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-12 else np.array([0.0, 1.0, 0.0])
            for p in (pa, pb, pc):
                lines.append(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}")
            for _ in range(3):
                lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}")
            lines.append(f"f {vbase}//{vbase} {vbase+1}//{vbase+1} {vbase+2}//{vbase+2}")
            vbase += 3
    path.write_text("\n".join(lines), encoding="utf-8")

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent / "assets"))
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    out_dir = pathlib.Path(a.out)
    models_dir = out_dir / "models"
    if not a.check_only:
        models_dir.mkdir(parents=True, exist_ok=True)

    manifest, total_tris = [], 0
    print(f"{'零件':<14}{'类别':<8}{'shells':>7}{'tris':>8}{'体积':>10}  自检")
    for pid in PART_ORDER:
        raw_shells = BUILDERS[pid]()
        checked = []
        shell_names = []
        total_vol = 0.0
        for si, (verts, tris) in enumerate(raw_shells):
            t, n_tri, vol = check_shell(verts, tris, f"{pid}#shell{si}")
            checked.append((np.asarray(verts, dtype=float), t))
            shell_names.append(f"shell{si}" if len(raw_shells) > 4 else f"shell{si}")
            total_vol += vol
        # 归一化: max 边 = 1.0，几何中心移到原点
        all_v = np.vstack([v for v, _ in checked])
        pmin, pmax = all_v.min(0), all_v.max(0)
        center = (pmin + pmax) / 2
        scale = 1.0 / (pmax - pmin).max()
        if not a.check_only:
            write_obj(models_dir / f"{pid}.obj", pid, checked, shell_names, scale, center)
        m = META[pid]
        tris_n = sum(len(t) for _, t in checked)
        total_tris += tris_n
        manifest.append({
            "id": pid, "file": f"models/{pid}.obj",
            "name_zh": m["name_zh"], "name_en": m["name_en"],
            "category": m["category"], "spec": m["spec"],
            "shells": len(checked), "triangles": tris_n,
            "source": "parametric-v1 (numpy)", "unit_note": "normalized max-dim = 1.0",
        })
        print(f"{m['name_zh']:<14}{m['category']:<8}{len(checked):>7}{tris_n:>8}{total_vol:>10.0f}  OK")

    if a.check_only:
        print(f"\n[check-only] 全部几何自检通过，共 {len(PART_ORDER)} 个零件")
        return

    manifest_data = {
        "dataset": "parametric-v1",
        "note": "参数化机械零件（对标 ABC Dataset OBJ 格式）；真实 ABC 分块见 scripts/download_abc_chunk.py",
        "count": len(manifest),
        "parts": manifest,
    }
    (out_dir / "parts.json").write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完成: {len(manifest)} 个 OBJ -> {models_dir}")
    print(f"parts.json -> {out_dir / 'parts.json'}   总三角形: {total_tris}")


if __name__ == "__main__":
    main()
