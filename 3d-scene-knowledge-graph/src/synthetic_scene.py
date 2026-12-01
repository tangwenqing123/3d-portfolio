# -*- coding: utf-8 -*-
"""
合成场景生成器（降级方案 / 演示基础）
================================================================
背景：
  Matterport3D 等真实场景需要在官网注册并签署协议后才能下载。
  为了在拿到真实数据之前就能跑通"场景 -> 人体 -> 交互 -> 知识图谱"全流程，
  这里用 trimesh 程序化生成一个带语义标签的"客厅"场景作为替代。
  （与需求中 PROX 的降级方案同一思路：先保证"最小可运行"。）

设计要点：
  1. 一件家具 = 多个长方体部件拼接成 1 个整体网格。
     这样"沙发"在场景里是 1 个独立物体而不是一堆散板，
     知识图谱才能写出"人 - 与之交互 - 沙发"这样的边。
  2. 尺寸参考真实家具常见规格（单位：米）：
       沙发座面高 ~0.45m、茶几/椅面高 ~0.45m、书架高 ~1.8m。
     这些高度是第3步判定交互类型(坐/站/靠/触摸)的关键依据，
     例如：接触点高度落在 0.30~0.55m -> 判定为"坐"。
  3. 坐标约定：Y 轴向上、地面 y=0、右手系；
     与 SMPL-X、Three.js 的默认约定一致，导出后无需额外变换。
"""
import numpy as np
import trimesh

# 各类物体的配色（RGBA 0~1）：便于前端高亮与肉眼区分
COLORS = {
    "floor":   (0.78, 0.72, 0.64, 1.0),
    "wall":    (0.88, 0.86, 0.82, 1.0),
    "sofa":    (0.40, 0.56, 0.72, 1.0),
    "table":   (0.72, 0.55, 0.38, 1.0),
    "chair":   (0.62, 0.46, 0.30, 1.0),
    "shelf":   (0.55, 0.42, 0.30, 1.0),
    "cabinet": (0.38, 0.42, 0.47, 1.0),
}


def _box(size, center, color):
    """创建一个指定尺寸(米)/中心位置/颜色的长方体网格。"""
    mesh = trimesh.creation.box(extents=[float(v) for v in size])
    mesh.apply_translation([float(v) for v in center])
    rgba = (np.array(color) * 255).astype(np.uint8)
    mesh.visual = trimesh.visual.ColorVisuals(mesh, face_colors=rgba)
    return mesh


def _combine(parts):
    """把多个部件网格合并为 1 个整体网格（如 沙发 = 座面+靠背+扶手）。"""
    return trimesh.util.concatenate(parts)


def _meta(obj_id, label, category, mesh):
    """从网格提取物体元信息（包围盒/中心/尺寸），作为知识图谱节点属性。"""
    b = mesh.bounds
    return {
        "id": obj_id,
        "label": label,
        "category": category,
        "bbox_min": [round(v, 3) for v in b[0]],
        "bbox_max": [round(v, 3) for v in b[1]],
        "center": [round(v, 3) for v in b.mean(axis=0)],
        "size": [round(v, 3) for v in (b[1] - b[0])],
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
    }


def build_living_room():
    """
    构建一个 5m(宽, x) x 4m(深, z) 的客厅。
    返回: (trimesh.Scene, 物体元信息列表)
    """
    objects = []  # [(mesh, meta), ...]

    def add(mesh, obj_id, label, category):
        objects.append((mesh, _meta(obj_id, label, category, mesh)))

    # ---------- 建筑结构：地板 + 三面墙（正面敞开，方便网页相机往里看） ----------
    add(_box((5.0, 0.1, 4.0), (0, -0.05, 0), COLORS["floor"]),
        "floor_01", "地板", "floor")
    add(_box((5.0, 2.6, 0.12), (0, 1.3, -1.94), COLORS["wall"]),
        "wall_back_01", "后墙", "wall")
    add(_box((0.12, 2.6, 4.0), (-2.44, 1.3, 0), COLORS["wall"]),
        "wall_left_01", "左墙", "wall")
    add(_box((0.12, 2.6, 4.0), (2.44, 1.3, 0), COLORS["wall"]),
        "wall_right_01", "右墙", "wall")

    # ---------- 沙发：座面(顶面 y=0.45，"坐"的目标物) + 靠背 + 两侧扶手 ----------
    sx, sz = 0.7, -1.45  # 沙发中心（靠后墙摆放）
    sofa = _combine([
        _box((1.6, 0.40, 0.85), (sx, 0.25, sz), COLORS["sofa"]),           # 座面
        _box((1.6, 0.60, 0.20), (sx, 0.70, sz - 0.325), COLORS["sofa"]),   # 靠背
        _box((0.22, 0.50, 0.85), (sx - 0.91, 0.40, sz), COLORS["sofa"]),   # 左扶手
        _box((0.22, 0.50, 0.85), (sx + 0.91, 0.40, sz), COLORS["sofa"]),   # 右扶手
    ])
    add(sofa, "sofa_01", "沙发", "sofa")

    # ---------- 茶几：桌面(顶面 y=0.45) + 四条腿 ----------
    tx, tz = 0.6, -0.55
    table_parts = [_box((1.10, 0.05, 0.55), (tx, 0.425, tz), COLORS["table"])]
    for dx in (-0.47, 0.47):
        for dz in (-0.20, 0.20):
            table_parts.append(
                _box((0.06, 0.40, 0.06), (tx + dx, 0.20, tz + dz), COLORS["table"]))
    add(_combine(table_parts), "table_01", "茶几", "table")

    # ---------- 椅子：座面(顶面 y=0.45) + 靠背 + 四条腿 ----------
    cx, cz = -1.35, 0.25
    chair_parts = [
        _box((0.45, 0.05, 0.45), (cx, 0.425, cz), COLORS["chair"]),
        _box((0.45, 0.50, 0.05), (cx, 0.90, cz - 0.20), COLORS["chair"]),  # 靠背
    ]
    for dx in (-0.18, 0.18):
        for dz in (-0.18, 0.18):
            chair_parts.append(
                _box((0.05, 0.40, 0.05), (cx + dx, 0.20, cz + dz), COLORS["chair"]))
    add(_combine(chair_parts), "chair_01", "椅子", "chair")

    # ---------- 书架：贴右墙立柜(高1.8m，上半部分只能"触摸") ----------
    # z 中心 -0.2：为"触摸书架"姿态留出无遮挡的站位（避开沙发扶手区）
    add(_box((0.32, 1.80, 1.00), (2.24, 0.90, -0.20), COLORS["shelf"]),
        "bookshelf_01", "书架", "shelf")

    # ---------- 电视柜：贴后墙矮柜(顶面 y=0.45，柜面常被"触摸") ----------
    add(_box((1.40, 0.45, 0.40), (-1.05, 0.225, -1.68), COLORS["cabinet"]),
        "tv_cabinet_01", "电视柜", "cabinet")

    # ---------- 组装 Scene：节点名 = 物体ID，前端 Three.js 可按名直接高亮 ----------
    scene = trimesh.Scene()
    for mesh, meta in objects:
        scene.add_geometry(mesh, node_name=meta["id"], geom_name=meta["id"])
    return scene, [meta for _, meta in objects]
