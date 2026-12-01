# -*- coding: utf-8 -*-
"""
交互计算引擎（第3步核心）
================================================================
这一步在做什么：
  回答"人 和 场景里的哪件物体 发生了什么交互"：
    1. 把场景每件物体的表面密集采样成点云（记录每个点属于哪件物体），
       与人体顶点放进同一把"尺子"下比较；
    2. 用 scipy.cKDTree 做最近邻查询：人体顶点距场景表面 < 2cm 即"接触"
       （阈值来自 config.interaction.contact_threshold_m）；
    3. 按接触点高度分带（config.interaction.contact_height_bands_m）
       推断交互类型：脚部高度=站、臀部高度=坐、躯干高度=靠、手部高度=触摸；
    4. 按"被接触物体"分组，输出 interactions.json —— 第4步知识图谱
       INTERACTS_WITH 边的直接来源。

为什么用"表面采样 + KD树"而不是物体顶点：
  场景物体是大面片（一个盒子只有 8 个顶点），直接拿物体顶点建树，
  人体顶点落在两个顶点之间的面上时会被误判为"远离"。表面采样把
  "面"变成足够密的"点"，距离查询才几何正确；cKDTree 把 O(N*M) 的
  暴力最近邻降到 O(N*logM)，1万人体顶点 x 十几万场景点毫秒级完成。

PROX 接入说明：真实 PROX 标注到位后，本模块增加"从 PROX 姿态参数
生成人体并复用同一套接触计算"的入口，分类逻辑不变。
"""
import json
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

from src.utils import load_config, p, ensure_dir

PERSON_ID = "person_01"

# 姿态 -> 人体 GLB 的配置键（与 person_model 的导出保持一致）
POSE_GLB_KEY = {
    "stand": "person_glb",
    "sit": "person_sit_glb",
    "lean": "person_lean_glb",
    "touch": "person_touch_glb",
}


def _load_scene_cloud(cfg):
    """
    场景表面点云：对每件物体按面积 x 密度采样表面点。
    返回 (points[N,3], object_ids[N])，object_ids 记录每个点属于哪件物体。
    """
    import trimesh
    density = cfg["interaction"]["surface_sample_density"]
    scene = trimesh.load(str(p(cfg, "paths.scene_glb")), force="scene")
    pts_all, oid_all = [], []
    for name, geom in scene.geometry.items():
        n = max(200, int(float(geom.area) * density))  # 小物体也保底200点
        pts, _ = trimesh.sample.sample_surface(geom, n)
        pts_all.append(np.asarray(pts))
        oid_all.append(np.full(len(pts), name))
    return np.vstack(pts_all), np.concatenate(oid_all)


def _load_person_points(cfg, pose):
    """读取某姿态的人体网格顶点（世界坐标——placement 已烘焙进顶点）。"""
    import trimesh
    mesh = trimesh.load(str(p(cfg, f"paths.{POSE_GLB_KEY[pose]}")), force="mesh")
    return np.asarray(mesh.vertices, dtype=float)


def _classify_by_height(height, bands, spread=0.0):
    """
    接触高度(米) -> 交互类型。
    检查顺序：站/坐 先判（区间独立），再判 leaning/touching。
    leaning 与 touching 的高度带互相重叠，二者靠"接触跨度"区分：
      躯干贴墙 = 大面积接触，高度跨度大(>0.30m) -> leaning；
      手部触碰 = 小面积接触，高度跨度紧凑 -> touching。
    """
    lo, hi = bands["standing"]
    if lo <= height <= hi:
        return "standing"
    lo, hi = bands["sitting"]
    if lo <= height <= hi:
        return "sitting"
    lo, hi = bands["leaning"]
    if lo <= height <= hi:
        return "leaning" if spread > 0.30 else "touching"
    return "touching"


def run(cfg=None):
    """第3步主流程：接触计算 -> 类型分类 -> interactions.json + 控制台报告。"""
    cfg = cfg or load_config()
    threshold = cfg["interaction"]["contact_threshold_m"]
    min_pts = cfg["interaction"]["min_contact_points"]
    bands = cfg["interaction"]["contact_height_bands_m"]

    # ---- 物体元信息（label/category，用于控制台展示与图谱边属性） ----
    scene_meta = json.loads(
        p(cfg, "paths.scene_objects_json").read_text(encoding="utf-8"))
    meta_by_id = {o["id"]: o for o in scene_meta["objects"]}

    # ---- 构建"尺子"：场景表面点云 + cKDTree ----
    points, oids = _load_scene_cloud(cfg)
    tree = cKDTree(points)
    print(f"[交互] 场景表面点云 {len(points):,} 点 / {len(meta_by_id)} 件物体, "
          f"接触阈值 {threshold*100:.0f}cm")

    interactions = []
    for pose in POSE_GLB_KEY:
        verts = _load_person_points(cfg, pose)
        dist, idx = tree.query(verts, k=1, workers=-1)
        hit = dist < threshold
        n_hit = int(hit.sum())
        print(f"\n  [姿态: {pose}] 人体顶点 {len(verts):,}, "
              f"接触点 {n_hit} 个（阈值 {threshold}m）:")
        if n_hit == 0:
            continue

        hit_idx = idx[hit]           # 接触点在场景点云中的下标
        hit_dist = dist[hit]
        hit_obj = oids[hit_idx]      # 每个接触点属于哪件物体
        hit_pts = points[hit_idx]    # 接触点在场景表面上的坐标

        # 按"被接触物体"分组 -> 每件物体一条交互记录
        groups = defaultdict(list)
        for i, oid in enumerate(hit_obj):
            groups[oid].append(i)
        for oid, member_idx in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            if len(member_idx) < min_pts:
                print(f"    {oid:<16} 仅 {len(member_idx)} 个贴边点(<{min_pts})，判为噪声跳过")
                continue
            sel = np.array(member_idx)
            heights = hit_pts[sel][:, 1]                 # 接触点高度分布
            h = float(np.median(heights))                # 接触高度中位数
            spread = float(np.percentile(heights, 90)
                           - np.percentile(heights, 10))  # 接触高度跨度（P90-P10）
            itype = _classify_by_height(h, bands, spread)
            info = meta_by_id.get(oid, {})
            record = {
                "pose": pose,
                "person": PERSON_ID,
                "object": oid,
                "object_label": info.get("label", oid),
                "type": itype,
                "num_contact_points": len(sel),
                "min_distance_m": round(float(hit_dist[sel].min()), 4),
                "contact_point": [round(v, 3)
                                  for v in hit_pts[sel].mean(axis=0)],
                "median_contact_height_m": round(h, 3),
                "contact_spread_m": round(spread, 3),
            }
            interactions.append(record)
            print(f"    {oid:<16}{info.get('label', ''):<6}{itype:<10}"
                  f"接触点 {len(sel):>5}  "
                  f"最近距离 {record['min_distance_m']:.3f}m  "
                  f"中位高度 {h:.2f}m  跨度 {spread:.2f}m")

    # ---- 产物：交互关系 JSON（第4步图谱 INTERACTS_WITH 边的来源） ----
    out = p(cfg, "paths.interactions_json")
    ensure_dir(out.parent)
    payload = {
        "person": PERSON_ID,
        "params": {"contact_threshold_m": threshold,
                   "min_contact_points": min_pts,
                   "height_bands_m": bands},
        "interactions": interactions,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"\n[产物] 交互关系 -> {out}（共 {len(interactions)} 条有效交互）")
    return payload
