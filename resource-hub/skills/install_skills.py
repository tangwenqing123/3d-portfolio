#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
install_skills.py — 把资源中心抓取的真实技能包安装给 AI 编程助手

默认只打印安装计划（dry-run）；加 --install 才实际写入用户技能目录。
源：external/repos/ 下 fetch_external.py 抓取的 SKILL.md（带 frontmatter，符合
Claude Code / ZCode 的技能格式）。

用法：
    python -I skills/install_skills.py                 # 列出可安装技能 + 计划
    python -I skills/install_skills.py --install       # 全部安装到 ~/.agents/skills/
    python -I skills/install_skills.py --only threejs-fundamentals --install
    python -I skills/install_skills.py --dest <dir> --install
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTERNAL = ROOT / "external"
DEFAULT_DEST = Path.home() / ".agents" / "skills"

# 精选清单：None = 安装该仓库全部技能
CURATED = {
    "threejs-skills/threejs-skills-main": None,                        # 13 个 Three.js 核心技能
    "blender-threejs-product-skills/blender-threejs-product-skills-main": None,  # 4 个资产管线技能
    "blender-skills/blender-skills-main": None,                        # 16 个（导出/转台/循环/Polyhaven/图生3D 等）
    # hub 自带技能
    "@local/hub-resource-lookup": None,
    "@local/web3d-content-pipeline": None,
}


def discover() -> list[tuple[str, Path]]:
    """返回 (skill名, SKILL.md路径) 列表"""
    found = []
    for repo_rel, only in CURATED.items():
        if repo_rel.startswith("@local/"):
            local = ROOT / "skills" / repo_rel.split("/", 1)[1] / "SKILL.md"
            if local.exists():
                found.append((local.parent.name, local))
            continue
        repo_dir = EXTERNAL / "repos" / repo_rel
        if not repo_dir.exists():
            continue
        for md in sorted(repo_dir.rglob("SKILL.md")):
            name = md.parent.name
            if only is not None and name not in only:
                continue
            found.append((name, md))
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--install", action="store_true", help="实际写入（默认 dry-run）")
    ap.add_argument("--only", action="append", help="只安装指定技能名（可多次）")
    ap.add_argument("--dest", type=Path, default=DEFAULT_DEST, help="目标技能目录")
    args = ap.parse_args()

    found = discover()
    if args.only:
        found = [(n, p) for n, p in found if n in set(args.only)]
    if not found:
        print("没有可安装的技能——先运行 scripts/fetch_external.py 抓取技能包。")
        return 1

    dest = args.dest
    print(f"{'DRY-RUN' if not args.install else 'INSTALL'}  目标目录: {dest}\n")
    plan = []
    for name, md in found:
        target = dest / name / "SKILL.md"
        exists = target.exists()
        plan.append((name, md, target, exists))
        mark = "覆盖" if exists else "新增"
        print(f"  [{mark}] {name:34s} <- {md.relative_to(ROOT)}")
    print(f"\n共 {len(plan)} 个技能。")

    if not args.install:
        print("（预览模式，未写入。加 --install 执行安装。）")
        return 0

    dest.mkdir(parents=True, exist_ok=True)
    for name, md, target, _ in plan:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(md, target)
    print(f"已安装 {len(plan)} 个技能 -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
