#!/usr/bin/env python3
"""make_mock_assets.py — 联调用 mock 资产：80 个参数化几何 GLB + 点云包 + manifest。
格式与 build_showcase.py 输出完全一致；真实数据到位后重跑 build_showcase.py 即整体覆盖。

用法： python -I scripts/make_mock_assets.py
"""
import json
import os
import sys
import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_showcase import CLASS_EN, CLASS_ZH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(ROOT, "assets", "models")
POINT_N = 2048
force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]


def mock_mesh(seed):
    rng = np.random.default_rng(seed)
    kind = rng.integers(0, 4)
    if kind == 0:
        m = trimesh.creation.box(extents=rng.uniform(0.5, 1.4, 3))
    elif kind == 1:
        m = trimesh.creation.cylinder(radius=rng.uniform(0.3, 0.6),
                                      height=rng.uniform(0.8, 1.6), sections=24)
    elif kind == 2:
        m = trimesh.creation.icosphere(subdivisions=2, radius=rng.uniform(0.45, 0.8))
    else:
        m = trimesh.creation.cone(radius=rng.uniform(0.4, 0.7), height=rng.uniform(0.9, 1.6), sections=24)
    m.apply_translation([rng.uniform(-.3, .3), rng.uniform(0, .5), rng.uniform(-.3, .3)])
    return m


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    items, blobs = [], []
    n = 0
    for ci, cls in enumerate(CLASS_EN):
        for split in ("train", "test"):
            seed = ci * 100 + (split == "test") * 7
            m = mock_mesh(seed)
            # 展示归一（与 build_showcase 同规则）
            v = m.vertices.copy()
            v -= (v.min(0) + v.max(0)) / 2.0
            s = 2.0 / max((v.max(0) - v.min(0)).max(), 1e-8)
            v *= s
            m2 = trimesh.Trimesh(vertices=v, faces=m.faces, process=False)
            glb_name = f"{cls}__{split}_mock{n:04d}.glb"
            m2.export(os.path.join(MODELS_DIR, glb_name))
            # 点云
            pts, _ = trimesh.sample.sample_surface(m2, POINT_N, seed=seed)
            pts = pts - pts.mean(0)
            pts = pts / max(np.linalg.norm(pts, axis=1).max(), 1e-8)
            blobs.append(pts.astype(np.float32).tobytes())
            items.append({"i": n, "class": cls, "classZh": CLASS_ZH[cls], "split": split,
                          "id": f"mock{n:04d}", "glb": f"models/{glb_name}",
                          "tris": int(len(m2.faces)), "verts": int(len(m2.vertices)),
                          "decimated": False, "pOff": n, "pCount": POINT_N})
            n += 1
    with open(os.path.join(ROOT, "assets", "showcase_points.bin"), "wb") as f:
        for b in blobs:
            f.write(b)
    manifest = {"version": 1, "pointN": POINT_N, "source": "MOCK（联调数据，非 ModelNet40）",
                "classes": [{"en": c, "zh": CLASS_ZH[c]} for c in CLASS_EN], "items": items}
    with open(os.path.join(ROOT, "assets", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(f"[mock] 80 GLB + 点云包 + manifest 就绪（真实数据后由 build_showcase.py 覆盖）")


if __name__ == "__main__":
    main()
