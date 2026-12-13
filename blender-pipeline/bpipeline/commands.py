# -*- coding: utf-8 -*-
"""命令构造与证据路径审计，不执行任何渲染。"""
import re
from pathlib import Path

WINDOWS_ABS_RE = re.compile(r"[A-Za-z]:\\[^\s，。；、（）【】]+")


def build_render_command(blender: Path, blend: Path, script: Path, out_dir: Path,
                         prefix: str, cameras: list[str]) -> list[str]:
    return [
        str(blender), "-b", str(blend),
        "--python", str(script), "--", str(out_dir), prefix,
        *cameras,
    ]


def find_screenshot_paths(text: str) -> list[dict]:
    seen: set[str] = set()
    result: list[dict] = []
    for raw in WINDOWS_ABS_RE.findall(text):
        path = raw.rstrip(".,;:)\"'")
        if path in seen:
            continue
        seen.add(path)
        result.append({"path": path, "exists": Path(path).exists()})
    return result
