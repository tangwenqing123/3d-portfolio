# -*- coding: utf-8 -*-
"""图像指标：亮度、对比、色彩度、边缘密度、直方图相似度。"""
from pathlib import Path

import numpy as np
from PIL import Image


def _load(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255.0


def _edges(gray: np.ndarray) -> np.ndarray:
    gx = np.abs(np.diff(gray, axis=1)[:-1, :])
    gy = np.abs(np.diff(gray, axis=0)[:, :-1])
    return np.hypot(gx, gy)


def image_stats(path: Path) -> dict:
    a = _load(path)
    gray = a.mean(axis=2)
    edges = _edges(gray)
    colorfulness = float(np.abs(a[:, :, 0] - a[:, :, 1]).mean()
                         + np.abs(a[:, :, 1] - a[:, :, 2]).mean())
    return {
        "mean": float(gray.mean()),
        "std": float(gray.std()),
        "colorfulness": colorfulness,
        "edge_density": float((edges > 0.08).mean()),
        "size": [int(a.shape[1]), int(a.shape[0])],
    }


def _hist(a: np.ndarray, bins: int = 16) -> np.ndarray:
    out = []
    for c in range(3):
        h, _ = np.histogram(a[:, :, c], bins=bins, range=(0.0, 1.0))
        out.append(h.astype(np.float32) / max(1, h.sum()))
    return np.stack(out)


def compare_images(render_path: Path, ref_path: Path) -> dict:
    a = _load(render_path)
    b = _load(ref_path)
    if a.shape != b.shape:
        b = np.asarray(Image.open(ref_path).convert("RGB").resize(
            (a.shape[1], a.shape[0]), Image.Resampling.BILINEAR)).astype(np.float32) / 255.0

    sa, sb = image_stats(render_path), image_stats(ref_path)
    ha, hb = _hist(a), _hist(b)
    hist_sim = float(np.minimum(ha, hb).sum(axis=1).mean())
    mean_sim = 1.0 - min(1.0, abs(sa["mean"] - sb["mean"]) * 2)
    std_sim = 1.0 - min(1.0, abs(sa["std"] - sb["std"]) * 2)
    color_sim = 1.0 - min(1.0, abs(sa["colorfulness"] - sb["colorfulness"]) * 2)
    edge_sim = 1.0 - min(1.0, abs(sa["edge_density"] - sb["edge_density"]) * 2)

    score = (hist_sim * 0.65 + mean_sim * 0.2 + std_sim * 0.03
             + color_sim * 0.02 + edge_sim * 0.1)
    return {
        "score": round(float(score), 4),
        "hist_similarity": round(hist_sim, 4),
        "mean_similarity": round(mean_sim, 4),
        "std_similarity": round(std_sim, 4),
        "color_similarity": round(color_sim, 4),
        "edge_similarity": round(edge_sim, 4),
        "render": sa,
        "reference": sb,
    }


def evaluate(spec: dict, dump: dict, compare: dict) -> dict:
    """把几何/材质/构图/成像检查汇总成 0-100 的启发式分。"""
    ground_z = float(spec.get("ground_z", 0.0))
    required = list((spec.get("requirements") or {}).get("features", []))
    objects = dump.get("objects", {})

    features = {info.get("feature") for info in objects.values() if info.get("feature")}
    present = [f for f in required if f in features]
    missing_features = [f for f in required if f not in features]

    geom = [i for i in objects.values() if i.get("type") in ("MESH", "CURVE") and i.get("bbox")]
    missing_materials = [name for name, i in objects.items()
                         if i.get("type") in ("MESH", "CURVE") and i.get("bbox") and not i.get("materials")]

    floating, sunk, grounded = [], [], 0
    for name, info in objects.items():
        if not info.get("grounded") or not info.get("bbox"):
            continue
        grounded += 1
        zmin = info["bbox"]["min"][2]
        if zmin > ground_z + 0.25:
            floating.append(name)
        elif zmin < ground_z - 0.2:
            sunk.append(name)

    framing = {}
    for name, cam in dump.get("cameras", {}).items():
        ndc = cam.get("subject_ndc") or {}
        coverage = float(ndc.get("coverage", 0.0))
        inside = bool(ndc.get("all_inside", False))
        framing[name] = {"coverage": round(coverage, 3), "all_inside": inside,
                         "score": round(min(1.0, coverage * 2.2) if inside else coverage * 0.5, 3)}
    hero = next(iter(framing.values()), {"score": 0.0, "coverage": 0.0, "all_inside": False})

    feature_score = 1.0 - len(missing_features) / len(required) if required else 1.0
    material_score = 1.0 - len(missing_materials) / len(geom) if geom else 1.0
    ground_score = 1.0 - (len(floating) + len(sunk)) / grounded if grounded else 1.0
    frame_score = hero["score"]
    image_score = float(compare.get("score", 0.0))

    total = 100 * (feature_score * 0.35 + material_score * 0.1 + ground_score * 0.15
                   + frame_score * 0.15 + image_score * 0.25)
    verdict = "pass" if total >= 80 else ("review" if total >= 60 else "fail")
    return {
        "total": round(total, 1),
        "verdict": verdict,
        "scores": {
            "features": round(feature_score, 3),
            "materials": round(material_score, 3),
            "grounding": round(ground_score, 3),
            "framing": round(frame_score, 3),
            "image": round(image_score, 3),
        },
        "features": {"required": required, "present": present, "missing": missing_features},
        "materials": {"missing": missing_materials, "objects": len(geom)},
        "grounding": {"floating": floating, "sunk": sunk, "grounded_objects": grounded},
        "framing": framing,
        "image": compare,
        "counts": dump.get("counts", {}),
    }


def make_contact_sheet(render_path: Path, ref_path: Path, out_path: Path, height: int = 480) -> Path:
    render = Image.open(render_path).convert("RGB")
    ref = Image.open(ref_path).convert("RGB")
    scale_r = height / render.height
    scale_b = height / ref.height
    render = render.resize((int(render.width * scale_r), height), Image.Resampling.LANCZOS)
    ref = ref.resize((int(ref.width * scale_b), height), Image.Resampling.LANCZOS)
    gap = 12
    canvas = Image.new("RGB", (render.width + ref.width + gap, height + 34), (18, 18, 20))
    canvas.paste(ref, (0, 34))
    canvas.paste(render, (ref.width + gap, 34))
    from PIL import ImageDraw
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 10), "REFERENCE", fill=(220, 220, 220))
    draw.text((ref.width + gap + 8, 10), "GENERATED", fill=(220, 220, 220))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path
