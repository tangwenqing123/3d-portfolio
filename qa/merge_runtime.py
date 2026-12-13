#!/usr/bin/env python3
"""合并逐项目 runtime 结果 → qa/out/runtime.json。

用法：python -I qa/merge_runtime.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "out"
PROJECTS = {"city-roam", "parts-showcase", "model-classifier", "resource-hub",
            "3d-scene-knowledge-graph"}

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    files = sorted(OUT.glob("runtime-*.json"))
    merged = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "environment": None,
        "facts": {},
        "projects": {},
        "checks": [],
        "summary": {},
    }
    seen = set()
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        if merged["environment"] is None:
            merged["environment"] = d.get("environment")
        merged["facts"].update(d.get("facts", {}))
        merged["projects"].update(d.get("projects", {}))
        for c in d.get("checks", []):
            if c["id"] not in seen:
                seen.add(c["id"])
                merged["checks"].append(c)
        print(f"merged {f.name}: projects={list(d.get('projects', {}))}")

    missing = PROJECTS - set(merged["projects"])
    if missing:
        raise SystemExit(f"缺少项目 runtime 结果: {sorted(missing)}")

    checks = merged["checks"]
    merged["summary"] = {
        "checks": len(checks),
        "pass": sum(1 for c in checks if c["status"] == "pass"),
        "partial": sum(1 for c in checks if c["status"] == "partial"),
        "fail": sum(1 for c in checks if c["status"] == "fail"),
        "not_verified": sum(1 for c in checks if c["status"] == "not_verified"),
    }
    (OUT / "runtime.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    print(json.dumps(merged["summary"], ensure_ascii=False, indent=2))
    for c in checks:
        if c["status"] == "fail":
            print(f"[{c['severity']}] {c['id']} {c['title']} :: {c['evidence'][:160]}")


if __name__ == "__main__":
    main()
