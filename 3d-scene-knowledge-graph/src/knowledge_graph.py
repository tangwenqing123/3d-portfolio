# -*- coding: utf-8 -*-
"""
知识图谱构建（第4步核心）
================================================================
这一步在做什么：
  把前几步的产物组装成"三元组"知识图谱（nodes + edges），存为
  web/knowledge.json —— 它是前端可视化与查询的唯一数据源（纯静态，
  无需任何后端/图数据库，Neo4j 非必需）。

数据来源与图谱结构：
  节点(nodes):
    Scene  : 场景本身（label 取自 config.scene_source）；
    Object : 场景里的独立物体（scene_objects.json，带类别/位置/尺寸，
             供前端点击高亮与相机聚焦）；
    Person : 人体（person_meta.json，带模型来源/性别/可用姿态）。
  边(edges):
    CONTAINS       : Scene -> Object（场景包含物体）；
    INTERACTS_WITH : Person -> Object（人-物体交互，携带 交互类型type、
                     姿态pose、接触点contact_point、最近距离distance、
                     接触点数 —— 全部来自第3步 interactions.json）。

同一人体的不同姿态（站/坐/靠）共用一个 Person 节点，用边的 pose
属性区分；前端点击某条交互边时，据此切换对应姿态的人体模型。
"""
import json
from collections import Counter

from src.utils import ROOT, load_config, p, ensure_dir


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(cfg=None):
    """第4步主流程：节点 + 边 -> web/knowledge.json。"""
    cfg = cfg or load_config()

    scene_meta = _read_json(p(cfg, "paths.scene_objects_json"))
    interactions = _read_json(p(cfg, "paths.interactions_json"))
    person_meta = _read_json(p(cfg, "paths.person_meta_json"))

    source = scene_meta["scene_source"]
    scene_id = "scene_001"
    scene_label = "客厅" if source == "synthetic" else f"MP3D场景({source})"

    # ---------- 节点：Scene + Object + Person ----------
    nodes = [{"id": scene_id, "type": "Scene", "label": scene_label}]
    for o in scene_meta["objects"]:
        nodes.append({
            "id": o["id"],
            "type": "Object",
            "label": o["label"],
            "category": o["category"],
            "position": o["center"],   # 相机聚焦/标注定位用
            "size": o["size"],
        })
    person_id = interactions["person"]
    # 各姿态人体 GLB 的 web 相对路径（前端切换姿态时按此加载）
    web_root = ROOT / "web"
    pose_glbs = {name: p(cfg, f"paths.{key}").relative_to(web_root).as_posix()
                 for name, key in (("stand", "person_glb"),
                                   ("sit", "person_sit_glb"),
                                   ("lean", "person_lean_glb"),
                                   ("touch", "person_touch_glb"))}
    nodes.append({
        "id": person_id,
        "type": "Person",
        "label": "人物1",
        "model": person_meta["source"],          # smplx / fallback
        "gender": person_meta["gender"],
        "poses": list(person_meta["poses"].keys()),
        "pose_glbs": pose_glbs,                  # 姿态 -> GLB 路径
    })

    # ---------- 边：CONTAINS + INTERACTS_WITH ----------
    edges = [{"from": scene_id, "rel": "CONTAINS", "to": o["id"]}
             for o in scene_meta["objects"]]
    for it in interactions["interactions"]:
        edges.append({
            "from": person_id,
            "rel": "INTERACTS_WITH",
            "to": it["object"],
            "type": it["type"],                  # sitting/standing/leaning/touching
            "pose": it["pose"],                  # 前端据此切换人体模型
            "contact_point": it["contact_point"],  # 接触面质心 -> 标记小球
            "distance": it["min_distance_m"],
            "num_contact_points": it["num_contact_points"],
        })

    kg = {
        "meta": {
            "scene_source": source,
            "person": person_id,
            "params": interactions["params"],
        },
        "nodes": nodes,
        "edges": edges,
    }

    out = p(cfg, "paths.knowledge_json")
    ensure_dir(out.parent)
    out.write_text(json.dumps(kg, ensure_ascii=False, indent=2),
                   encoding="utf-8")

    # ---------- 控制台摘要（第4步验收：至少1条完整交互三元组） ----------
    n_by_type = Counter(n["type"] for n in nodes)
    e_by_rel = Counter(e["rel"] for e in edges)
    print(f"[图谱] 节点 {len(nodes)} 个: "
          + ", ".join(f"{k}×{v}" for k, v in n_by_type.items()))
    print(f"[图谱] 边 {len(edges)} 条: "
          + ", ".join(f"{k}×{v}" for k, v in e_by_rel.items()))

    inter_edges = [e for e in edges if e["rel"] == "INTERACTS_WITH"]
    if inter_edges:
        e = inter_edges[0]
        print("\n----- 交互三元组示例（knowledge.json 中共 "
              f"{len(inter_edges)} 条）-----")
        print(f"  ({e['from']}:Person) -[INTERACTS_WITH "
              f"type={e['type']} pose={e['pose']}]-> ({e['to']}:Object)")
        print(f"    contact_point = {e['contact_point']}")
        print(f"    distance      = {e['distance']} m "
              f"({e['num_contact_points']} 个接触点)")

    print(f"\n[产物] 知识图谱 -> {out}")
    return kg
