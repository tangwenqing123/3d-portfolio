# -*- coding: utf-8 -*-
"""默认路径与配置加载。"""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULTS = {
    "sources": [r"C:\Users\25714\Desktop\白膜接单"],
    "archive_root": r"C:\Users\25714\Desktop\资料库_测评出题与3D标准\人评留档",
    "skill_root": r"C:\Users\25714\Doubao\skills\blender-human-eval",
    "render_script": str(PROJECT_ROOT / "scripts" / "render_named.py"),
    "blender": r"D:\04_工具\Blender\5.0.0\blender.exe",
    "state_dir": str(PROJECT_ROOT / "state"),
    "report_dir": str(PROJECT_ROOT / "report"),
}


def load_config(path: Path | None = None) -> dict:
    data = dict(DEFAULTS)
    if path and Path(path).exists():
        data.update(json.loads(Path(path).read_text(encoding="utf-8")))
    return data
