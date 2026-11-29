# -*- coding: utf-8 -*-
"""
场景加载与预处理（第1步核心模块）
================================================================
这一步在做什么：
  把"3D 场景"变成两条后续环节都要用的产物：
    1. data/processed/scene_objects.json —— 物体清单（ID/中文标签/类别/包围盒）
       这是知识图谱里 Object 节点的直接来源；
    2. web/assets/scene.glb —— 前端 Three.js 能直接加载渲染的场景资产。

为什么这样设计：
  - 场景来源可切换（config.yaml 的 scene_source）：没拿到 Matterport3D 时
    用合成场景跑通全流程；拿到真实数据后改一行配置即可切换，下游代码零改动。
  - 物体"独立化"：知识图谱需要"人 和 沙发 交互"这种以物体为单位的边，
    所以场景不能只是一整块网格，必须拆成带标签的独立物体。
"""
import json

import trimesh

from src.utils import load_config, p, ensure_dir
from src import synthetic_scene


def load_synthetic(cfg):
    """合成场景路径：直接调用合成器，物体天然带语义标签。"""
    return synthetic_scene.build_living_room()


def load_matterport3d(cfg):
    """
    真实场景路径：加载 Matterport3D 的 .obj 网格。

    注意：MP3D 的 obj 是"一整块带纹理的大网格"，要做语义级物体拆分
    （哪个面片属于"沙发"）需要配套的 .house 标注文件——这属于后续增强。
    当前版本先按"连通域"粗拆（互不相连的网格块视为候选物体），
    并在大网格时自动退化为"整场景一个环境节点"，避免处理时间过长。
    """
    obj_path = p(cfg, "paths.matterport3d_obj")
    if not obj_path.exists():
        raise FileNotFoundError(
            f"未找到 Matterport3D 场景文件: {obj_path}\n"
            f"请运行 python src/download_data.py --dataset matterport3d 查看获取指引，"
            f"或将 config.yaml 的 paths.scene_source 改回 synthetic。"
        )
    print(f"  正在加载 {obj_path}（大文件，可能需要几分钟）...")
    scene = trimesh.load(str(obj_path), force="scene", process=False)
    total_v = sum(int(len(g.vertices)) for g in scene.geometry.values())
    print(f"  场景总顶点数: {total_v:,}")

    objects = []
    if total_v <= 2_000_000:
        # 网格不大 -> 按连通域拆分，过滤 <15cm 的碎片（噪声/纹理小块）
        idx = 0
        for geom in scene.geometry.values():
            for part in geom.split(only_watertight=False):
                b = part.bounds
                size = b[1] - b[0]
                if max(size) < 0.15:
                    continue
                idx += 1
                objects.append({
                    "id": f"mp3d_obj_{idx:03d}",
                    "label": f"物体{idx}",  # 语义标签需 .house 标注，后续增强
                    "category": "unknown",
                    "bbox_min": [round(v, 3) for v in b[0]],
                    "bbox_max": [round(v, 3) for v in b[1]],
                    "center": [round(v, 3) for v in b.mean(axis=0)],
                    "size": [round(v, 3) for v in size],
                    "vertices": int(len(part.vertices)),
                    "faces": int(len(part.faces)),
                })
    else:
        # 网格过大 -> 整场景作为一个环境节点（先保证能跑，精确拆分后续增强）
        b = scene.bounds
        size = b[1] - b[0]
        objects.append({
            "id": "mp3d_environment",
            "label": "整场景环境",
            "category": "environment",
            "bbox_min": [round(v, 3) for v in b[0]],
            "bbox_max": [round(v, 3) for v in b[1]],
            "center": [round(v, 3) for v in b.mean(axis=0)],
            "size": [round(v, 3) for v in size],
            "vertices": total_v,
            "faces": sum(int(len(g.faces)) for g in scene.geometry.values()),
        })
    return scene, objects


def run(cfg=None):
    """第1步主流程：加载场景 -> 存物体清单 -> 导出 GLB -> 自检 -> 打印摘要。"""
    cfg = cfg or load_config()
    source = cfg["paths"]["scene_source"]
    print(f"[场景] 数据来源: {source}")

    if source == "synthetic":
        scene, objects = load_synthetic(cfg)
    elif source == "matterport3d":
        scene, objects = load_matterport3d(cfg)
    else:
        raise ValueError(f"未知的 scene_source: {source}（可选 synthetic / matterport3d）")

    # ---- 产物1：物体清单 JSON（知识图谱 Object 节点的直接来源） ----
    out_json = p(cfg, "paths.scene_objects_json")
    ensure_dir(out_json.parent)
    payload = {"scene_source": source, "num_objects": len(objects), "objects": objects}
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")

    # ---- 产物2：场景 GLB（前端 Three.js 资产，节点名=物体ID） ----
    out_glb = p(cfg, "paths.scene_glb")
    ensure_dir(out_glb.parent)
    scene.export(file_obj=str(out_glb))

    # ---- 自检：重新加载 GLB，确认节点完整可读（与前端加载方式一致） ----
    check = trimesh.load(str(out_glb), force="scene")
    n_nodes = len(check.graph.nodes_geometry)

    # ---- 控制台摘要（第1步验收标准：打印场景物体清单） ----
    print(f"\n===== 场景物体清单（共 {len(objects)} 件）=====")
    print(f"{'ID':<16}{'标签':<6}{'类别':<10}{'尺寸(米) x*y*z':<22}中心点(x,y,z)")
    for o in objects:
        size = "*".join(f"{v:.2f}" for v in o["size"])
        center = "(" + ", ".join(f"{v:.2f}" for v in o["center"]) + ")"
        print(f"{o['id']:<16}{o['label']:<6}{o['category']:<10}{size:<22}{center}")

    print(f"\n[产物] 物体清单 -> {out_json}")
    print(f"[产物] 场景资产 -> {out_glb}（{out_glb.stat().st_size/1024:.1f} KB，"
          f"自检重载节点数 {n_nodes}/{len(objects)}）")
    return {"scene": scene, "objects": objects}
