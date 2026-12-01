#!/usr/bin/env python3
"""build_showcase.py — 管线第 3 段：每类选 2 个代表模型（train 1 + test 1，面数贴近类中位数）
→ 导出展示 GLB（assets/models/）+ AI 点云包（assets/showcase_points.bin）+ assets/manifest.json。

用法：
  python -I scripts/build_showcase.py            # 全量重建（幂等）
  python -I scripts/build_showcase.py --check    # 仅校验既有产物
"""
import argparse
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I 下允许本地脚本导入
from pointlib import parse_off, sample_points, normalize_points, decimate_cluster

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data_raw", "ModelNet40", "ModelNet40")
MODELS_DIR = os.path.join(ROOT, "assets", "models")
POINT_N = 2048
MAX_TRIS = 30_000        # 超过则网格减面（展示用途）
DECIMATE_TARGET = 15_000
SEED = 40

CLASS_ZH = {
    "airplane": "飞机", "bathtub": "浴缸", "bed": "床", "bench": "长凳", "bookshelf": "书架",
    "bottle": "瓶子", "bowl": "碗", "car": "汽车", "chair": "椅子", "cone": "圆锥",
    "cup": "杯子", "curtain": "窗帘", "desk": "书桌", "door": "门", "dresser": "五斗柜",
    "flower_pot": "花盆", "glass_box": "玻璃柜", "guitar": "吉他", "keyboard": "键盘",
    "lamp": "台灯", "laptop": "笔记本", "mantel": "壁炉架", "monitor": "显示器",
    "night_stand": "床头柜", "person": "人形", "piano": "钢琴", "plant": "盆栽",
    "radio": "收音机", "range_hood": "抽油烟机", "sink": "水槽", "sofa": "沙发",
    "stairs": "楼梯", "stool": "凳子", "table": "桌子", "tent": "帐篷", "toilet": "马桶",
    "tv_stand": "电视柜", "vase": "花瓶", "wardrobe": "衣柜", "xbox": "游戏主机",
}

CLASS_EN = list(CLASS_ZH.keys())   # ModelNet40 官方 shape_names 顺序（build() 内断言）
EXPECTED_CLASSES = 40              # 微型探针可临时覆盖

force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]


def face_count_probe(path):
    """只读文件头取面数（供代表模型挑选，避免全量解析）。"""
    with open(path, "rb") as f:
        head = f.read(256).decode("ascii", "replace").split()
    if head and head[0] == "OFF":
        if len(head) >= 4:
            return int(head[2])
        # "OFF" 独行：补读
        with open(path, "rb") as f2:
            more = f2.read(256).decode("ascii", "replace").split()
        return int(more[2])
    return int(head[1])


def pick_representative(paths):
    """选面数最贴近类中位数的模型（复杂度有代表性且确定性）。"""
    counts = [(p, face_count_probe(p)) for p in paths]
    med = sorted(c for _, c in counts)[len(counts) // 2]
    best = min(counts, key=lambda t: (abs(t[1] - med), t[0]))
    return best


def load_for_display(path):
    verts, faces = parse_off(path)
    decimated = False
    if len(faces) > MAX_TRIS:
        verts, faces = decimate_cluster(verts, faces, DECIMATE_TARGET, seed=SEED)
        decimated = True
    # 展示归一：中心归零 + 最长边 = 2（JS 展台直接用）
    v = verts.astype(np.float64)
    v -= (v.min(0) + v.max(0)) / 2.0
    s = 2.0 / max((v.max(0) - v.min(0)).max(), 1e-8)
    v *= s
    return v.astype(np.float32), faces, decimated


def build():
    os.makedirs(MODELS_DIR, exist_ok=True)
    classes = sorted(d for d in os.listdir(DATA) if os.path.isdir(os.path.join(DATA, d)))
    assert len(classes) == EXPECTED_CLASSES, f"类别数异常: {len(classes)}"
    assert sorted(classes) == sorted(CLASS_EN), "CLASS_EN 常量与数据目录不一致"

    items, blobs = [], []
    print(f"[showcase] {EXPECTED_CLASSES} 类 × (train 1 + test 1) = {EXPECTED_CLASSES * 2} 个展示模型")
    for ci, cls in enumerate(classes):
        for split in ("train", "test"):
            d = os.path.join(DATA, cls, split)
            paths = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".off")]
            path, n_faces = pick_representative(paths)
            mid = os.path.basename(path).replace(".off", "")
            verts, faces, dec = load_for_display(path)
            rng = np.random.default_rng(SEED * 1000 + ci * 2 + (split == "test"))
            pts = normalize_points(sample_points(verts, faces, POINT_N, rng))
            glb_name = f"{cls}__{split}_{mid[:8]}.glb"
            glb_path = os.path.join(MODELS_DIR, glb_name)
            import trimesh
            m = trimesh.Trimesh(vertices=verts.astype(np.float64), faces=faces, process=False)
            m.export(glb_path)
            blobs.append(pts.astype(np.float32).tobytes())
            items.append({
                "i": len(items), "class": cls, "classZh": CLASS_ZH.get(cls, cls),
                "split": split, "id": mid, "glb": f"models/{glb_name}",
                "tris": int(len(faces)), "verts": int(len(verts)),
                "decimated": dec, "pOff": len(blobs) - 1,
                "pCount": POINT_N,
            })
            flag = " (减面)" if dec else ""
            print(f"  [{ci+1:2d}/40] {cls:12s} {split:5s} {mid[:12]}… tris={len(faces):6d}{flag}")

    bin_path = os.path.join(ROOT, "assets", "showcase_points.bin")
    os.makedirs(os.path.dirname(bin_path), exist_ok=True)
    with open(bin_path, "wb") as f:
        for b in blobs:
            f.write(b)
    manifest = {
        "version": 1, "pointN": POINT_N,
        "source": "Princeton ModelNet40 (modelnet.cs.princeton.edu)",
        "classes": [{"en": c, "zh": CLASS_ZH.get(c, c)} for c in classes],
        "items": items,
    }
    with open(os.path.join(ROOT, "assets", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    # ---- 自检 ----
    assert len(items) == EXPECTED_CLASSES * 2
    assert os.path.getsize(bin_path) == len(items) * POINT_N * 3 * 4, "点云包大小不符"
    offs = [it["pOff"] for it in items]
    assert offs == list(range(len(items))), "点云偏移不连续"
    chk = items[len(items) // 3]
    m2 = trimesh.load(os.path.join(MODELS_DIR, os.path.basename(chk["glb"])), force="mesh")
    assert abs(len(m2.faces) - chk["tris"]) <= 2, f"GLB 回读面数不符 {chk['glb']}"
    print(f"[showcase] 自检通过：{len(items)} GLB + {os.path.getsize(bin_path)/1e6:.2f}MB 点云包 + manifest")


def check():
    with open(os.path.join(ROOT, "assets", "manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    assert len(man["items"]) == 80
    missing = [it["glb"] for it in man["items"]
               if not os.path.exists(os.path.join(ROOT, "assets", it["glb"]))]
    assert not missing, f"缺 GLB: {missing[:3]}"
    size = os.path.getsize(os.path.join(ROOT, "assets", "showcase_points.bin"))
    assert size == len(man["items"]) * man["pointN"] * 12
    print(f"[showcase] check 通过：{len(man['items'])} 项，点云包 {size/1e6:.2f}MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    force_utf8()
    check() if args.check else build()
