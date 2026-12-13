# -*- coding: utf-8 -*-
"""scene_spec.json 的结构校验。"""
import json
from pathlib import Path

ENTITY_TYPES = {
    "box", "cylinder", "uv_sphere", "ico_sphere", "cone", "torus",
    "arch_frame", "arch_glass", "bookshelf", "globe", "vine", "moss_patch",
    "caustic_patch", "caustic_blob", "rock_cluster", "slab_patch", "wall_patch", "light_shaft", "text",
}
REQUIRED_TOP = ("task_id", "materials", "entities", "cameras", "render")


def load_spec(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_spec(spec: dict) -> None:
    for key in REQUIRED_TOP:
        if key not in spec:
            raise ValueError(f"spec 缺少字段：{key}")

    mats = {m["name"] for m in spec["materials"] if "name" in m}
    if not mats:
        raise ValueError("materials 为空")

    seen = set()
    for ent in spec["entities"]:
        if not ent.get("id"):
            raise ValueError("entity 缺少 id")
        if ent["id"] in seen:
            raise ValueError(f"entity id 重复：{ent['id']}")
        seen.add(ent["id"])
        if ent.get("type") not in ENTITY_TYPES:
            raise ValueError(f"未知 entity 类型：{ent.get('type')}")
        mat = ent.get("material")
        if mat and mat not in mats:
            raise ValueError(f"entity {ent['id']} 引用了不存在的材质：{mat}")

    if not spec["cameras"]:
        raise ValueError("至少需要一个相机")
    for cam in spec["cameras"]:
        if not cam.get("name") or "location" not in cam:
            raise ValueError("相机缺少 name/location")

    render = spec["render"]
    if render.get("engine") not in ("BLENDER_EEVEE", "CYCLES", "BLENDER_WORKBENCH"):
        raise ValueError(f"未知渲染引擎：{render.get('engine')}")
    res = render.get("resolution")
    if not (isinstance(res, list) and len(res) == 2 and all(isinstance(x, int) and x > 0 for x in res)):
        raise ValueError("render.resolution 必须是两个正整数")


def feature_tags(spec: dict) -> list[str]:
    tags = []
    for ent in spec["entities"]:
        tag = ent.get("feature")
        if tag and tag not in tags:
            tags.append(tag)
    return tags
