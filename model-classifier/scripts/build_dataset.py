#!/usr/bin/env python3
"""build_dataset.py — 管线第 4 段：全量 12,311 个 OFF → 每模型表面积加权采样 1024 点
→ data_raw/cache/points1024.npz（float16 存储，训练时转 float32）。

用法：
  python -I scripts/build_dataset.py            # 全量构建（幂等）
  python -I scripts/build_dataset.py --check    # 仅校验
"""
import argparse
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I 下允许本地脚本导入
from pointlib import parse_off, sample_points, normalize_points

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data_raw", "ModelNet40", "ModelNet40")
CACHE = os.path.join(ROOT, "data_raw", "cache", "points1024.npz")
N_POINTS = 1024
EXPECTED_CLASSES = 40              # 微型探针可临时覆盖
force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]


def build():
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    classes = sorted(d for d in os.listdir(DATA) if os.path.isdir(os.path.join(DATA, d)))
    assert len(classes) == EXPECTED_CLASSES, f"类别数异常: {len(classes)}"

    X_tr, y_tr, id_tr, sd_tr = [], [], [], []
    X_te, y_te, id_te, sd_te = [], [], [], []
    t0 = time.time()
    row = 0
    for ci, cls in enumerate(classes):
        for split, X, y, ids, sds in (("train", X_tr, y_tr, id_tr, sd_tr),
                                      ("test", X_te, y_te, id_te, sd_te)):
            d = os.path.join(DATA, cls, split)
            for fn in sorted(f for f in os.listdir(d) if f.endswith(".off")):
                verts, faces = parse_off(os.path.join(d, fn))
                if len(faces) == 0 or len(verts) < 4:
                    print(f"  [warn] 跳过退化模型 {cls}/{split}/{fn}")
                    continue
                rng = np.random.default_rng(row)
                pts = normalize_points(sample_points(verts, faces, N_POINTS, rng))
                X.append(pts.astype(np.float16)); y.append(ci); ids.append(f"{cls}/{split}/{fn[:-4]}")
                sds.append(row)
                row += 1
        if (ci + 1) % 5 == 0 or ci == 39:
            el = time.time() - t0
            print(f"  [{ci+1}/40] {cls:12s} 累计 {row} 模型  {el:6.1f}s", flush=True)

    y_all = {"tr": np.array(y_tr, np.int16), "te": np.array(y_te, np.int16)}
    np.savez(CACHE,
             X_train=np.stack(X_tr), y_train=y_all["tr"],
             X_test=np.stack(X_te), y_test=y_all["te"],
             classes=np.array(classes), ids_train=np.array(id_tr), ids_test=np.array(id_te),
             seeds_train=np.array(sd_tr, np.int64), seeds_test=np.array(sd_te, np.int64))
    # ---- 自检 ----
    z = np.load(CACHE, allow_pickle=False)
    assert z["X_train"].shape == (len(y_tr), N_POINTS, 3)
    assert z["X_test"].shape == (len(y_te), N_POINTS, 3)
    per = [int((y_all["tr"] == i).sum()) for i in range(40)]
    print(f"[dataset] 完成: train {len(y_tr)} / test {len(y_te)}，用时 {(time.time()-t0)/60:.1f} min")
    print(f"[dataset] 每类 train min/max = {min(per)}/{max(per)}（ModelNet40 天然不均衡）")
    # 确定性抽检：按存档 seed 重采样应逐位一致（探针下标自适应规模）
    z = np.load(CACHE, allow_pickle=False)
    n_tr = len(z["y_train"])
    probes = sorted({min(100, n_tr - 1), min(5000, n_tr - 1), n_tr // 2})
    for probe in probes:
        f = z["ids_train"][probe].split("/")
        verts, faces = parse_off(os.path.join(DATA, f[0], f[1], f[2] + ".off"))
        rng = np.random.default_rng(int(z["seeds_train"][probe]))
        pts = normalize_points(sample_points(verts, faces, N_POINTS, rng))
        assert np.array_equal(pts.astype(np.float16), z["X_train"][probe]), f"确定性抽检失败 #{probe}"
    print("[dataset] 确定性抽检通过（seed=行号，可复现）")
    print(f"[dataset] 输出: {CACHE} ({os.path.getsize(CACHE)/1e6:.1f} MB)")


def check():
    z = np.load(CACHE, allow_pickle=False)
    n_tr, n_te = z["X_train"].shape[0], z["X_test"].shape[0]
    print(f"[dataset] check: train {n_tr} / test {n_te}, 点数 {z['X_train'].shape[1]}, "
          f"类别 {len(z['classes'])}")
    assert n_tr >= 9000 and n_te >= 2000 and z["X_train"].shape[1] == N_POINTS
    print("[dataset] check 通过")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    force_utf8()
    check() if args.check else build()
