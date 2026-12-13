# -*- coding: utf-8 -*-
"""生成段编排：prepare -> build -> render -> qa -> 报告。"""
import json
import pprint
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .prepare import extract_references
from .qa import compare_images, evaluate, make_contact_sheet
from .spec import load_spec, validate_spec
from .templates import ruined_library_spec

HERE = Path(__file__).resolve().parent


def prepare(task_dir: Path, out_dir: Path) -> dict:
    refs = extract_references(task_dir, out_dir / "refs")
    prompt = task_dir / f"{task_dir.name}.txt"
    meta = {
        "task_id": task_dir.name,
        "task_dir": str(task_dir),
        "prompt": str(prompt) if prompt.exists() else None,
        "refs": refs,
        "prepared_at": datetime.now().isoformat(timespec="seconds"),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


def write_spec(out_dir: Path, spec: dict) -> Path:
    validate_spec(spec)
    path = out_dir / "scene_spec.json"
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def _run(cmd: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def generate_solution(spec: dict, out_dir: Path) -> Path:
    """把 builder 源码与 spec 内联成一个可独立运行的 solution.py。"""
    source = (HERE / "blender_build.py").read_text(encoding="utf-8")
    start = source.index("ARGS = ")
    end = source.index("# ---------------------------------------------------------------- scene setup")
    header = f'''SPEC = {pprint.pformat(spec, width=120, sort_dicts=False)}

_HERE = os.path.dirname(os.path.abspath(__file__))
SPEC_PATH = os.path.join(_HERE, "scene_spec.json")
OUT_BLEND = os.path.join(_HERE, "output", "final.blend")
EXPORT_GLB = False
os.makedirs(os.path.join(_HERE, "output"), exist_ok=True)
open(SPEC_PATH, "w", encoding="utf-8").write(json.dumps(SPEC, ensure_ascii=False))

'''
    source = source[:start] + header + source[end:]
    source = source.replace('if __name__ == "__main__":\n    main()', "main()")
    out = out_dir / "solution.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(source, encoding="utf-8")
    return out


def build(spec_path: Path, out_dir: Path, blender: Path, export_glb: bool = False) -> dict:
    blend = out_dir / "output" / "final.blend"
    cmd = [str(blender), "-b", "--factory-startup", "--python", str(HERE / "blender_build.py"),
           "--", str(spec_path), str(blend)]
    if export_glb:
        cmd.append("--export")
    proc = _run(cmd, timeout=600)
    if proc.returncode != 0 or not blend.exists():
        raise RuntimeError(f"构建失败：{proc.stderr[-2000:] or proc.stdout[-2000:]}")
    spec = load_spec(spec_path)
    generate_solution(spec, out_dir)
    stats = {}
    for line in proc.stdout.splitlines():
        if line.startswith("BUILD_STATS "):
            stats = json.loads(line[len("BUILD_STATS "):])
    return {"blend": str(blend), "stats": stats, "stdout": proc.stdout[-1000:]}


def render(blend: Path, out_dir: Path, camera: str, blender: Path, render_script: Path) -> Path:
    renders = out_dir / "renders"
    renders.mkdir(parents=True, exist_ok=True)
    cmd = [str(blender), "-b", str(blend), "--python", str(render_script),
           "--", str(renders.resolve()), "final", camera]
    proc = _run(cmd, timeout=900)
    target = renders / f"final_{camera}.png"
    if proc.returncode != 0 or not target.exists():
        raise RuntimeError(f"渲染失败：{proc.stderr[-2000:] or proc.stdout[-2000:]}")
    return target


def qa(spec_path: Path, blend: Path, render_path: Path, ref_path: Path,
       out_dir: Path, blender: Path) -> dict:
    dump_path = out_dir / "qa_dump.json"
    cmd = [str(blender), "-b", str(blend), "--python", str(HERE / "blender_qa_dump.py"),
           "--", str(dump_path)]
    proc = _run(cmd, timeout=300)
    if proc.returncode != 0 or not dump_path.exists():
        raise RuntimeError(f"QA dump 失败：{proc.stderr[-2000:] or proc.stdout[-2000:]}")

    dump = json.loads(dump_path.read_text(encoding="utf-8"))
    compare = compare_images(render_path, ref_path)
    spec = load_spec(spec_path)
    result = evaluate(spec, dump, compare)
    result["task_id"] = spec.get("task_id")
    result["generated_at"] = datetime.now().isoformat(timespec="seconds")
    result["files"] = {
        "spec": str(spec_path),
        "blend": str(blend),
        "render": str(render_path),
        "reference": str(ref_path),
    }

    qa_json = out_dir / "qa.json"
    qa_json.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    compare_png = out_dir / "compare.png"
    make_contact_sheet(render_path, ref_path, compare_png)

    md = render_qa_markdown(result)
    (out_dir / "qa.md").write_text(md, encoding="utf-8")
    result["report"] = str(out_dir / "qa.md")
    result["compare"] = str(compare_png)
    return result


def render_qa_markdown(result: dict) -> str:
    s = result["scores"]
    lines = [
        f"# 生成质检报告 · {result.get('task_id')}",
        "",
        f"- 总分：**{result['total']} / 100**",
        f"- 结论：**{result['verdict']}**（pass ≥80 / review 60–79 / fail <60）",
        f"- 生成时间：{result['generated_at']}",
        "",
        "## 分项",
        "",
        "| 项 | 得分 | 权重 |",
        "|---|---|---|",
        f"| 特征齐全 | {s['features']} | 35% |",
        f"| 材质覆盖 | {s['materials']} | 10% |",
        f"| 落地/装配 | {s['grounding']} | 15% |",
        f"| 构图入画 | {s['framing']} | 15% |",
        f"| 图像相似 | {s['image']} | 25% |",
        "",
        "## 特征",
        "",
        f"- 必需：{', '.join(result['features']['required']) or '无'}",
        f"- 缺失：{', '.join(result['features']['missing']) or '无'}",
        "",
        "## 几何",
        "",
        f"- 悬空对象：{', '.join(result['grounding']['floating']) or '无'}",
        f"- 下陷对象：{', '.join(result['grounding']['sunk']) or '无'}",
        f"- 无材质对象：{', '.join(result['materials']['missing']) or '无'}",
        "",
        "## 构图",
        "",
        "| 相机 | 主体覆盖 | 全入画 | 构图分 |",
        "|---|---|---|---|",
    ]
    for name, cam in result["framing"].items():
        lines.append(f"| {name} | {cam['coverage']} | {cam['all_inside']} | {cam['score']} |")
    img = result["image"]
    lines += [
        "",
        "## 图像相似（启发式）",
        "",
        f"- 综合：{img['score']}",
        f"- 直方图：{img['hist_similarity']}",
        f"- 亮度：{img['mean_similarity']}",
        f"- 对比度：{img['std_similarity']}",
        f"- 色彩度：{img['color_similarity']}",
        f"- 边缘密度：{img['edge_similarity']}",
        "",
        "## 文件",
        "",
        f"- spec：`{result['files']['spec']}`",
        f"- blend：`{result['files']['blend']}`",
        f"- render：`{result['files']['render']}`",
        f"- reference：`{result['files']['reference']}`",
        "",
        "> 分数是启发式自动质检，用于筛掉明显不合格；最终审美判断仍需人工。",
    ]
    return "\n".join(lines) + "\n"


def run_task(task_id: str, task_dir: Path, out_dir: Path, blender: Path,
             render_script: Path, template: str = "ruined_library") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = prepare(task_dir, out_dir)
    if not meta["refs"]:
        raise RuntimeError("没有裁出参考图")

    if template == "ruined_library":
        spec = ruined_library_spec(task_id)
    else:
        raise ValueError(f"未知模板：{template}")
    spec_path = write_spec(out_dir, spec)

    built = build(spec_path, out_dir, blender, export_glb=False)
    camera = spec["cameras"][0]["name"]
    render_path = render(Path(built["blend"]), out_dir, camera, blender, render_script)
    result = qa(spec_path, Path(built["blend"]), render_path, Path(meta["refs"][0]),
                out_dir, blender)
    result["build_stats"] = built["stats"]
    result["meta"] = meta
    (out_dir / "qa.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result
