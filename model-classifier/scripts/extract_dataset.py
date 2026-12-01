#!/usr/bin/env python3
"""extract_dataset.py — 管线第 2 段：解压 ModelNet40.zip 到 data_raw/ModelNet40/ 并结构自检。

用法：
  python -I scripts/extract_dataset.py             # 解压（幂等：已解压直接跳过）+ 自检
  python -I scripts/extract_dataset.py --check     # 仅自检
"""
import argparse
import os
import sys
import zipfile
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP = os.path.join(ROOT, "data_raw", "ModelNet40.zip")
DEST = os.path.join(ROOT, "data_raw", "ModelNet40")
force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]


def find_root():
    """zip 内顶层目录即解压根（含 40 个类目录 + modelnet40_shape_names.txt）。"""
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
    tops = sorted(set(n.split("/")[0] for n in names))
    return tops[0] if len(tops) == 1 and tops[0] != "" else "", names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    force_utf8()

    if not os.path.exists(ZIP):
        print("[extract] 缺少 data_raw/ModelNet40.zip — 先运行 fetch_modelnet40.py")
        sys.exit(1)

    root, names = find_root()
    off_names = [n for n in names if n.endswith(".off")]
    print(f"[extract] zip 顶层: {root or '(根目录)'}，OFF 共 {len(off_names)}")

    if not args.check and not os.path.isdir(DEST):
        os.makedirs(DEST, exist_ok=True)
        print("[extract] 解压中（约 1.9GB，几分钟）…")
        with zipfile.ZipFile(ZIP) as z:
            z.extractall(DEST)
        print("[extract] 解压完成")

    # ---- 自检 ----
    train_dir = os.path.join(DEST, root) if root else DEST
    shape_names_file = os.path.join(train_dir, "modelnet40_shape_names.txt")
    classes = sorted(d for d in os.listdir(train_dir)
                     if os.path.isdir(os.path.join(train_dir, d)))
    counts = Counter()
    total = Counter()
    for c in classes:
        for split in ("train", "test"):
            d = os.path.join(train_dir, c, split)
            if os.path.isdir(d):
                n = len([f for f in os.listdir(d) if f.endswith(".off")])
                counts[(c, split)] = n
                total[split] += n
    print(f"[extract] 类别数 {len(classes)}，train {total['train']} / test {total['test']}")
    bad = {c: counts[(c, 'train')] for c in classes if counts[(c, 'train')] < 20}
    if len(classes) != 40 or total["train"] < 9000 or bad:
        print(f"[extract] 自检失败：类别 {len(classes)}，train {total['train']}，过少类别 {bad}")
        sys.exit(1)
    if os.path.exists(shape_names_file):
        with open(shape_names_file, encoding="utf-8") as f:
            names_list = [l.strip() for l in f if l.strip()]
        assert sorted(names_list) == classes, "shape_names 与目录不一致"
    print("[extract] 自检通过：40 类齐全，train/test 划分完整")
    print(f"[extract] 数据根: {train_dir}")


if __name__ == "__main__":
    main()
