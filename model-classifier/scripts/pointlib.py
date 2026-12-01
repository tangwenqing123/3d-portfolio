#!/usr/bin/env python3
"""pointlib.py — ModelNet40 OFF 解析 + 表面积加权点采样（管线共用库，仅 numpy）。

约定：
- parse_off 返回 (verts float32[n,3], faces int32[m,3])，四边形面自动三角化（扇形）。
- sample_points 表面积加权均匀采样，numpy 全向量化。
- normalize_points = PointNet 标准预处理：质心归零 + 最大半径归一（浏览器端推理用同一规则）。
"""
import numpy as np


import re

_INT = re.compile(r"^-?\d+$")


def _parse_faces(verts, toks, base, nv, nf):
    rest = toks[base + nv * 3:]
    # 快路径：全三角面 → 均匀 4 token/面
    if len(rest) == nf * 4:
        fdata = np.array(rest, dtype=np.int64).reshape(nf, 4)
        if (fdata[:, 0] == 3).all():
            return verts, fdata[:, 1:4].astype(np.int32)
    # 慢路径：逐面读取（含四边形扇形三角化）
    pos, faces = 0, []
    for _ in range(nf):
        k = int(rest[pos]); pos += 1
        idx = [int(x) for x in rest[pos:pos + k]]; pos += k
        for j in range(1, k - 1):
            faces.append((idx[0], idx[j], idx[j + 1]))
    return verts, np.array(faces, dtype=np.int32)


def parse_off(path):
    """解析 OFF。实测 ModelNet40 存在三种头：
    ① "OFF\\n nV nF nE\\n"（顶点从 token 4 起）② "OFF nV nF\\n"（无边数）
    ③ "OFF<nV> nF nE\\n"（顶点数与 OFF 同行，如 OFF3514 3546 0）。
    两种基准候选都试，用解析结果（面数相符）自校验。"""
    with open(path, "rb") as f:
        raw = f.read().decode("ascii", "replace")
    toks = raw.split()
    h = toks[0]
    if h == "OFF":
        nv, nf, after = int(toks[1]), int(toks[2]), 3
    elif h.startswith("OFF") and h[3:].isdigit() and len(toks) > 1:
        nv, nf, after = int(h[3:]), int(toks[1]), 2
    else:
        raise ValueError(f"{path}: 非 OFF 头")
    if len(toks) > after and _INT.match(toks[after]):
        bases = (after + 1, after)     # 计数后可能还有边数字段
    else:
        bases = (after,)
    last_err = None
    for base in bases:
        try:
            verts = np.array(toks[base:base + nv * 3], dtype=np.float32).reshape(nv, 3)
            verts2, faces = _parse_faces(verts, toks, base, nv, nf)
            if len(verts2) == nv and len(faces) == nf:
                return verts2, faces
            last_err = ValueError(f"{path}: base={base} 解析面数不符")
        except Exception as e:  # noqa: BLE001 — 换基准重试
            last_err = e
    raise last_err or ValueError(f"{path}: OFF 解析失败")


def face_areas(verts, faces):
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    n = np.cross(b - a, c - a)
    return 0.5 * np.linalg.norm(n, axis=1)


def sample_points(verts, faces, n, rng):
    """表面积加权采样 n 点（面积 0 的退化面权重自然为 0）。"""
    areas = face_areas(verts, faces).astype(np.float64)
    total = areas.sum()
    if not np.isfinite(total) or total <= 0:
        # 兜底：均匀取面
        areas = np.ones(len(faces), dtype=np.float64)
        total = float(len(faces))
    p = areas / total
    idx = rng.choice(len(faces), size=n, p=p)
    u = rng.random(n).astype(np.float32)
    v = rng.random(n).astype(np.float32)
    flip = (u + v) > 1.0
    u[flip], v[flip] = 1.0 - u[flip], 1.0 - v[flip]
    a, b, c = verts[faces[idx, 0]], verts[faces[idx, 1]], verts[faces[idx, 2]]
    return (1.0 - u - v)[:, None] * a + u[:, None] * b + v[:, None] * c


def normalize_points(pts):
    """质心归零 + 最大半径归一（PointNet 标准；JS 端保持同一规则）。"""
    pts = pts - pts.mean(axis=0, keepdims=True)
    r = np.linalg.norm(pts, axis=1).max()
    return pts / max(float(r), 1e-8)


def decimate_cluster(verts, faces, target_tris, seed=0):
    """网格顶点聚类减面（体素栅格合并，仅用于展示模型超重时的兜底）。
    用二分体素尺寸逼近 target_tris；保顶点位置取簇均值。"""
    if len(faces) <= target_tris:
        return verts, faces
    lo, hi = 1e-6, float(np.linalg.norm(verts - verts.mean(0), axis=1).max())
    best = None
    rng = np.random.default_rng(seed)
    for _ in range(24):  # 二分
        mid = (lo * hi) ** 0.5
        q = np.floor((verts - verts.min(0)) / mid).astype(np.int64)
        _, inv = np.unique(q, axis=0, return_inverse=True)
        nv = len(np.unique(inv))
        nf_est = len(faces) * (nv / len(verts)) ** (4.0 / 3.0)
        if nf_est > target_tris:
            lo = mid
        else:
            best = mid
            hi = mid
    if best is None:
        best = hi
    q = np.floor((verts - verts.min(0)) / best).astype(np.int64)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    # 簇均值顶点
    sums = np.zeros((len(uniq), 3), dtype=np.float64)
    cnts = np.zeros(len(uniq))
    np.add.at(sums, inv, verts.astype(np.float64))
    np.add.at(cnts, inv, 1.0)
    new_verts = (sums / cnts[:, None]).astype(np.float32)
    new_faces = inv[faces]
    keep = (new_faces[:, 0] != new_faces[:, 1]) & \
           (new_faces[:, 1] != new_faces[:, 2]) & \
           (new_faces[:, 0] != new_faces[:, 2])
    new_faces = new_faces[keep]
    if len(new_faces) < 12 or len(new_verts) < 6:  # 防御：减面失败退回原始
        return verts, faces
    return new_verts, new_faces
