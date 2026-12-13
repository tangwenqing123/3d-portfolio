# -*- coding: utf-8 -*-
"""数据模型：一道题在磁盘上的可观察状态。"""
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Task:
    id: str
    path: Path
    group: str
    prompt_file: Path | None = None
    ref_views: int = 0
    screenshots: int = 0
    blends: list[Path] = field(default_factory=list)
    shots: int = 0
    scripts: int = 0
    artifacts: dict[str, bool] = field(default_factory=dict)
    state: str = "empty"
    grade: str | None = None
    title: str = ""
    updated: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "path": str(self.path),
            "group": self.group,
            "prompt_file": str(self.prompt_file) if self.prompt_file else None,
            "ref_views": self.ref_views,
            "screenshots": self.screenshots,
            "blends": [b.name for b in self.blends],
            "shots": self.shots,
            "scripts": self.scripts,
            "artifacts": self.artifacts,
            "state": self.state,
            "grade": self.grade,
            "title": self.title,
            "updated": self.updated,
        }
