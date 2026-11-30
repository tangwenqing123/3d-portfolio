#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_external.py — 资源中心「双轨」抓取脚本（真实外链内容 → external/）

轨道①（在线）：下载 3 个 GitHub 技能包仓库 zipball + Three.js 官方 LLM 参考
              （llms-full.txt），落盘 external/ 并写 manifest.json 溯源清单。
轨道②（离线回退）：任一来源抓取失败时记录 failure，build_dataset.py 会
              标注该来源为「本地编写补齐」，前台照常可用——不阻塞构建。

用法：
    python scripts/fetch_external.py            # 全量抓取（带超时，失败不抛异常）
    python scripts/fetch_external.py --check    # 只探测可达性，不落盘
"""
import argparse
import hashlib
import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTERNAL = ROOT / "external"

TIMEOUT = 30

# (来源id, url, 落地路径, 说明)
SOURCES = [
    (
        "threejs-llms-full",
        "https://threejs.org/docs/llms-full.txt",
        "threejs/llms-full.txt",
        "Three.js 官方为 AI 代理维护的完整 API 参考（LLM 适用）",
    ),
    (
        "repo-threejs-skills",
        "https://codeload.github.com/CloudAI-X/threejs-skills/zip/refs/heads/main",
        "repos/threejs-skills.zip",
        "CloudAI-X/threejs-skills：10 个 Three.js 核心领域技能包",
    ),
    (
        "repo-product-skills",
        "https://codeload.github.com/doofly/blender-threejs-product-skills/zip/refs/heads/main",
        "repos/blender-threejs-product-skills.zip",
        "doofly/blender-threejs-product-skills：Blender→Web3D 资产管线四技能",
    ),
    (
        "repo-blender-export",
        "https://codeload.github.com/kevinbadi/blender-skills/zip/refs/heads/main",
        "repos/blender-skills.zip",
        "kevinbadi/blender-skills：Blender 场景导出 + 独立 Three.js 查看器生成",
    ),
]


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "resource-hub-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_only() -> int:
    ok = 0
    for sid, url, _, _ in SOURCES:
        try:
            _fetch_head(url)
            print(f"[reachable] {sid:22s} {url}")
            ok += 1
        except Exception as exc:
            print(f"[unreachable] {sid:22s} {type(exc).__name__}: {exc}")
    print(f"--- {ok}/{len(SOURCES)} 可达")
    return 0 if ok == len(SOURCES) else 1


def _fetch_head(url: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "resource-hub-fetch/1.0"},
                                 method="HEAD")
    urllib.request.urlopen(req, timeout=TIMEOUT).read(1)


def fetch_all() -> int:
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    (EXTERNAL / "repos").mkdir(parents=True, exist_ok=True)
    manifest = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "sources": []}

    for sid, url, rel, desc in SOURCES:
        entry = {"id": sid, "url": url, "path": rel, "description": desc}
        dest = EXTERNAL / rel
        try:
            t0 = time.time()
            data = _fetch(url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            entry.update({
                "status": "ok",
                "bytes": len(data),
                "sha256": sha256(data),
                "seconds": round(time.time() - t0, 2),
            })
            print(f"[ok] {sid:22s} {len(data):>9,d} B  -> {rel}  ({entry['seconds']}s)")
        except Exception as exc:
            entry.update({"status": "failed", "error": f"{type(exc).__name__}: {exc}"})
            print(f"[FAIL] {sid:22s} {entry['error']}")
        manifest["sources"].append(entry)

    (EXTERNAL / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest -> {EXTERNAL / 'manifest.json'}")

    # zipball 解包（供 build_dataset.py 提炼技能目录 / skills 安装包筛选）
    for entry in manifest["sources"]:
        if entry["status"] == "ok" and entry["path"].endswith(".zip"):
            zpath = EXTERNAL / entry["path"]
            outdir = EXTERNAL / "repos" / Path(entry["path"]).stem
            try:
                with zipfile.ZipFile(io.BytesIO(zpath.read_bytes())) as zf:
                    zf.extractall(outdir)
                print(f"[unzip] {zpath.name} -> {outdir.relative_to(ROOT)}")
            except Exception as exc:
                print(f"[unzip FAIL] {zpath.name}: {exc}")

    failed = [e for e in manifest["sources"] if e["status"] != "ok"]
    print(f"--- 完成：{len(manifest['sources']) - len(failed)}/{len(SOURCES)} 成功"
          + (f"（失败将走本地编写回退：{', '.join(e['id'] for e in failed)}）" if failed else ""))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="只探测可达性")
    args = ap.parse_args()
    sys.exit(check_only() if args.check else fetch_all())
