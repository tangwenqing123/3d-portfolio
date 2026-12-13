# -*- coding: utf-8 -*-
"""取件：从 Xpert token 的 task-assets 复制三份工程副本，按体积命名。"""
import hashlib
import json
import shutil
from pathlib import Path


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def plan_ingest(token_dir: Path, task_dir: Path) -> list[dict]:
    assets = sorted((token_dir / "task-assets").glob("*.blend"), key=lambda p: (p.stat().st_size, p.name))
    plan: list[dict] = []
    used: dict[str, int] = {}
    for src in assets:
        size = src.stat().st_size
        kb = max(1, round(size / 1024))
        sha = _sha256(src)
        base = f"Z_{kb}k.blend"
        used[base] = used.get(base, 0) + 1
        name = base if used[base] == 1 else f"Z_{kb}k_{sha[:8]}.blend"
        plan.append({
            "src": str(src),
            "dst": str(task_dir / name),
            "file": name,
            "kb": kb,
            "size": size,
            "sha8": sha[:8],
            "sha256": sha,
        })
    return plan


def apply_ingest(plan: list[dict], task_dir: Path, force: bool = False) -> list[dict]:
    pipe = task_dir / "_pipe"
    pipe.mkdir(parents=True, exist_ok=True)
    assets = []
    for item in plan:
        dst = Path(item["dst"])
        if force or not dst.exists():
            shutil.copy2(item["src"], dst)
        assets.append({
            "file": item["file"],
            "kb": item["kb"],
            "size": item["size"],
            "sha8": item["sha8"],
            "src": Path(item["src"]).name,
            "reused": dst.exists() and not force,
        })
    data = {"assets": assets}
    (pipe / "ingest.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return assets
