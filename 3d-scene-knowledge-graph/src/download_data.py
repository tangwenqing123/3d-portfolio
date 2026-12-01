# -*- coding: utf-8 -*-
"""
数据获取助手：能自动下载的自动下载，需注册的给出清晰指引
================================================================
本项目三个外部数据集的获取方式各不相同（官方均要求注册/签署协议，
脚本无法代替注册，因此采用"状态检查 + 指引"策略）：

  Matterport3D   官网 niessner.github.io/Matterport 签署许可后获得下载权限；
                 本项目只需 1 个场景（约 250MB 的 .obj + 纹理）。
  SMPL-X         官网 smpl-x.is.tue.mpg.de 注册后下载 SMPLX_NEUTRAL.pkl。
  PROX           官网 prox.is.tue.mpg.de 签署学术协议；未获取时项目自动
                 走"默认姿态 + 几何接触计算"的降级方案，不阻塞开发。

通用特性（对应需求"已存在则跳过 + 断点续传"）：
  - 已存在则跳过（文件存在且大小 > 0 视为就位）；
  - 断点续传：download() 支持 HTTP Range 请求，.part 临时文件中断后可续传，
    供将来接入公开直链（如 Hugging Face 上的可公开下载资源）时复用。

用法（在项目根目录执行）：
  python src/download_data.py                    # 检查全部数据集状态并打印指引
  python src/download_data.py --dataset smplx    # 只处理某一项
"""
import argparse
import sys
from pathlib import Path

# 保证脚本从任意工作目录启动都能导入 src 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests

from src.utils import ROOT, load_config, p, ensure_dir, set_stdout_utf8

CHUNK = 1 << 20  # 每次 1MB 流式写入，避免大文件占满内存


def download(url: str, dest: Path, desc: str = ""):
    """
    带断点续传的下载：已存在则跳过；中断后重跑可从 .part 继续传。
    三个需注册的数据集无法自动下载，但公开资源（未来可能加入）直接可用。
    """
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  [跳过] {dest.name} 已存在（{dest.stat().st_size / 1e6:.1f} MB）")
        return
    ensure_dir(dest.parent)
    part = dest.with_suffix(dest.suffix + ".part")
    headers, mode = {}, "wb"
    if part.exists() and part.stat().st_size > 0:
        headers["Range"] = f"bytes={part.stat().st_size}-"   # 从已传字节处继续
        mode = "ab"
        print(f"  [续传] {dest.name} 从 {part.stat().st_size / 1e6:.1f} MB 处继续 ...")
    with requests.get(url, stream=True, headers=headers, timeout=60) as r:
        r.raise_for_status()
        with open(part, mode) as f:
            for chunk in r.iter_content(CHUNK):
                f.write(chunk)
    part.rename(dest)
    print(f"  [完成] {desc or dest.name} -> {dest}")


def check(title, path: Path, ready_hint: str, todo_hint: str) -> bool:
    """打印一个数据集的就位状态与获取指引，返回是否就位。"""
    ok = path.exists() and (path.is_dir() or path.stat().st_size > 0)
    status = "[已就位]" if ok else "[缺失]"
    print(f"\n--- {title} {status} ---")
    print(f"    期望位置: {path}")
    print(f"    就位后效果: {ready_hint}")
    if not ok:
        print(f"    获取方法: {todo_hint}")
    return ok


def main():
    set_stdout_utf8()
    parser = argparse.ArgumentParser(description="数据集获取助手（状态检查 + 注册指引 + 自动下载）")
    parser.add_argument("--dataset", default="all",
                        choices=["all", "matterport3d", "smplx", "prox", "amass"],
                        help="要检查/获取的数据集，默认 all")
    args = parser.parse_args()

    cfg = load_config()
    print("====== 数据集状态检查 ======")
    print("说明：Matterport3D / SMPL-X / PROX 官方均需注册签署协议，脚本无法代替注册；")
    print("      未就位的数据集不会阻塞开发——项目内置了合成场景与程序人体替身的降级方案。")

    targets = ["matterport3d", "smplx", "prox"] if args.dataset == "all" else [args.dataset]
    results = {}
    for name in targets:
        if name == "matterport3d":
            results[name] = check(
                "Matterport3D（真实3D场景，约250MB/场景）",
                p(cfg, "paths.matterport3d_obj"),
                "将 config.yaml 的 paths.scene_source 改为 matterport3d，即可切换真实场景。",
                "1) 访问 https://niessner.github.io/Matterport/ 注册并签署使用协议；\n"
                "      2) 下载其中 1 个场景（推荐 17DRP5sb8fy）的 .obj/.mtl/textures；\n"
                "      3) 放入 data/raw/matterport3d/<场景ID>/，并把 config.yaml 的\n"
                "         paths.matterport3d_obj 指向该 .obj 文件。")
        elif name == "smplx":
            results[name] = check(
                "SMPL-X（参数化人体模型，约100MB）",
                p(cfg, "paths.smplx_model"),
                "person_model.py 自动改用 SMPL-X 生成人体（当前用程序生成的替身）。",
                "1) 访问 https://smpl-x.is.tue.mpg.de 注册；\n"
                "      2) 下载 Models 中的 SMPLX_NEUTRAL.pkl；\n"
                "      3) 放入 data/raw/smplx/ 目录。")
        elif name == "prox":
            results[name] = check(
                "PROX（人-场景交互标注，约1-2GB）",
                ROOT / "data" / "raw" / "prox",
                "person_model/interaction_engine 自动改读真实交互标注。",
                "1) 访问 https://prox.is.tue.mpg.de 注册并签署学术协议；\n"
                "      2) 下载 Contact data 与 SMPL-X fits；\n"
                "      3) 放入 data/raw/prox/ 目录。未获取时走降级方案：默认姿态 +\n"
                "      几何接触计算自动生成交互标注（interaction_engine 已支持）。")
        elif name == "amass":
            results[name] = check(
                "AMASS（大规模人体动捕数据集，11,000+ 段动作 / 约40小时，"
                "统一自 15 个动捕数据集）",
                ROOT / "data" / "raw" / "amass",
                "运行 python src/main.py --stage anim 即可把动作 .npz 批量转成网页动画。",
                "1) 访问 https://amass.is.tue.mpg.de 注册并签署协议；\n"
                "      2) 下载任一子集（推荐 CMU 或 KIT 子集的 SMPLH+G .npz 版本）；\n"
                "      3) 放入 data/raw/amass/ 任意子目录，重跑 anim 阶段即自动转换。")

    n_ready = sum(results.values())
    print(f"\n就位 {n_ready}/{len(results)}。缺失项按上方指引获取后，重跑本脚本即可确认。")


if __name__ == "__main__":
    main()
