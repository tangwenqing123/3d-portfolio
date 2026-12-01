#!/usr/bin/env python3
"""fetch_modelnet40.py — ModelNet40 官方 zip 并行分片下载（普林斯顿主机对本网络限速 ~10KB/s/连接，
单线程不可用；按 Range 分片多连接聚合拉满带宽）。

用法：
  python -I scripts/fetch_modelnet40.py                # 下载到 data_raw/ModelNet40.zip（断点续传）
  python -I scripts/fetch_modelnet40.py --workers 64   # 调整并发连接数
  python -I scripts/fetch_modelnet40.py --check        # 仅校验已下载 zip 完整性（中央目录 + 抽样）
"""
import argparse
import os
import sys
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://modelnet.cs.princeton.edu/ModelNet40.zip"
TOTAL_SIZE = 2_039_180_837          # 2015-04-23 官方 Content-Length（-I 实测）
PART_BYTES = 8 * 1024 * 1024        # 8MB/片
RETRIES = 6
TIMEOUT = 120

force_utf8 = lambda: [s.reconfigure(encoding="utf-8", errors="replace")
                      for s in (sys.stdout, sys.stderr) if hasattr(s, "reconfigure")]


def part_path(parts_dir, idx):
    return os.path.join(parts_dir, f"part_{idx:05d}.bin")


def fetch_range(start, end, dest, progress):
    """下载 [start, end] 闭区间分片，带重试与断点续传（按分片粒度）。"""
    want = end - start + 1
    if os.path.exists(dest) and os.path.getsize(dest) == want:
        progress["done"] += want
        return
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}",
                                                       "User-Agent": "python-urllib-modelnet-fetch"})
            have = os.path.getsize(dest) if os.path.exists(dest) else 0
            if have:
                req.headers["Range"] = f"bytes={start + have}-{end}"
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                code = r.getcode()
                if code not in (200, 206):
                    raise IOError(f"HTTP {code}")
                mode = "ab" if have else "wb"
                got = 0
                with open(dest, mode) as f:
                    while True:
                        chunk = r.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        progress["done"] += len(chunk)
                if os.path.getsize(dest) == want:
                    return
                raise IOError(f"分片不完整 {os.path.getsize(dest)}/{want}")
        except Exception as e:  # noqa: BLE001 — 网络类异常一律重试
            if attempt == RETRIES:
                raise
            time.sleep(min(2 ** attempt, 20))
    raise IOError("unreachable")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    force_utf8()

    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "data_raw", "ModelNet40.zip")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    if args.check:
        import zipfile
        n = 0
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            n = len(names)
            sample = [x for x in names if x.endswith(".off")][:5]
            for s in sample:
                with z.open(s) as fh:
                    head = fh.read(16)
                    assert head.startswith(b"OFF"), f"抽样损坏: {s}"
        offs = sum(1 for x in names if x.endswith(".off"))
        print(f"[check] OK: {n} 条目, 其中 OFF {offs} 个, 抽样头 5 个均为 OFF")
        return

    t0 = time.time()
    n_parts = (TOTAL_SIZE + PART_BYTES - 1) // PART_BYTES
    parts_dir = out + ".parts"
    os.makedirs(parts_dir, exist_ok=True)
    progress = {"done": 0}
    # 续传：把已有分片计入 done
    for i in range(n_parts):
        p = part_path(parts_dir, i)
        want = min(PART_BYTES, TOTAL_SIZE - i * PART_BYTES)
        if os.path.exists(p):
            progress["done"] += min(os.path.getsize(p), want)

    print(f"[fetch] 目标 {TOTAL_SIZE/1e9:.2f}GB → {n_parts} 片 × 8MB, {args.workers} 并发, 输出 {out}")
    last_report = time.time()
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(fetch_range, i * PART_BYTES,
                             min((i + 1) * PART_BYTES, TOTAL_SIZE) - 1,
                             part_path(parts_dir, i), progress)
                   for i in range(n_parts)]
        for fut in as_completed(futures):
            exc = fut.exception()
            if exc:
                failed.append(exc)
            if time.time() - last_report > 10:
                el = time.time() - t0
                pct = progress["done"] / TOTAL_SIZE * 100
                speed = progress["done"] / el / 1e3 if el > 0 else 0
                eta = (TOTAL_SIZE - progress["done"]) / max(speed * 1e3, 1) / 60
                print(f"[fetch] {pct:5.1f}%  {speed:7.0f} KB/s  ETA {eta:5.1f} min", flush=True)
                last_report = time.time()
    if failed:
        print(f"[fetch] 失败分片 {len(failed)} 个，示例: {failed[0]}；重跑本脚本可断点续传")
        sys.exit(1)

    # 合并分片
    print("[fetch] 合并分片 …", flush=True)
    with open(out, "wb") as fo:
        for i in range(n_parts):
            with open(part_path(parts_dir, i), "rb") as fi:
                while True:
                    chunk = fi.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    fo.write(chunk)
    assert os.path.getsize(out) == TOTAL_SIZE, "合并后大小不符"
    for i in range(n_parts):
        os.remove(part_path(parts_dir, i))
    os.rmdir(parts_dir)
    print(f"[fetch] 完成: {out} ({os.path.getsize(out)} bytes, 用时 {(time.time()-t0)/60:.1f} min)")
    print("[fetch] 运行 python -I scripts/fetch_modelnet40.py --check 校验 zip")


if __name__ == "__main__":
    main()
