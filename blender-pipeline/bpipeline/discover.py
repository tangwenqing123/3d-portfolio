# -*- coding: utf-8 -*-
"""只读盘点：扫描白膜接单目录，归一化每道题的状态。"""
import re
from pathlib import Path

from .model import Task

TASK_ID_RE = re.compile(r"^\d{15,20}$")
DELIVERABLES = ("七维正文.md", "本题事实表.json", "本题.txt", "提交回执.md")


def _task_dirs(root: Path):
    for d in sorted(root.rglob("*")):
        if d.is_dir() and TASK_ID_RE.match(d.name):
            yield d


def _count_images(path: Path) -> int:
    if not path.is_dir():
        return 0
    return sum(1 for p in path.rglob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg"})


def _read_title(path: Path) -> str:
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("# "):
                return line.lstrip("#").strip()
    except OSError:
        pass
    return ""


def _count_ref_views(text: str) -> int:
    images = text.count("<image>")
    m = re.search(r"(\d+)\s*张参考图", text)
    if not m:
        m = re.search(r"(\d+)\s*attached\s+views", text, re.I)
    return max(images, int(m.group(1)) if m else 0)


def _read_grade(text: str) -> str | None:
    m = re.search(r"总评[:：]\s*(-1|0|1)\b", text)
    return m.group(1) if m else None


def _classify(task: Task) -> str:
    present = sum(1 for k in ("七维正文.md", "本题事实表.json", "提交回执.md") if task.artifacts.get(k))
    if present == 3:
        return "complete"
    if present:
        return "review_partial"
    if task.blends or any(Path(x).exists() for x in [task.path / "scene_b1.json", task.path / "bbox_b1.json"]):
        return "in_progress"
    if task.prompt_file and task.screenshots:
        return "materials"
    if task.prompt_file:
        return "prompt_only"
    return "empty"


def scan_root(root: Path) -> list[Task]:
    """扫描一个素材根目录，返回题目列表（按目录序）。"""
    tasks: list[Task] = []
    for d in _task_dirs(root):
        prompt = d / f"{d.name}.txt"
        if not prompt.exists():
            prompt = None

        blends = sorted(d.glob("*.blend"))
        screenshots = len(list(d.glob("ScreenShot_*.png")))
        shots = _count_images(d / "shots")
        scripts = 0
        if (d / "scripts").is_dir():
            scripts = sum(1 for p in (d / "scripts").rglob("*.py") if p.is_file())

        ref_views = 0
        if prompt:
            try:
                ref_views = _count_ref_views(prompt.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                ref_views = 0

        artifacts = {name: (d / name).exists() for name in DELIVERABLES}
        grade = None
        title = ""
        if artifacts["七维正文.md"]:
            text = (d / "七维正文.md").read_text(encoding="utf-8", errors="ignore")
            grade = _read_grade(text)
            title = _read_title(d / "七维正文.md")

        updated = max((p.stat().st_mtime for p in d.rglob("*") if p.is_file()), default=0.0)

        task = Task(
            id=d.name,
            path=d,
            group=str(d.parent.relative_to(root)).replace("\\", "/"),
            prompt_file=prompt,
            ref_views=ref_views,
            screenshots=screenshots,
            blends=blends,
            shots=shots,
            scripts=scripts,
            artifacts=artifacts,
            grade=grade,
            title=title,
            updated=updated,
        )
        task.state = _classify(task)
        tasks.append(task)
    return tasks
