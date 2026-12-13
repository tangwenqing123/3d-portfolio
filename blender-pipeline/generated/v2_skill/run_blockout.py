# -*- coding: utf-8 -*-
"""S1: build/render/QA blockout for several camera candidates."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bpipeline.gen.pipeline import build, render

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "blockout"
REF = ROOT.parent / "7713887747685846825" / "refs" / "ref_01.png"
SKILL = Path(r"C:\Users\25714\.zcode\skills\reference-diorama-reconstruction")
RENDER_SKILL = Path('C:/Users/25714/Doubao/skills/blender-human-eval')
BLENDER = Path(r"D:\04_工具\Blender\5.0.0\blender.exe")
QA_SCRIPT = SKILL / "scripts" / "silhouette_qa.py"

MATERIALS = [
    {"name": "mass", "base_color": [0.86, 0.82, 0.74, 1], "roughness": 1.0,
     "emission": [0.86, 0.82, 0.74, 1], "emission_strength": 1.0},
    {"name": "mass_dark", "base_color": [0.32, 0.31, 0.30, 1], "roughness": 1.0,
     "emission": [0.32, 0.31, 0.30, 1], "emission_strength": 0.55},
]

ENTITIES = [
    {"id": "platform", "type": "box", "location": [0, 0, -0.25],
     "params": {"size": [9.4, 7.0, 0.5]}, "material": "mass_dark", "feature": "floor"},
    {"id": "shelf", "type": "box", "location": [-1.5, 0.1, 1.3],
     "params": {"size": [2.0, 0.8, 2.6]}, "material": "mass", "feature": "bookshelf"},
    {"id": "wall_behind", "type": "box", "location": [-1.4, 1.1, 1.6],
     "params": {"size": [3.8, 0.5, 3.2]}, "material": "mass_dark", "feature": "wall"},
    {"id": "wall_left", "type": "box", "location": [-3.6, 0.5, 1.1],
     "params": {"size": [1.2, 0.5, 2.2]}, "material": "mass_dark", "feature": "wall"},
    {"id": "window_wall", "type": "box", "location": [2.3, 0.9, 2.25],
     "params": {"size": [2.7, 0.5, 4.5]}, "material": "mass", "feature": "window"},
    {"id": "wall_right", "type": "box", "location": [3.9, 0.9, 2.0],
     "params": {"size": [1.3, 0.5, 4.0]}, "material": "mass_dark", "feature": "wall"},
    {"id": "chest", "type": "box", "location": [2.8, -1.3, 0.25],
     "params": {"size": [1.2, 0.6, 0.5]}, "material": "mass", "feature": "chest"},
    {"id": "globe", "type": "ico_sphere", "location": [-3.0, -0.15, 0.35],
     "params": {"radius": 0.33}, "material": "mass", "feature": "globe"},
]

CAMERAS = {
    "A": ([-5.2, -9.2, 5.8], [0.4, 0.0, 1.6], 50),
    "B": ([-5.8, -10.0, 6.2], [0.4, 0.0, 1.7], 50),
    "C": ([-6.4, -11.0, 6.8], [0.4, 0.0, 1.8], 48),
    "D": ([-4.8, -8.6, 5.4], [0.3, 0.0, 1.5], 55),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, (loc, look, lens) in CAMERAS.items():
        d = OUT / name
        spec = {
            "task_id": "v2_blockout",
            "title": f"blockout {name}",
            "ground_z": 0.0,
            "requirements": {"features": ["bookshelf", "window", "chest"]},
            "materials": MATERIALS,
            "entities": ENTITIES,
            "lights": [],
            "cameras": [{"name": "Camera_Block", "location": loc, "look_at": look, "lens": lens}],
            "render": {"engine": "BLENDER_EEVEE", "resolution": [1280, 752],
                       "samples": 8, "view_transform": "Standard", "look": "None"},
            "world": {"color": [0.01, 0.01, 0.015, 1], "strength": 0.2},
        }
        spec_path = d / "spec.json"
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        built = build(spec_path, d, BLENDER)
        img = render(Path(built["blend"]), d, "Camera_Block", BLENDER, RENDER_SKILL)
        qa = d / "qa.json"
        overlay = d / "overlay.png"
        subprocess.run([sys.executable, str(QA_SCRIPT), "--ref", str(REF),
                        "--render", str(img), "--out", str(qa), "--overlay", str(overlay),
                        "--bg-threshold", "0.22"], check=True, capture_output=True)
        data = json.loads(qa.read_text(encoding="utf-8"))
        results[name] = {"camera": {"loc": loc, "look_at": look, "lens": lens},
                         "metrics": data["metrics"], "gates": data["gates"], "image": str(img)}
        print(name, data["gates"], {k: data["metrics"].get(k) for k in
              ("silhouette_iou", "center_offset", "area_ratio", "ssim")})

    (OUT / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    best = max(results, key=lambda k: results[k]["metrics"].get("silhouette_iou", 0))
    print("BEST", best, results[best]["gates"])


if __name__ == "__main__":
    main()
