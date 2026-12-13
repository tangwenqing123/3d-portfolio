# -*- coding: utf-8 -*-
"""Build/render/QA the v2 final scene."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bpipeline.gen.pipeline import build, render

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "final"
REF = ROOT.parent / "7713887747685846825" / "refs" / "ref_01.png"
BLENDER = Path(r"D:\04_工具\Blender\5.0.0\blender.exe")
RENDER_SKILL = Path("C:/Users/25714/Doubao/skills/blender-human-eval")
QA = Path("C:/Users/25714/.zcode/skills/reference-diorama-reconstruction/scripts/silhouette_qa.py")


def main():
    spec = OUT / "spec.json"
    built = build(spec, OUT, BLENDER)
    print("BUILD", built["stats"])
    img = render(Path(built["blend"]), OUT, "Camera_Hero", BLENDER, RENDER_SKILL)
    print("RENDER", img)
    qa = OUT / "qa.json"
    overlay = OUT / "overlay.png"
    subprocess.run([sys.executable, str(QA), "--ref", str(REF), "--render", str(img),
                    "--out", str(qa), "--overlay", str(overlay),
                    "--bg-threshold", "0.22"], check=True, capture_output=True)
    data = json.loads(qa.read_text(encoding="utf-8"))
    print(json.dumps({"metrics": {k: data["metrics"].get(k) for k in
          ("ssim", "edge_iou", "palette_similarity", "silhouette_iou", "center_offset",
           "area_ratio", "saturation_ratio", "brightness_ratio")},
          "gates": data["gates"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
