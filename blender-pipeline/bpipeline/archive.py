# -*- coding: utf-8 -*-
"""归档计划：题目录 -> 人评留档/<日期>/<题号>，先出计划再执行。"""
import re
from pathlib import Path

TOP_FILES = ("七维正文.md", "本题事实表.json", "本题.txt", "提交回执.md")
DATA_GLOBS = ("scene_*.json", "bbox_*.json", "focus_*.json")
DIRS = ("shots", "scripts")


def _date_from_path(task_dir: Path) -> str:
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(task_dir.parent))
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return "unknown-date"


def build_archive_plan(task_dir: Path, archive_root: Path) -> dict:
    task_id = task_dir.name
    date = _date_from_path(task_dir)
    dst_root = archive_root / date / task_id
    files: list[dict] = []

    def add(src: Path, dst: Path):
        if src.is_file() and src.name != "_pipe":
            files.append({"src": str(src), "dst": str(dst),
                          "action": "skip" if dst.exists() and dst.stat().st_size == src.stat().st_size else "copy"})

    for name in TOP_FILES:
        add(task_dir / name, dst_root / name)
    add(task_dir / f"{task_id}.txt", dst_root / "题目Prompt.txt")
    for blend in sorted(task_dir.glob("*.blend")):
        add(blend, dst_root / blend.name)
    for pattern in DATA_GLOBS:
        for src in sorted(task_dir.glob(pattern)):
            add(src, dst_root / src.name)
    for dirname in DIRS:
        src_dir = task_dir / dirname
        if not src_dir.is_dir():
            continue
        for src in sorted(src_dir.rglob("*")):
            if src.is_file() and "cache_extra" not in src.parts:
                add(src, dst_root / dirname / src.relative_to(src_dir))

    return {"task_id": task_id, "date": date, "dst_root": str(dst_root), "files": files}
