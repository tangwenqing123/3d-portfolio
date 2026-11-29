#!/usr/bin/env python
"""
ABC Dataset 真实分块下载脚本（作品升级通道）

数据源（已核实）:
  https://deep-geometry.github.io/abc-dataset        官方索引页
  https://archive.nyu.edu/handle/2451/44309          NYU Archive chunk 0000 页

注意（事实核对结果）:
  - chunk 0000 的 OBJ 归档 abc_0000_obj_v00.7z 实际为 ~7.9 GB，STL2 为 ~9.4 GB
  - 适合"批量取材"，不适合"只取 10 个模型"
  - 官方推荐 wget/curl --no-check-certificate 直连下载

用法:
  python download_abc_chunk.py --chunk 0            # 下载 chunk 0000 的 OBJ 归档 (7.9GB, 支持断点续传)
  python download_abc_chunk.py --chunk 0 --format step
  python download_abc_chunk.py --list               # 查看各格式大小

下载完成后用 7-Zip 解压（Windows 可 `winget install 7zip.7zip`）:
  7z x abc_0000_obj_v00.7z -o<输出目录>
"""
import argparse
import pathlib
import subprocess
import sys
import urllib.request

INDEX = {
    "obj":  "https://deep-geometry.github.io/abc-dataset/data/obj_v00.txt",
    "step": "https://deep-geometry.github.io/abc-dataset/data/step_v00.txt",
    "stl2": "https://deep-geometry.github.io/abc-dataset/data/stl2_v00.txt",
    "meta": "https://deep-geometry.github.io/abc-dataset/data/meta_v00.txt",
    "para": "https://deep-geometry.github.io/abc-dataset/data/para_v00.txt",
}
SIZES = "https://deep-geometry.github.io/abc-dataset/data/size.yml"


def load_index(fmt: str):
    url = INDEX[fmt]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        lines = r.read().decode().strip().splitlines()
    # 每行: "<retrieve-url> <filename>"
    entries = []
    for ln in lines:
        parts = ln.split()
        if len(parts) >= 2:
            entries.append((parts[0], parts[1]))
    return entries


def download(chunk: int, fmt: str, out_dir: pathlib.Path):
    entries = load_index(fmt)
    if chunk >= len(entries):
        sys.exit(f"chunk {chunk:04d} 不存在，共 {len(entries)} 个分块")
    url, fname = entries[chunk]
    target = out_dir / fname
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"下载 chunk {chunk:04d} ({fmt}) -> {target}")
    print("文件较大，支持断点续传（重跑同一命令即可继续）")
    # curl -C - 为断点续传；--insecure 为官方推荐（NYU 证书链在某些环境下告警）
    cmd = ["curl", "-L", "--insecure", "-C", "-", "--retry", "5",
           "--retry-delay", "3", "-o", str(target), url]
    rc = subprocess.call(cmd)
    if rc != 0:
        sys.exit(f"curl 退出码 {rc}，可重跑本命令继续")
    print(f"完成: {target}")
    print(f"解压: 7z x \"{target}\" -o\"{out_dir / fname.replace('.7z','')}\"")


def list_sizes():
    req = urllib.request.Request(SIZES, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
    for ln in text.splitlines():
        if ln.startswith("abc_0000_") or ln.startswith("abc_0001_"):
            gb = int(ln.split(":")[1].strip()) / 1e9
            print(f"{ln.split(':')[0]:30s} {gb:6.2f} GB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--format", default="obj", choices=sorted(INDEX))
    ap.add_argument("--list", action="store_true", help="只查看大小")
    ap.add_argument("--out", default="abc_data")
    a = ap.parse_args()
    if a.list:
        list_sizes()
    else:
        download(a.chunk, a.format, pathlib.Path(a.out))
