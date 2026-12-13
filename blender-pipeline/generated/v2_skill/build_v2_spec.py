# -*- coding: utf-8 -*-
"""Build the v2 spec from the base template + S2/S3/S4/S5 upgrades."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bpipeline.gen.templates import ruined_library_spec
from bpipeline.gen.spec import validate_spec

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "final"


def find(spec, ent_id):
    for e in spec["entities"]:
        if e["id"] == ent_id:
            return e
    raise KeyError(ent_id)


def find_mat(spec, name):
    for m in spec["materials"]:
        if m["name"] == name:
            return m
    raise KeyError(name)


def main():
    spec = ruined_library_spec("7713887747685846825")
    spec["title"] = "废墟图书馆 v2（skill-driven）"

    # S1 camera from blockout candidate C
    spec["cameras"] = [
        {"name": "Camera_Hero", "location": [-6.4, -11.0, 6.8],
         "look_at": [0.4, 0.0, 1.8], "lens": 48},
        {"name": "Camera_Window", "location": [0.3, -5.2, 3.4],
         "look_at": [2.1, 0.6, 2.7], "lens": 68},
    ]
    spec["render"] = {"engine": "BLENDER_EEVEE", "resolution": [1280, 752],
                      "samples": 32, "view_transform": "Standard", "look": "None"}
    spec["world"] = {"color": [0.050, 0.050, 0.060, 1], "strength": 0.55}

    # S4 color variation (albedo breakup)
    noise_specs = {
        "stone_base": ([0.055, 0.055, 0.065, 1], [0.20, 0.19, 0.18, 1], 4.5),
        "stone_dark": ([0.025, 0.03, 0.04, 1], [0.135, 0.14, 0.155, 1], 6.0),
        "stone_slab": ([0.065, 0.065, 0.075, 1], [0.24, 0.23, 0.21, 1], 5.0),
        "stone_trim": ([0.055, 0.055, 0.05, 1], [0.24, 0.22, 0.20, 1], 6.0),
        "wood": ([0.14, 0.055, 0.018, 1], [0.40, 0.19, 0.075, 1], 4.0),
        "wood_dark": ([0.05, 0.025, 0.012, 1], [0.24, 0.10, 0.04, 1], 5.0),
        "moss": ([0.025, 0.10, 0.025, 1], [0.16, 0.38, 0.11, 1], 7.0),
        "leaf": ([0.04, 0.18, 0.04, 1], [0.24, 0.56, 0.16, 1], 8.0),
        "vine": ([0.035, 0.13, 0.035, 1], [0.14, 0.32, 0.10, 1], 6.0),
        "thorn": ([0.16, 0.05, 0.03, 1], [0.38, 0.14, 0.07, 1], 6.0),
    }
    for name, (dark, light, scale) in noise_specs.items():
        m = find_mat(spec, name)
        m["color_noise"] = {"dark": dark, "light": light, "scale": scale}
        m["noise"] = {"scale": scale, "strength": 0.35}

    # S2 hero: thicker window frame, irregular glass, tracery
    win = find(spec, "window")
    win["params"].update({"width": 2.5, "height": 4.7, "thickness": 0.35,
                          "depth": 0.50, "spring": 0.55, "seed": 1})
    glass = find(spec, "window_glass")
    glass["params"].update({"width": 2.12, "height": 4.2, "rows": 16,
                            "max_cols": 5, "gap": 0.025, "offset": 0.12, "seed": 17})

    # S2 hero: bookshelf proportions + page blocks handled by builder
    shelf = find(spec, "shelf")
    shelf["params"].update({"width": 2.2, "height": 2.7, "depth": 0.75, "seed": 12})

    # S2 hero: chest / beams / books bevels
    for ent_id, bev in [("chest_body", 0.03), ("chest_lid", 0.025), ("chest_band", 0.012),
                        ("beam_left", 0.02), ("beam_left2", 0.02)]:
        find(spec, ent_id).setdefault("params", {})["bevel"] = bev
    for i in range(9):
        find(spec, f"book_floor_{i}").setdefault("params", {})["bevel"] = 0.006

    # S3:S2 tracery rings + open books
    spec["entities"] += [
        {"id": "platform_rim", "type": "rock_cluster", "location": [0, 0, -0.18],
         "params": {"radius": 4.6, "inner": 3.8, "count": 64, "ring": True,
                    "ratio": 0.72, "seed": 91}, "material": "stone_base",
         "feature": "stone_floor", "grounded": False},
        {"id": "arch_rocks_left", "type": "rock_cluster", "location": [1.05, 0.9, 1.6],
         "params": {"radius": 0.55, "count": 9, "seed": 92, "height": 2.2},
         "material": "stone_dark", "feature": "stone_wall"},
        {"id": "arch_rocks_right", "type": "rock_cluster", "location": [3.5, 0.9, 1.6],
         "params": {"radius": 0.55, "count": 9, "seed": 93, "height": 2.2},
         "material": "stone_dark", "feature": "stone_wall"},
        {"id": "arch_rocks_top", "type": "rock_cluster", "location": [2.3, 0.9, 4.55],
         "params": {"radius": 0.9, "count": 12, "seed": 94, "height": 0.5},
         "material": "stone_dark", "feature": "stone_wall"},
        {"id": "moss_left2", "type": "moss_patch", "location": [-3.6, -1.8, 0.02],
         "params": {"radius": 1.1, "clumps": 24, "blades": 40, "seed": 65, "grass_material": "grass"},
         "material": "moss", "feature": "moss", "grounded": True},
        {"id": "moss_right2", "type": "moss_patch", "location": [3.2, -0.8, 0.02],
         "params": {"radius": 1.0, "clumps": 22, "blades": 36, "seed": 66, "grass_material": "grass"},
         "material": "moss", "feature": "moss", "grounded": True},
        {"id": "open_book_floor", "type": "box", "location": [-2.2, -1.15, 0.07],
         "rotation": [0, 0, 0.35], "params": {"size": [0.38, 0.30, 0.035], "bevel": 0.004},
         "material": "paper", "feature": "book", "grounded": True},
        {"id": "open_book_floor_2", "type": "box", "location": [-1.75, -1.45, 0.06],
         "rotation": [0, 0, -0.5], "params": {"size": [0.34, 0.26, 0.032], "bevel": 0.004},
         "material": "paper", "feature": "book", "grounded": True},
    ]

    for ent in spec["entities"]:
        if ent["type"] == "vine":
            ent["params"].update({"leaves": 84, "flowers": 20, "thorns": 30})
        if ent["type"] == "moss_patch":
            ent["params"].update({"clumps": 38, "blades": 82})

    caustic_cols = {
        "caustic_red": ([1.0, 0.06, 0.04, 1], [1.0, 0.04, 0.02, 1]),
        "caustic_yellow": ([1.0, 0.72, 0.05, 1], [1.0, 0.65, 0.02, 1]),
        "caustic_green": ([0.12, 0.85, 0.18, 1], [0.1, 0.95, 0.15, 1]),
        "caustic_blue": ([0.08, 0.28, 1.0, 1], [0.05, 0.2, 1.0, 1]),
    }
    for name, (base, emis) in caustic_cols.items():
        m = find_mat(spec, name)
        m["base_color"] = base
        m["emission"] = emis
        m["emission_strength"] = 1.5
        m["alpha"] = 0.45

    # S5 lighting: stronger window backlight, warmer spot, rim/fill
    light_updates = {
        "Key": {"energy": 360},
        "WindowGlow": {"energy": 900},
        "Fill": {"energy": 120},
        "Rim": {"energy": 180},
        "WindowCore": {"energy": 100},
        "WindowSpot": {"energy": 420},
    }
    for light in spec["lights"]:
        if light["name"] in light_updates:
            light.update(light_updates[light["name"]])

    # glass emission up a little for backlit look
    for name, strength in [("glass_red", 0.55), ("glass_yellow", 0.7), ("glass_green", 0.55),
                           ("glass_blue", 0.6), ("glass_amber", 0.6)]:
        find_mat(spec, name)["emission_strength"] = strength

    # caustic stronger / softer
    caustic = find(spec, "caustic")
    caustic["params"].update({"size": [3.8, 2.6], "emission": 0.8, "alpha": 0.35, "scale": 5.5})

    validate_spec(spec)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "spec.json"
    path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("spec written", path, "entities", len(spec["entities"]))


if __name__ == "__main__":
    main()
