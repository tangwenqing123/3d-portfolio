#!/usr/bin/env python3
"""Studio 流程冒烟：独立临时库，验证幂等 ingest 与闸门不可绕过。

用法：python -I qa/studio_smoke.py
输出：qa/out/studio_smoke.json
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "out"
DB = OUT / "studio-smoke.sqlite"
PROJECT = "qa-smoke-probe"
BRIEF = OUT / "studio-smoke-brief.md"
EVIDENCE = OUT / "studio-smoke-evidence.json"

checks: list[dict] = []
cmds: list[dict] = []


def add(cid, title, status, weight=2, severity=None, evidence="", detail="", fix=""):
    checks.append({
        "id": cid, "project": "studio", "dimension": "D5", "title": title,
        "status": status, "weight": weight,
        "severity": severity if status in ("fail", "partial") else None,
        "evidence": evidence, "detail": detail, "fix": fix,
    })


def run(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, "-I", "studio/cli.py", "--repo-root", ".", "--db", str(DB)] + args,
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120)
    try:
        json_ok = json.loads(proc.stdout) is not None
    except Exception:  # noqa: BLE001
        json_ok = False
    cmds.append({"args": args, "exit": proc.returncode, "json_ok": json_ok,
                 "stdout": proc.stdout[:400], "stderr": proc.stderr[:300]})
    return proc.returncode, proc.stdout, proc.stderr


def jload(out: str):
    try:
        return json.loads(out)
    except Exception:  # noqa: BLE001
        return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    proj_dir = ROOT / "studio/projects" / PROJECT
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    BRIEF.write_text("# Studio QA smoke\n\n临时项目，用于验证闸门。\n", encoding="utf-8")
    EVIDENCE.write_text('{"qa":"evidence"}\n', encoding="utf-8")

    # 1) 幂等 ingest
    c1, o1, e1 = run(["ingest"])
    d1 = jload(o1)
    c2, o2, e2 = run(["ingest"])
    d2 = jload(o2)
    ok = c1 == 0 and c2 == 0 and d1 and d2 and d1.get("counts") == d2.get("counts")
    add("D5-SMOKE-ingest", "ingest 幂等", "pass" if ok else "fail", 3,
        None if ok else "P1",
        evidence=f"exit={c1}/{c2}，counts 相同={bool(d1 and d2 and d1.get('counts')==d2.get('counts'))}，"
                 f"counts={json.dumps((d1 or {}).get('counts'), ensure_ascii=False)[:180]}")

    # 2) 检索 + 矩阵
    cs, so, se = run(["search", "材质"])
    dm, om, em = run(["matrix", "降面"])
    sd = jload(so)
    md = jload(om)
    matrix_nonempty = (len(md) > 0) if isinstance(md, list) else bool(md and (md.get("entries") or md.get("matrix")))
    ok = cs == 0 and dm == 0 and matrix_nonempty
    add("D5-SMOKE-search", "search / matrix 命令可用", "pass" if ok else "fail", 2,
        None if ok else "P2",
        evidence=f"search exit={cs} keys={list(sd)[:5] if isinstance(sd, dict) else type(sd).__name__}；"
                 f"matrix exit={dm} type={type(md).__name__} len={len(md) if hasattr(md,'__len__') else '?'}")

    # 3) 立项 + 开阶段
    cnew, onew, enew = run(["project", "new", PROJECT, "--title", "QA 冒烟",
                            "--brief", str(BRIEF.relative_to(ROOT)).replace("\\", "/")])
    cstart, ostart, estart = run(["stage", "start", "--project", PROJECT, "--number", "1"])
    man = json.loads((proj_dir / "manifest.json").read_text(encoding="utf-8")) if (proj_dir / "manifest.json").exists() else {}
    items = [i["item"] for i in man.get("stages", [{}])[0].get("gate", {}).get("items", [])]
    add("D5-SMOKE-setup", "临时项目立项/开阶段", "pass" if cnew == 0 and cstart == 0 and items else "fail",
        2, None if cnew == 0 and cstart == 0 and items else "P2",
        evidence=f"project new={cnew} stage start={cstart} gate_items={len(items)}")

    # 4) 未验收直接 pass → 必拒
    cp, op, ep = run(["stage", "pass", "--project", PROJECT, "--number", "1"])
    add("D5-SMOKE-gate-reject", "未验收 stage pass 被拒", "pass" if cp == 2 else "fail", 3,
        None if cp == 2 else "P1", evidence=f"exit={cp}，stderr={ep[:160]}")

    # 5) 缺证据 pass → 必拒
    if items:
        cm, om2, em2 = run(["accept", "--project", PROJECT, "--number", "1",
                            "--item", items[0][:6], "--result", "pass",
                            "--evidence", "qa/out/does-not-exist.json"])
        add("D5-SMOKE-evidence-reject", "证据文件不存在时 pass 被拒", "pass" if cm == 2 else "fail",
            3, None if cm == 2 else "P1", evidence=f"exit={cm}，stderr={em2[:160]}")

    # 6) skip 无理由 → 必拒
    if len(items) > 1:
        ck, ok2, ek = run(["accept", "--project", PROJECT, "--number", "1",
                           "--item", items[1][:6], "--result", "skip"])
        add("D5-SMOKE-skip-reason", "skip 无理由被拒", "pass" if ck == 2 else "fail", 2,
            None if ck == 2 else "P2", evidence=f"exit={ck}，stderr={ek[:160]}")

    # 7) 正常验收：首项 pass（真实证据）+ 其余 skip（带理由）→ stage pass
    passed = False
    if items:
        ca, oa, ea = run(["accept", "--project", PROJECT, "--number", "1",
                          "--item", items[0][:6], "--result", "pass",
                          "--evidence", "qa/out/static.json"])
        for it in items[1:]:
            run(["accept", "--project", PROJECT, "--number", "1",
                 "--item", it[:6], "--result", "skip", "--detail", "QA 冒烟：不适用"])
        cpass, opass, epass = run(["stage", "pass", "--project", PROJECT, "--number", "1"])
        passed = cpass == 0
        add("D5-SMOKE-stage-pass", "完整验收后 stage pass 放行", "pass" if passed else "fail", 3,
            None if passed else "P1",
            evidence=f"accept exit={ca}；stage pass exit={cpass}，stdout={opass[:160]}")

    # 8) 预算超限 → stage pass 必拒
    budget_ok = None
    if passed:
        run(["stage", "start", "--project", PROJECT, "--number", "2"])
        ca, oa, ea = run(["asset", "add", "--project", PROJECT, "--kind", "model",
                          "--name", "qa-model", "--path", "qa/out/static.json"])
        aid = (jload(oa) or {}).get("id")
        if aid:
            run(["asset", "version", "--project", PROJECT, "--asset-id", str(aid),
                 "--path", "qa/out/static.json", "--tris", "999999", "--slot", "tris_main"])
        man2 = json.loads((proj_dir / "manifest.json").read_text(encoding="utf-8"))
        items2 = [i["item"] for i in man2["stages"][1]["gate"]["items"]]
        for it in items2:
            run(["accept", "--project", PROJECT, "--number", "2",
                 "--item", it[:6], "--result", "skip", "--detail", "QA 冒烟：预算测试"])
        cb, ob, eb = run(["stage", "pass", "--project", PROJECT, "--number", "2"])
        budget_ok = cb == 2
        add("D5-SMOKE-budget-reject", "资产超预算时 stage pass 被拒",
            "pass" if budget_ok else "fail", 3, None if budget_ok else "P1",
            evidence=f"asset id={aid}；stage pass exit={cb}，stderr={eb[:200]}")

    # 9) 未全阶段 passed 时 project done 必拒
    cd, od, ed = run(["project", "done", PROJECT, "--approved-by", "qa"])
    add("D5-SMOKE-done-reject", "未完成全部阶段时 project done 被拒",
        "pass" if cd == 2 else "fail", 2, None if cd == 2 else "P2",
        evidence=f"exit={cd}，stderr={ed[:160]}")

    # 10) 所有命令输出可解析为 UTF-8 JSON
    bad = [c for c in cmds if c["exit"] == 0 and not c.get("json_ok")]
    add("D5-SMOKE-json", "命令输出 UTF-8 JSON", "pass" if not bad else "partial", 2,
        None if not bad else "P2",
        evidence=f"{len(cmds)} 条命令，成功命令中非 JSON={len(bad)}")

    # 清理
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    if DB.exists():
        DB.unlink()
    add("D5-SMOKE-cleanup", "冒烟清理临时项目与库", "pass", 1,
        evidence="已删除 studio/projects/qa-smoke-probe 与临时 sqlite")

    payload = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "checks": checks,
        "commands": cmds,
        "summary": {
            "checks": len(checks),
            "pass": sum(1 for c in checks if c["status"] == "pass"),
            "fail": sum(1 for c in checks if c["status"] == "fail"),
            "partial": sum(1 for c in checks if c["status"] == "partial"),
        },
    }
    (OUT / "studio_smoke.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    for c in checks:
        print(f"[{c['status']}/{c['severity']}] {c['id']} :: {c['evidence'][:180]}")


if __name__ == "__main__":
    main()
