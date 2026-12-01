#!/usr/bin/env python3
"""make_parity_fixture.py — numpy↔JS 前向一致性核验夹具。

取 manifest 前 3 个展示模型，各取 2048 点的 stride-2 子采样（1024 点，与 JS 端
demoClassify 完全同一规则），用 numpy 网络前向算出 40 类概率，存 assets/ai/parity_fixture.json。
浏览器端 window.__predictPoints(同一点) 输出应与夹具逐项一致（容差 1e-4）。

用法： python -I scripts/make_parity_fixture.py --check parity.json
"""
import argparse
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_pointnet import Net, load_exported, AI_DIR  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", help="浏览器导出的结果 JSON 路径（对照校验）")
    args = ap.parse_args()
    fixture = os.path.join(AI_DIR, "parity_fixture.json")

    if not args.check:
        net = Net(np.random.default_rng(40))
        load_exported(net, AI_DIR)
        with open(os.path.join(ROOT, "assets", "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)
        pts_all = np.fromfile(os.path.join(ROOT, "assets", "showcase_points.bin"), np.float32)
        pn = man["pointN"]
        cases = []
        for it in man["items"][:3]:
            seg = pts_all[it["pOff"] * pn * 3:(it["pOff"] + 1) * pn * 3].reshape(pn, 3)
            pts1024 = seg[::2].copy()
            logits = net.fwd(pts1024[None, ...], train=False)
            p = np.exp(logits[0] - logits[0].max())
            p = p / p.sum()
            cases.append({"item": it["i"], "class": it["class"],
                          "probs": [round(float(x), 7) for x in p]})
        with open(fixture, "w", encoding="utf-8") as f:
            json.dump({"cases": cases}, f, ensure_ascii=False, indent=1)
        print(f"[parity] 夹具写入 {fixture}（{len(cases)} 例）")
        return

    with open(args.check, encoding="utf-8") as f:
        js = json.load(f)
    with open(fixture, encoding="utf-8") as f:
        fx = json.load(f)
    worst = 0.0
    for c_fx, c_js in zip(fx["cases"], js["cases"]):
        assert c_fx["item"] == c_js["item"], "样例顺序不一致"
        d = max(abs(a - b) for a, b in zip(c_fx["probs"], c_js["probs"]))
        worst = max(worst, d)
        agree = int(np.argmax(c_fx["probs"])) == int(np.argmax(c_js["probs"]))
        print(f"  item {c_fx['item']:2d} ({c_fx['class']:10s}) max|Δp|={d:.2e} top1一致={agree}")
    assert worst < 1e-4, f"前向不一致: {worst}"
    print(f"[parity] 通过：numpy 与 JS 前向最大概率偏差 {worst:.2e} < 1e-4")


if __name__ == "__main__":
    main()
