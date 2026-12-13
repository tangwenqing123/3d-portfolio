# -*- coding: utf-8 -*-
"""渲染计划：拼出 render_named.py 的命令，默认只打印不执行。"""
import json
from pathlib import Path

from .commands import build_render_command


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _cameras_from_scene(task_dir: Path, blend_name: str, role: dict) -> list[str]:
    stem = Path(blend_name).stem
    candidates = [task_dir / "scene_b1.json", task_dir / f"scene_{stem}.json"]
    for path in candidates:
        if path.exists():
            data = _load(path)
            cams = [o["name"] for o in data.get("objects", []) if o.get("type") == "CAMERA"]
            if cams:
                return cams
    for entry in role.get("table", []):
        if entry.get("file") == blend_name:
            return [c["name"] for c in entry.get("cams", []) if c.get("name")]
    return []


def plan_render(task_dir: Path, role: dict, script: Path, out_dir: Path,
                prefix: str, blender: Path, cameras: list[str] | None = None) -> dict:
    blend_name = (role.get("assigned") or {}).get("b1")
    if not blend_name:
        raise ValueError("role.json 里没有已确认的 B1，请先 role --confirm")
    blend_path = task_dir / blend_name
    if not blend_path.exists():
        raise FileNotFoundError(f"B1 工程不存在：{blend_path}")

    cams = cameras or _cameras_from_scene(task_dir, blend_name, role)
    if not cams:
        raise ValueError("没有可用机位：scene_*.json 里没有 CAMERA，role.json 也没有机位表")

    command = build_render_command(blender, blend_path, script, out_dir, prefix, cams)
    return {
        "blend": blend_name,
        "blend_path": str(blend_path),
        "cameras": cams,
        "command": command,
        "out_dir": str(out_dir),
    }
