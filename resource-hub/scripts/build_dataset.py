#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_dataset.py — 资源中心数据集构建器

职责：
  1. 校验 data/*.json（必填字段 / id 唯一 / URL 合法 / 教程文件存在）
  2. 从 external/ 抓取语料提炼真实技能目录（SKILL.md frontmatter → catalog）
  3. 合并 + 回填抓取状态，产出 web/data.json（前台单文件数据包）
  4. 生成 data/stats.json（数据集统计，供 README / 验收）

用法：
    python -I scripts/build_dataset.py        # 构建并校验，失败非 0 退出
    python -I scripts/build_dataset.py --json # 仅输出统计 JSON（静默模式）
"""
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EXTERNAL = ROOT / "external"
WEB = ROOT / "web"

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


# ---------------------------------------------------------------- 校验工具
def require(cond: bool, msg: str) -> bool:
    if not cond:
        err(msg)
    return cond


def check_url(url, where: str) -> None:
    if url is None:
        return
    if not re.match(r"^https?://", url):
        err(f"{where}: 非法 URL {url!r}")


def load(name: str) -> dict:
    p = DATA / name
    if not p.exists():
        err(f"缺少数据文件 data/{name}")
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        err(f"data/{name} JSON 解析失败: {exc}")
        return {}


# ---------------------------------------------------------------- frontmatter
def parse_frontmatter(md_path: Path) -> dict:
    """提取 SKILL.md 的 name / description（YAML 简易解析，仅取首行值）"""
    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^(name|description):\s*(.*)$", line)
        if km:
            val = km.group(2).strip().strip('"').strip("'")
            fm[km.group(1)] = val
    return fm


def build_catalog(external_dir: Path) -> list[dict]:
    """rglob SKILL.md → 真实技能目录（名称/描述/大小/相对路径）"""
    catalog = []
    for md in sorted(external_dir.rglob("SKILL.md")):
        fm = parse_frontmatter(md)
        rel = md.relative_to(external_dir).as_posix()
        catalog.append({
            "name": fm.get("name") or md.parent.name,
            "dir": md.parent.name,
            "path": rel,
            "desc": (fm.get("description") or "")[:180],
            "bytes": md.stat().st_size,
        })
    return catalog


def match_authored(entry: dict, catalog: list[dict]) -> dict | None:
    """authored 条目 ↔ 真实目录匹配：去 $ 前缀后按 frontmatter name 或目录名对齐"""
    want = entry["name"].lstrip("$")
    for item in catalog:
        if item["name"] == want or item["dir"] == want:
            return item
    return None


# ---------------------------------------------------------------- 主流程
def main() -> int:
    t0 = time.time()
    resources = load("resources.json")
    skills = load("skills.json")
    workflow = load("workflow.json")
    matrix = load("matrix.json")
    if errors:
        print("\n".join(f"[校验] {e}" for e in errors))
        return 1

    # ---- resources 校验
    item_ids = []
    for cat in resources.get("categories", []):
        require(bool(cat.get("id")) and bool(cat.get("name")), f"resources 分类缺 id/name: {cat}")
        for item in cat.get("items", []):
            require(bool(item.get("id")) and bool(item.get("name")), f"resources 条目缺 id/name: {item}")
            check_url(item.get("url"), f"resources/{item.get('id')}")
            item_ids.append(item["id"])
    dup = {i for i in item_ids if item_ids.count(i) > 1}
    require(not dup, f"resources 重复条目 id: {dup}")

    # ---- workflow 校验 + 教程文件存在性
    for step in workflow.get("steps", []):
        require(bool(step.get("title")), f"workflow 缺 title: {step.get('id')}")
        tutorial = step.get("tutorial")  # 站内相对 web/content/...；源文件在项目根 content/workflow/
        if tutorial:
            tp = ROOT / "content" / "workflow" / Path(tutorial).name
            require(tp.exists(), f"workflow/{step['id']} 教程文件不存在: {tutorial}")

    # ---- skills 富化：抓取状态 + 真实目录
    manifest = {}
    mf_path = EXTERNAL / "manifest.json"
    if mf_path.exists():
        manifest = json.loads(mf_path.read_text(encoding="utf-8"))
    status_by_zip = {s["id"]: s for s in manifest.get("sources", [])}

    packs = skills.get("packs", [])
    for pack in packs:
        # 路径字段约定：相对 resource-hub 项目根
        ext_dir = ROOT / pack["external_dir"] if pack.get("external_dir") else None
        fetch_entry = status_by_zip.get(pack["id"]) or {}
        # 兜底：仓库包的 manifest id 与 pack id 不同名，按 zip 路径再对一次
        if not fetch_entry and pack.get("external_zip"):
            want = Path(pack["external_zip"]).as_posix().removeprefix("external/")
            for s in manifest.get("sources", []):
                if s.get("path") == want:
                    fetch_entry = s
                    break
        pack["fetch"] = {
            "status": fetch_entry.get("status", "authored"),   # ok / failed / authored
            "bytes": fetch_entry.get("bytes"),
            "sha256": (fetch_entry.get("sha256") or "")[:12] or None,
            "fetched_at": manifest.get("fetched_at"),
        }
        # 兜底：非仓库包按 local_path 实际存在性回填（项目根相对）
        if pack["fetch"]["status"] != "ok" and pack.get("local_path"):
            lp = ROOT / pack["local_path"]
            if lp.exists():
                pack["fetch"] = {"status": "ok", "bytes": lp.stat().st_size,
                                 "sha256": None, "fetched_at": manifest.get("fetched_at")}
        pack["catalog"] = []
        if pack["fetch"]["status"] == "ok" and ext_dir and ext_dir.exists():
            pack["catalog"] = build_catalog(ext_dir)
        # authored 条目关联真实文件
        for a in pack.get("authored_skills", []):
            real = match_authored(a, pack["catalog"])
            a["real_path"] = (f"{pack['external_dir']}/{real['path']}" if real else None)

    # ---- matrix 校验：条目 skill 必须可解析（真实目录名或本地技能名）
    all_dirs = {c["dir"] for p in packs for c in p.get("catalog", [])} | {
        d.name for d in (ROOT / "skills").iterdir() if d.is_dir() and (d / "SKILL.md").exists()}
    matrix_entries = matrix.get("entries", [])
    for e in matrix_entries:
        require(bool(e.get("task")) and bool(e.get("skill")), f"matrix 条目缺 task/skill: {e.get('id')}")
        require(e["skill"] in all_dirs,
                f"matrix/{e.get('id')} 引用的技能未收录也未本地存在: {e['skill']}")
        ws = e.get("workflow_step")
        if ws is not None:
            require(any(s.get("number") == ws for s in workflow.get("steps", [])),
                    f"matrix/{e.get('id')} workflow_step 越界: {ws}")

    # ---- 统计
    real_skills = [c for p in packs for c in p.get("catalog", [])]
    ok_bytes = sum(s.get("bytes") or 0 for s in manifest.get("sources", []) if s.get("status") == "ok")
    stats = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "build_seconds": round(time.time() - t0, 2),
        "resources": {"categories": len(resources.get("categories", [])), "items": len(item_ids)},
        "skill_packs": len(packs),
        "skills_authored": sum(len(p.get("authored_skills", [])) for p in packs),
        "skills_real": len(real_skills),
        "skills_bytes_total": sum(c["bytes"] for c in real_skills),
        "workflow_steps": len(workflow.get("steps", [])),
        "matrix_entries": len(matrix_entries),
        "external": {"sources_ok": sum(1 for s in manifest.get("sources", []) if s.get("status") == "ok"),
                     "sources_total": len(manifest.get("sources", [])),
                     "bytes_total": ok_bytes},
        "llms_full_bytes": (EXTERNAL / "threejs/llms-full.txt").stat().st_size
                           if (EXTERNAL / "threejs/llms-full.txt").exists() else None,
    }

    if errors:
        print("\n".join(f"[校验失败] {e}" for e in errors))
        return 1

    # ---- 产出
    bundle = {
        "generated_at": stats["generated_at"],
        "resources": resources,
        "skills": {"packs": packs},
        "workflow": workflow,
        "web3d_matrix": matrix,
        "stats": stats,
    }
    WEB.mkdir(exist_ok=True)
    (WEB / "data.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    # 教程复制为构建产物（web/content/），保证前台在 web/ 服务根下可 fetch（字节级，保持 LF）
    for src in (ROOT / "content" / "workflow").glob("*.md"):
        dst_dir = WEB / "content" / "workflow"
        dst_dir.mkdir(parents=True, exist_ok=True)
        (dst_dir / src.name).write_bytes(src.read_bytes())

    print(f"""构建完成（{stats['build_seconds']}s）
  资源条目   : {stats['resources']['items']} 条 / {stats['resources']['categories']} 分类
  技能包     : {stats['skill_packs']} 包，页面条目 {stats['skills_authored']}，真实技能 {stats['skills_real']} 个（{stats['skills_bytes_total']:,d} B）
  工作流     : {stats['workflow_steps']} 步（教程 {len(list((ROOT / 'content' / 'workflow').glob('*.md')))} 篇已核验）
  调度矩阵   : {stats['matrix_entries']} 条任务映射（技能引用全部可解析）
  外部语料   : {stats['external']['sources_ok']}/{stats['external']['sources_total']} 成功，{ok_bytes:,d} B
  输出       : web/data.json + data/stats.json""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
