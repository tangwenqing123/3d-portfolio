# -*- coding: utf-8 -*-
"""角色推断：SOTA 按复杂度，B1/B0 只给建议，必须人工确认。"""
import json
import re
from pathlib import Path


def _load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _role_json(task_dir: Path) -> Path | None:
    for candidate in (task_dir / "role.json", task_dir / "_pipe" / "role.json"):
        if candidate.exists():
            return candidate
    return None


def _blend_name(scene_path: Path, data: dict) -> str:
    file_field = data.get("file") or ""
    if file_field:
        return Path(file_field).name
    stem = scene_path.stem  # scene_Z_747k -> Z_747k
    if stem.startswith("scene_"):
        return stem[len("scene_"):] + ".blend"
    return stem + ".blend"


def _table_entry(blend_name: str, data: dict) -> dict:
    counts = data.get("counts") or {}
    materials = data.get("materials") or []
    images = data.get("images") or []
    res = data.get("resolution") or [0, 0, 100]
    samples = data.get("cycles_samples") if data.get("cycles_samples") is not None else data.get("eevee_taa")
    cams = [
        {"name": o.get("name"), "lens": (o.get("cam") or {}).get("lens")}
        for o in (data.get("objects") or [])
        if o.get("type") == "CAMERA"
    ]
    complexity = (
        counts.get("MESH", 0)
        + counts.get("CURVE", 0) * 2
        + counts.get("LIGHT", 0)
        + counts.get("FONT", 0)
        + len(materials)
    )
    return {
        "file": blend_name,
        "kb": int(re.search(r"Z_(\d+)k", blend_name).group(1)) if re.search(r"Z_(\d+)k", blend_name) else None,
        "engine": data.get("engine"),
        "res": f"{res[0]}×{res[1]}",
        "samples": samples,
        "counts": counts,
        "materials": len(materials),
        "images": len(images),
        "cams": cams,
        "complexity": complexity,
    }


def infer_roles(task_dir: Path) -> dict:
    existing_path = _role_json(task_dir)
    if existing_path:
        existing = _load_json(existing_path) or {}
        if existing.get("confirmed"):
            return existing

    candidates = []
    for scene_path in sorted(task_dir.glob("scene_*.json")):
        data = _load_json(scene_path)
        if not data or "counts" not in data:
            continue
        candidates.append(_table_entry(_blend_name(scene_path, data), data))

    if not candidates:
        return {"assigned": {}, "suggest_b1": None, "confirmed": False,
                "confidence": "none", "table": [], "note": "没有可用的 scene_*.json"}

    candidates.sort(key=lambda e: e["complexity"], reverse=True)
    assigned = {"sota": candidates[0]["file"]} if len(candidates) >= 2 else {}
    suggest_b1 = None

    if len(candidates) >= 2:
        rest = candidates[1:]
        # B1 的典型特征：曲线/字体/机位更多、分辨率不一定更大；B0 常是整块低模。
        def b1_score(e: dict) -> float:
            c = e["counts"]
            return c.get("CURVE", 0) * 3 + c.get("FONT", 0) * 2 + len(e["cams"]) * 2 + c.get("LIGHT", 0)

        suggest_b1 = max(rest, key=b1_score)["file"]

    return {
        "assigned": assigned,
        "suggest_b1": suggest_b1,
        "confirmed": False,
        "confidence": "suggest" if suggest_b1 else "none",
        "table": candidates,
        "note": "SOTA 按复杂度；B1 只是推荐，必须人工用页面同构图复核",
    }
