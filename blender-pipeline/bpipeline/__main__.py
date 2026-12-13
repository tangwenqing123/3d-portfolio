# -*- coding: utf-8 -*-
"""命令行入口：scan / status / ingest / role / render / check / archive / paths。"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .archive import build_archive_plan
from .commands import find_screenshot_paths
from .config import PROJECT_ROOT, load_config
from .discover import scan_root
from .ingest import apply_ingest, plan_ingest
from .render import plan_render
from .report import render_status_markdown, summarize
from .roles import infer_roles
from .gen import pipeline as gen_pipeline
from .gen.templates import ruined_library_spec


def _scan(roots: list[Path]):
    tasks = []
    for root in roots:
        tasks.extend(scan_root(root))
    return tasks


def _resolve_task(arg: str, config: dict) -> Path:
    path = Path(arg)
    if path.is_dir():
        return path
    for root in map(Path, config["sources"]):
        for task in scan_root(root):
            if task.id == arg:
                return task.path
    raise SystemExit(f"找不到题目：{arg}")


def _write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _print_role(result: dict, task_dir: Path):
    print(f"题目：{task_dir.name}")
    if result.get("assigned"):
        print(f"SOTA：{result['assigned'].get('sota')}")
    print(f"B1 建议：{result.get('suggest_b1') or '-'}（confirmed={result.get('confirmed')}）")
    print("")
    print("| 文件 | 引擎 | 分辨率 | 采样 | MESH | CURVE | LIGHT | FONT | 材质 | 复杂度 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for e in result.get("table", []):
        c = e.get("counts") or {}
        print(f"| {e['file']} | {e.get('engine')} | {e.get('res')} | {e.get('samples')} | "
              f"{c.get('MESH', 0)} | {c.get('CURVE', 0)} | {c.get('LIGHT', 0)} | "
              f"{c.get('FONT', 0)} | {e.get('materials')} | {e.get('complexity')} |")
    if result.get("note"):
        print(f"\n{result['note']}")


def cmd_scan(args, config):
    roots = [Path(p) for p in (args.root or config["sources"])]
    tasks = _scan(roots)
    out = Path(args.out) if args.out else Path(config["state_dir"]) / "inventory.json"
    summary = summarize(tasks)
    summary["sources"] = [str(r) for r in roots]
    summary["tasks"] = [t.to_dict() for t in tasks]
    _write_json(out, summary)
    for state, count in summary["by_state"].items():
        print(f"{state}: {count}")
    print(f"总计: {summary['total']}，已写入 {out}")


def cmd_status(args, config):
    roots = [Path(p) for p in (args.root or config["sources"])]
    tasks = _scan(roots)
    summary = summarize(tasks)
    out = Path(args.out) if args.out else Path(config["report_dir"]) / "status.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_status_markdown(summary), encoding="utf-8")
    _write_json(out.with_suffix(".json"), summary)
    print(f"已写入 {out}")
    for state, count in summary["by_state"].items():
        print(f"{state}: {count}")
    print(f"总计: {summary['total']}")


def cmd_ingest(args, config):
    task_dir = _resolve_task(args.task, config)
    plan = plan_ingest(Path(args.token_dir), task_dir)
    if not plan:
        raise SystemExit("token 目录下没有 task-assets/*.blend")
    assets = apply_ingest(plan, task_dir, force=args.force)
    for a in assets:
        print(f"{a['file']}  kb={a['kb']}  sha8={a['sha8']}  reused={a['reused']}")
    print(f"已写入 {task_dir / '_pipe' / 'ingest.json'}")


def cmd_role(args, config):
    task_dir = _resolve_task(args.task, config)
    result = infer_roles(task_dir)
    if args.confirm:
        b1 = args.confirm
        if not (task_dir / b1).exists():
            raise SystemExit(f"B1 工程不存在：{task_dir / b1}")
        files = [e["file"] for e in result.get("table", [])]
        sota = (result.get("assigned") or {}).get("sota") or next((f for f in files if f != b1), None)
        b0 = next((f for f in files if f not in {b1, sota}), None)
        result = {
            "assigned": {"sota": sota, "b1": b1, "b0": b0},
            "confirmed": True,
            "confidence": "human",
            "suggest_b1": b1,
            "table": result.get("table", []),
            "note": "人工确认写入",
        }
        pipe = task_dir / "_pipe"
        pipe.mkdir(parents=True, exist_ok=True)
        _write_json(pipe / "role.json", result)
        print(f"已写入 {pipe / 'role.json'}")
    _print_role(result, task_dir)


def cmd_render(args, config):
    task_dir = _resolve_task(args.task, config)
    role_path = task_dir / "_pipe" / "role.json"
    if not role_path.exists():
        role_path = task_dir / "role.json"
    if not role_path.exists():
        raise SystemExit("没有 role.json，先运行 role --confirm")
    role = json.loads(role_path.read_text(encoding="utf-8"))
    script = Path(config["render_script"])
    plan = plan_render(
        task_dir, role, script, task_dir / "shots", args.prefix,
        Path(config["blender"]), cameras=args.cams,
    )
    print("命令：")
    print(subprocess.list2cmdline(plan["command"]))
    if not args.run:
        print("（默认只打印；加 --run 才执行渲染）")
        return
    proc = subprocess.run(plan["command"], cwd=task_dir, timeout=args.timeout,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(proc.stdout[-4000:])
    if proc.stderr:
        print(proc.stderr[-2000:], file=sys.stderr)
    print(f"退出码：{proc.returncode}")


def cmd_check(args, config):
    task_dir = _resolve_task(args.task, config)
    txt = task_dir / "本题.txt"
    facts = task_dir / "本题事实表.json"
    if not txt.exists():
        raise SystemExit(f"缺少 {txt}")
    script = Path(config["skill_root"]) / "scripts" / "check_submit.py"
    command = [sys.executable, str(script), str(txt)]
    if facts.exists():
        command += ["--facts", str(facts)]
    proc = subprocess.run(command, cwd=task_dir, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)

    body = task_dir / "七维正文.md"
    missing = []
    if body.exists():
        missing = [p for p in find_screenshot_paths(body.read_text(encoding="utf-8", errors="ignore"))
                   if not p["exists"]]
    print(f"截图路径：{len(missing)} 条不存在")
    for p in missing[:20]:
        print(f"  ✗ {p['path']}")
    if proc.returncode or missing:
        raise SystemExit(1)


def cmd_archive(args, config):
    task_dir = _resolve_task(args.task, config)
    plan = build_archive_plan(task_dir, Path(config["archive_root"]))
    files = plan["files"]
    copy_n = sum(1 for f in files if f["action"] == "copy")
    print(f"目标：{plan['dst_root']}")
    print(f"文件：{len(files)}，需复制：{copy_n}")
    for f in files[:30]:
        print(f"  {f['action']:4} {Path(f['src']).name} -> {Path(f['dst']).name}")
    if len(files) > 30:
        print(f"  ... 其余 {len(files) - 30} 个")
    if not args.run:
        print("（默认只打印计划；加 --run 才复制）")
        return
    for f in files:
        dst = Path(f["dst"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        if f["action"] == "copy":
            shutil.copy2(f["src"], dst)
    print(f"已归档 {copy_n} 个文件到 {plan['dst_root']}")


def cmd_paths(args, config):
    task_dir = _resolve_task(args.task, config)
    body = task_dir / "七维正文.md"
    if not body.exists():
        raise SystemExit(f"缺少 {body}")
    paths = find_screenshot_paths(body.read_text(encoding="utf-8", errors="ignore"))
    missing = [p for p in paths if not p["exists"]]
    print(f"共 {len(paths)} 条，存在 {len(paths) - len(missing)}，缺失 {len(missing)}")
    for p in paths:
        print(f"  {'✓' if p['exists'] else '✗'} {p['path']}")
    if missing:
        raise SystemExit(1)


def _gen_out(task_dir: Path, override=None) -> Path:
    return Path(override) if override else PROJECT_ROOT / "generated" / task_dir.name


def cmd_gen_prepare(args, config):
    task_dir = _resolve_task(args.task, config)
    out = _gen_out(task_dir, args.out)
    meta = gen_pipeline.prepare(task_dir, out)
    print(f"参考图：{len(meta['refs'])} 张 -> {out / 'refs'}")
    for r in meta["refs"]:
        print(f"  {r}")


def cmd_gen_build(args, config):
    task_dir = _resolve_task(args.task, config)
    out = _gen_out(task_dir, args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.spec:
        spec_path = Path(args.spec)
    else:
        if args.template != "ruined_library":
            raise SystemExit(f"未知模板：{args.template}")
        spec_path = gen_pipeline.write_spec(out, ruined_library_spec(task_dir.name))
    built = gen_pipeline.build(spec_path, out, Path(config["blender"]), export_glb=args.export)
    print(f"BLEND：{built['blend']}")
    print(f"STATS：{json.dumps(built['stats'], ensure_ascii=False)}")
    print(f"solution.py：{out / 'output' / 'solution.py'}")


def cmd_gen_render(args, config):
    task_dir = _resolve_task(args.task, config)
    out = _gen_out(task_dir, args.out)
    spec = json.loads((out / "scene_spec.json").read_text(encoding="utf-8"))
    camera = args.camera or spec["cameras"][0]["name"]
    render = gen_pipeline.render(out / "output" / "final.blend", out, camera,
                                 Path(config["blender"]), Path(config["render_script"]))
    print(f"RENDER：{render}")


def cmd_gen_qa(args, config):
    task_dir = _resolve_task(args.task, config)
    out = _gen_out(task_dir, args.out)
    spec_path = out / "scene_spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    camera = args.camera or spec["cameras"][0]["name"]
    refs = sorted((out / "refs").glob("ref_*.png"))
    if not refs:
        raise SystemExit("没有参考图，先运行 gen prepare")
    result = gen_pipeline.qa(spec_path, out / "output" / "final.blend",
                             out / "renders" / f"final_{camera}.png", refs[0], out,
                             Path(config["blender"]))
    print(f"总分：{result['total']} / 100  ({result['verdict']})")
    print(f"报告：{result['report']}")
    print(f"对比图：{result['compare']}")


def cmd_gen_run(args, config):
    task_dir = _resolve_task(args.task, config)
    out = _gen_out(task_dir, args.out)
    result = gen_pipeline.run_task(task_dir.name, task_dir, out,
                                   Path(config["blender"]), Path(config["render_script"]),
                                   template=args.template)
    print(f"总分：{result['total']} / 100  ({result['verdict']})")
    print(f"工程：{result['files']['blend']}")
    print(f"渲染：{result['files']['render']}")
    print(f"报告：{result['report']}")
    print(f"对比图：{result['compare']}")


def build_parser():
    parser = argparse.ArgumentParser(prog="bpipeline", description="白膜接单 / Blender 3D 产线")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="盘点题目状态")
    p.add_argument("--root", nargs="+")
    p.add_argument("--out")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("status", help="生成状态报告")
    p.add_argument("--root", nargs="+")
    p.add_argument("--out")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("ingest", help="从 token 目录取三份工程")
    p.add_argument("task")
    p.add_argument("--token-dir", required=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("role", help="推断/确认 B0/B1/SOTA")
    p.add_argument("task")
    p.add_argument("--confirm", metavar="B1_FILE", help="人工确认 B1 工程文件名")
    p.set_defaults(func=cmd_role)

    p = sub.add_parser("render", help="构造或执行 B1 重渲")
    p.add_argument("task")
    p.add_argument("--cams", nargs="+")
    p.add_argument("--prefix", default="b1")
    p.add_argument("--run", action="store_true")
    p.add_argument("--timeout", type=int, default=7200)
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("check", help="机检 + 截图路径审计")
    p.add_argument("task")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("archive", help="归档计划/执行")
    p.add_argument("task")
    p.add_argument("--run", action="store_true")
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("paths", help="审计七维正文里的截图路径")
    p.add_argument("task")
    p.set_defaults(func=cmd_paths)

    p = sub.add_parser("gen", help="生成段：参考图→场景→渲染→质检")
    g = p.add_subparsers(dest="gen_cmd", required=True)

    gp = g.add_parser("prepare", help="裁参考图")
    gp.add_argument("task")
    gp.add_argument("--out")
    gp.set_defaults(func=cmd_gen_prepare)

    gp = g.add_parser("build", help="构建 .blend 与 solution.py")
    gp.add_argument("task")
    gp.add_argument("--spec")
    gp.add_argument("--template", default="ruined_library")
    gp.add_argument("--export", action="store_true")
    gp.add_argument("--out")
    gp.set_defaults(func=cmd_gen_build)

    gp = g.add_parser("render", help="渲染指定相机")
    gp.add_argument("task")
    gp.add_argument("--camera")
    gp.add_argument("--out")
    gp.set_defaults(func=cmd_gen_render)

    gp = g.add_parser("qa", help="几何/构图/图像质检")
    gp.add_argument("task")
    gp.add_argument("--camera")
    gp.add_argument("--out")
    gp.set_defaults(func=cmd_gen_qa)

    gp = g.add_parser("run", help="prepare→build→render→qa 全流程")
    gp.add_argument("task")
    gp.add_argument("--template", default="ruined_library")
    gp.add_argument("--out")
    gp.set_defaults(func=cmd_gen_run)

    parser.add_argument("--config", help="配置文件路径")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config(Path(args.config) if args.config else None)
    args.func(args, config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
