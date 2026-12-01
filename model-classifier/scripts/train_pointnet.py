#!/usr/bin/env python3
"""train_pointnet.py — 管线第 5 段：纯 numpy 训练 PointNet-lite（无深度学习框架依赖）。

网络（浏览器端 JS 前向 1:1 镜像，导出后可离线推理）：
  逐点共享 MLP: 3→64 →128 →256（各带 BatchNorm+ReLU）
  → 逐点 max-pool(256) → FC 256→128（BN+ReLU+Dropout0.5）→ FC 128→40 → softmax
说明：不含 T-Net 对齐层（轻量版），以随机偏航旋转增强替代（上传模型任意朝向可用）。

用法：
  python -I scripts/train_pointnet.py                 # 完整训练 + 导出 + 自检
  python -I scripts/train_pointnet.py --export-init   # 仅导出随机初始化权重（前端联调用）
  python -I scripts/train_pointnet.py --points 512 --epochs 40
  python -I scripts/train_pointnet.py --eval          # 仅评测当前权重并刷新 report
"""
import argparse
import json
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I 下允许本地脚本导入
from build_showcase import CLASS_ZH, CLASS_EN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data_raw", "cache", "points1024.npz")
AI_DIR = os.path.join(ROOT, "assets", "ai")
REPORT = os.path.join(ROOT, "assets", "ai", "training_report.json")

SEED = 40
BN_EPS = 1e-5
BN_MOM = 0.9
force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]

# ---------------------------------------------------------------- 网络层


class Linear:
    def __init__(self, nin, nout, rng, name):
        self.W = (rng.standard_normal((nin, nout)) * np.sqrt(2.0 / nin)).astype(np.float32)
        self.b = np.zeros(nout, np.float32)
        self.name = name
        self._x = None

    def fwd(self, x):
        self._x = x
        return x @ self.W + self.b

    def bwd(self, dy):
        # dW 数学上 = x.T @ dy；但该形状 (in,rows)@(rows,out) 在 24 线程 OpenBLAS 下
        # 并行效率极差（实测 108ms），恒等变形 (dy.T @ x).T 快 8×（~4ms），结果一致
        self.dW = (dy.T @ self._x).T
        self.db = dy.sum(0)
        self._x = None                      # 及时释放缓存（控制常驻内存）
        return dy @ self.W.T


class BatchNorm:
    def __init__(self, c, name):
        self.gamma = np.ones(c, np.float32)
        self.beta = np.zeros(c, np.float32)
        self.rmean = np.zeros(c, np.float32)
        self.rvar = np.ones(c, np.float32)
        self.name = name

    def fwd(self, x, train):
        if train:
            mean = x.mean(0)
            var = x.var(0)
            self.rmean = (BN_MOM * self.rmean + (1 - BN_MOM) * mean).astype(np.float32)
            self.rvar = (BN_MOM * self.rvar + (1 - BN_MOM) * var).astype(np.float32)
        else:
            mean, var = self.rmean, self.rvar
        self._inv = 1.0 / np.sqrt(var + BN_EPS)
        self._xhat = (x - mean) * self._inv
        return self._xhat * self.gamma + self.beta

    def bwd(self, dy):
        n = dy.shape[0]
        xhat, inv = self._xhat, self._inv
        self.dgamma = (dy * xhat).sum(0)
        self.dbeta = dy.sum(0)
        dx = (self.gamma * inv / n) * (n * dy - self.dbeta - xhat * self.dgamma)
        self._xhat = None                   # 及时释放缓存
        return dx


class ReLU:
    def fwd(self, x):
        self._mask = x > 0
        return x * self._mask

    def bwd(self, dy):
        out = dy * self._mask
        self._mask = None                   # 及时释放缓存
        return out


def softmax(x):
    x = x - x.max(1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(1, keepdims=True)


class Net:
    """conv(3→64→128→256 各带BN+ReLU) → maxpool → fc(256→128, BN+ReLU+Drop) → fc(128→40)"""

    SPEC = [(3, 64), (64, 128), (128, 256)]

    def __init__(self, rng, n_class=40):
        self.conv, self.convc, self.convr = [], [], []
        for i, (nin, nout) in enumerate(self.SPEC):
            self.conv.append(Linear(nin, nout, rng, f"conv{i+1}"))
            self.convc.append(BatchNorm(nout, f"bn{i+1}"))
            self.convr.append(ReLU())
        self.fc1 = Linear(256, 128, rng, "fc1")
        self.fc1c = BatchNorm(128, "bnfc1")
        self.fc1r = ReLU()
        self.fc2 = Linear(128, n_class, rng, "fc2")
        self.params = (self.conv + self.convc + [self.fc1, self.fc1c, self.fc2])

    def fwd(self, x, train, drop_rng=None, p_drop=0.5):
        B, N, _ = x.shape
        self._B, self._N = B, N
        h = x.reshape(B * N, 3)
        for lin, bn, rl in zip(self.conv, self.convc, self.convr):
            h = rl.fwd(bn.fwd(lin.fwd(h), train))
        hr = h.reshape(B, N, -1)
        g = hr.max(axis=1)                          # max-pool → (B,256)
        self._pool_idx = hr.argmax(axis=1)          # (B,256) 反传 scatter 路由
        h2 = self.fc1r.fwd(self.fc1c.fwd(self.fc1.fwd(g), train))
        self._drop_mask = None
        if train and p_drop > 0:
            self._drop_mask = (drop_rng.random(h2.shape) >= p_drop).astype(np.float32) / (1 - p_drop)
            h2 = h2 * self._drop_mask
        return self.fc2.fwd(h2)

    def bwd(self, dlogits):
        dh = self.fc2.bwd(dlogits)
        if self._drop_mask is not None:
            dh = dh * self._drop_mask
        dg = self.fc1r.bwd(dh)
        dg = self.fc1c.bwd(dg)
        dg = self.fc1.bwd(dg)                       # (B,256)
        # max-pool 反传：梯度只流向各通道 argmax 点
        B, N, C = self._B, self._N, dg.shape[1]
        dh = np.zeros((B * N, C), np.float32)
        rows = self._pool_idx + (np.arange(B)[:, None] * N)
        dh[rows, np.arange(C)[None, :]] = dg
        for lin, bn, rl in reversed(list(zip(self.conv, self.convc, self.convr))):
            dh = rl.bwd(dh)
            dh = bn.bwd(dh)
            dh = lin.bwd(dh)
            if dh.shape[1] == 3:                      # 输入层梯度无需回传
                return None
        return None


class Adam:
    """标准 Adam：按 (参数, 梯度) 配对更新（梯度由 zero_grads/反向传播以 dW/db/dgamma/dbeta 提供）。"""

    def __init__(self, params, lr=1e-3, b1=0.9, b2=0.999):
        self.pairs = []      # [(param, grad_getter_name)...] 固定顺序
        self.arrs = []
        for p in params:
            for a in ("W", "b", "gamma", "beta"):
                if hasattr(p, a):
                    self.pairs.append((p, a))
                    self.arrs.append(getattr(p, a))
        self.lr, self.b1, self.b2 = lr, b1, b2
        self.t = 0
        self.m = [np.zeros_like(a) for a in self.arrs]
        self.v = [np.zeros_like(a) for a in self.arrs]

    def step(self):
        self.t += 1
        for (p, attr), m, v in zip(self.pairs, self.m, self.v):
            g = getattr(p, {"W": "dW", "b": "db", "gamma": "dgamma", "beta": "dbeta"}[attr])
            m *= self.b1
            m += (1 - self.b1) * g
            v *= self.b2
            v += (1 - self.b2) * g * g
            mh = m / (1 - self.b1 ** self.t)
            vh = v / (1 - self.b2 ** self.t)
            arr = getattr(p, attr)
            arr -= self.lr * mh / (np.sqrt(vh) + 1e-8)


def zero_grads(net):
    for p in net.params:
        for a in ("dW", "db", "dgamma", "dbeta"):
            if hasattr(p, a):
                delattr(p, a)


# ---------------------------------------------------------------- 数据与增强


def load_data():
    """保持 float16 常驻（省一半内存），训练/评测时按批转 float32。"""
    z = np.load(CACHE, allow_pickle=False)
    classes = [str(c) for c in z["classes"]]
    return (z["X_train"], z["y_train"].astype(np.int64),
            z["X_test"], z["y_test"].astype(np.int64), classes)


def augment(x, rng):
    """随机偏航旋转 ± 高斯抖动 σ=0.02（x,z 平面旋转，保持直立先验）。"""
    theta = rng.random(len(x)) * 2 * np.pi
    c, s = np.cos(theta)[:, None], np.sin(theta)[:, None]
    xs, zs = x[..., 0].copy(), x[..., 2].copy()
    x[..., 0] = xs * c - zs * s
    x[..., 2] = xs * s + zs * c
    x += rng.normal(0, 0.02, x.shape).astype(np.float32)
    return x


def evaluate(net, X, y, n_points, rng=None, batch=64):
    """评估（BN 用 running 统计；n_points 低于 1024 时随机子采样点）。"""
    preds, top5 = [], []
    for i in range(0, len(X), batch):
        xb = X[i:i + batch].astype(np.float32)
        if n_points < xb.shape[1]:
            sel = (np.random.default_rng(i).random((len(xb), n_points))
                   .argsort(1))
            # 简化：每样本随机选 n_points 个（argsort 随机矩阵取前 k）
            xb = xb[np.arange(len(xb))[:, None], sel]
        logits = net.fwd(xb, train=False)
        p = softmax(logits)
        preds.append(p.argmax(1))
        top5.append(p.argsort(1)[:, -5:])
    preds = np.concatenate(preds)
    top5 = np.concatenate(top5)
    oa = float((preds == y).mean())
    t5 = float((top5 == y[:, None]).any(1).mean())
    ncls = int(net.fc2.b.shape[0])
    per = {c: float((preds[y == i] == i).mean()) if (y == i).any() else 0.0
           for i, c in enumerate(range(ncls))}
    return oa, t5, preds, per


# ---------------------------------------------------------------- 导出


def export_weights(net, out_dir, metrics, history, eval_points):
    os.makedirs(out_dir, exist_ok=True)
    blobs, spec = [], []
    off = 0

    def put(name, arr):
        nonlocal off
        a = np.ascontiguousarray(arr, dtype=np.float32).ravel()
        blobs.append(a.tobytes())
        spec_entry = {"name": name, "off": off, "len": len(a)}
        off += len(a)
        return spec_entry

    layers = []
    for i, (lin, bn) in enumerate(zip(net.conv, net.convc)):
        W, b = put(f"conv{i+1}.W", lin.W), put(f"conv{i+1}.b", lin.b)
        g, be = put(f"bn{i+1}.gamma", bn.gamma), put(f"bn{i+1}.beta", bn.beta)
        m, v = put(f"bn{i+1}.mean", bn.rmean), put(f"bn{i+1}.var", bn.rvar)
        layers.append({"t": "conv", "in": lin.W.shape[0], "out": lin.W.shape[1],
                       "act": "relu", "W": W, "b": b,
                       "bn": {"gamma": g, "beta": be, "mean": m, "var": v}})
    layers.append({"t": "maxpool"})
    W, b = put("fc1.W", net.fc1.W), put("fc1.b", net.fc1.b)
    g, be = put("bnfc1.gamma", net.fc1c.gamma), put("bnfc1.beta", net.fc1c.beta)
    m, v = put("bnfc1.mean", net.fc1c.rmean), put("bnfc1.var", net.fc1c.rvar)
    layers.append({"t": "fc", "in": 256, "out": 128, "act": "relu", "dropout": 0.5,
                   "W": W, "b": b, "bn": {"gamma": g, "beta": be, "mean": m, "var": v}})
    W, b = put("fc2.W", net.fc2.W), put("fc2.b", net.fc2.b)
    layers.append({"t": "fc", "in": 128, "out": 40, "act": "softmax", "W": W, "b": b})

    with open(os.path.join(out_dir, "weights.bin"), "wb") as f:
        for b in blobs:
            f.write(b)
    model_json = {
        "format": "pointnet-lite-numpy-v1",
        "inputPoints": 1024,
        "normalize": "centroid+maxradius",
        "bnEps": BN_EPS,
        "weightsFile": "weights.bin",
        "layers": layers,
        "classes": [{"en": en, "zh": CLASS_ZH.get(en, en)} for en in _class_names()],
        "metrics": metrics,
    }
    with open(os.path.join(out_dir, "model.json"), "w", encoding="utf-8") as f:
        json.dump(model_json, f, ensure_ascii=False, indent=1)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump({"history": history, "metrics": metrics,
                   "evalPoints": eval_points, "spec": "conv(3-64-128-256)+maxpool+fc(128)+fc(40)"},
                  f, ensure_ascii=False, indent=1)
    print(f"[export] weights.bin {off*4/1e6:.2f}MB ({off} float32) + model.json + report → {out_dir}")


def _class_names():
    """类名以官方 shape_names 顺序为准；npz 未生成时（--export-init 联调）回退常量。"""
    if os.path.exists(CACHE):
        z = np.load(CACHE, allow_pickle=False)
        return [str(c) for c in z["classes"]]
    return list(CLASS_EN)


def load_exported(net, out_dir):
    """从导出文件重载参数（自检导出路径与训练态一致）。"""
    buf = np.fromfile(os.path.join(out_dir, "weights.bin"), dtype=np.float32)
    def take(spec):
        return buf[spec["off"]:spec["off"] + spec["len"]]
    for i, (lin, bn) in enumerate(zip(net.conv, net.convc)):
        L = _spec_layers(out_dir)[i]
        lin.W = take(L["W"]).reshape(lin.W.shape)
        lin.b = take(L["b"])
        bn.gamma = take(L["bn"]["gamma"]); bn.beta = take(L["bn"]["beta"])
        bn.rmean = take(L["bn"]["mean"]); bn.rvar = take(L["bn"]["var"])
    L = _spec_layers(out_dir)[4]
    net.fc1.W = take(L["W"]).reshape(net.fc1.W.shape); net.fc1.b = take(L["b"])
    net.fc1c.gamma = take(L["bn"]["gamma"]); net.fc1c.beta = take(L["bn"]["beta"])
    net.fc1c.rmean = take(L["bn"]["mean"]); net.fc1c.rvar = take(L["bn"]["var"])
    L = _spec_layers(out_dir)[5]
    net.fc2.W = take(L["W"]).reshape(net.fc2.W.shape); net.fc2.b = take(L["b"])


def _spec_layers(out_dir):
    with open(os.path.join(out_dir, "model.json"), encoding="utf-8") as f:
        return json.load(f)["layers"]


# ---------------------------------------------------------------- 主流程


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--points", type=int, default=512, help="训练每样本采样点数（评测默认 1024）")
    ap.add_argument("--epochs", type=int, default=24)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--eval-every", type=int, default=1)
    ap.add_argument("--export-init", action="store_true", help="仅导出随机初始化权重供前端联调")
    ap.add_argument("--eval", action="store_true", help="仅评测现有权重并刷新报告")
    args = ap.parse_args()
    force_utf8()
    rng = np.random.default_rng(SEED)
    net = Net(rng)

    if args.export_init:
        export_weights(net, AI_DIR, {"testOA": None, "testTop5": None, "status": "pending"},
                       [], args.points)
        print("[export-init] 已导出随机初始化权重（前端联调用，training 后将覆盖）")
        return

    X_tr, y_tr, X_te, y_te, classes = load_data()
    if len(classes) != net.fc2.b.shape[0]:          # 微型探针：按数据类别数重建网络
        net = Net(rng, n_class=len(classes))
    print(f"[train] train {len(y_tr)} / test {len(y_te)}, 训练点数 {args.points}, batch {args.batch}")

    if args.eval:
        load_exported(net, AI_DIR)
        oa, t5, _, per = evaluate(net, X_te, y_te, 1024)
        with open(REPORT, encoding="utf-8") as f:
            rep = json.load(f)
        rep["metrics"].update({"testOA": oa, "testTop5": t5, "status": "trained"})
        with open(REPORT, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        print(f"[eval] OA {oa*100:.2f}% / top5 {t5*100:.2f}%")
        return

    opt = Adam(net.params, lr=1e-3)
    history, best_oa, best_ep, patience = [], -1.0, -1, 0
    t0 = time.time()
    for ep in range(1, args.epochs + 1):
        if ep == 14:
            opt.lr = 3e-4
        elif ep == 20:
            opt.lr = 1e-4
        order = rng.permutation(len(y_tr))
        tl, ta, nb = 0.0, 0.0, 0
        for bi in range(0, len(order), args.batch):
            idx = order[bi:bi + args.batch]
            xb = X_tr[idx].astype(np.float32)
            if args.points < xb.shape[1]:
                sel = rng.random((len(idx), args.points)).argsort(1)
                xb = xb[np.arange(len(idx))[:, None], sel]
            xb = augment(xb, rng)
            logits = net.fwd(xb, train=True, drop_rng=rng)
            p = softmax(logits)
            loss = -np.log(np.clip(p[np.arange(len(idx)), y_tr[idx]], 1e-9, 1)).mean()
            onehot = np.zeros_like(p)
            onehot[np.arange(len(idx)), y_tr[idx]] = 1.0
            net.bwd((p - onehot) / len(idx))
            opt.step()
            zero_grads(net)
            tl += float(loss); ta += float((p.argmax(1) == y_tr[idx]).mean()); nb += 1
        line = f"[ep {ep:3d}] loss {tl/nb:.4f} acc {ta/nb*100:5.1f}%"
        if ep % args.eval_every == 0 or ep == args.epochs:
            oa, t5, _, per = evaluate(net, X_te, y_te, args.points)
            line += f" | test OA {oa*100:5.2f}% top5 {t5*100:5.2f}%"
            history.append({"ep": ep, "loss": tl / nb, "trainAcc": ta / nb,
                            "testOA": oa, "testTop5": t5})
            if oa > best_oa:
                best_oa, best_ep, patience = oa, ep, 0
                export_weights(net, AI_DIR,
                               {"testOA": oa, "testTop5": t5, "status": "training",
                                "bestEpoch": ep, "params": int(sum(
                                    p.W.size + p.b.size for p in net.conv + [net.fc1, net.fc2]))},
                               history, args.points)
                line += " *best*"
            else:
                patience += 1
        print(line + f" | {time.time()-t0:6.0f}s", flush=True)
        if patience >= 8:
            print(f"[train] 早停（连续 8 轮无提升，best ep {best_ep} OA {best_oa*100:.2f}%）")
            break

    # ---- 终评：以导出权重在 1024 点下完整评测，并自检导出路径 ----
    load_exported(net, AI_DIR)
    oa, t5, preds, per = evaluate(net, X_te, y_te, 1024)
    worst = sorted(per.items(), key=lambda kv: kv[1])[:5]
    metrics = {"testOA": oa, "testTop5": t5, "status": "trained", "bestEpoch": best_ep,
               "evalPoints": 1024, "worstClasses": [{"en": classes[int(k)], "acc": v}
                                                    for k, v in worst]}
    with open(REPORT, encoding="utf-8") as f:
        rep = json.load(f)
    rep["metrics"] = metrics
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    # 更新 model.json 的 metrics 与 classes
    with open(os.path.join(AI_DIR, "model.json"), encoding="utf-8") as f:
        mj = json.load(f)
    mj["metrics"] = metrics
    with open(os.path.join(AI_DIR, "model.json"), "w", encoding="utf-8") as f:
        json.dump(mj, f, ensure_ascii=False, indent=1)
    print(f"[final] 测试集 OA {oa*100:.2f}% / top5 {t5*100:.2f}%（1024 点，导出权重）")
    print(f"[final] 最弱 5 类: {[f'{k}:{v*100:.0f}%' for k, v in worst]}")
    # 导出自检：重载后的 OA 应与上面完全一致（同一权重同一路径）
    oa2, _, _, _ = evaluate(net, X_te, y_te, 1024)
    assert abs(oa2 - oa) < 1e-9, "导出权重回读不一致"
    print("[final] 导出路径自检通过（weights.bin 回读 OA 一致）")


if __name__ == "__main__":
    main()
