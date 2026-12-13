# -*- coding: utf-8 -*-
"""Apply blender-studio smart_material layers to wood/stone in the v3 scene."""
import json
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "v3_smart.blend"
PLUGIN = r"C:/Users/25714/.zcode/cli/plugins/cache/blender-studio-local/blender-studio/1.0.0/skills/pipeline"
sys.path.insert(0, PLUGIN + "/blender-texturing/scripts")
import smart_material  # noqa: E402

STONE = {"stone_base", "stone_dark", "stone_slab", "stone_trim"}
WOOD = {"wood", "wood_dark"}


def names_for(mats):
    out = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        used = {s.material.name for s in obj.material_slots if s.material}
        if used & mats:
            out.append(obj.name)
    return out


def main():
    wood = names_for(WOOD)
    stone = names_for(STONE)
    print(f"wood objects {len(wood)}, stone objects {len(stone)}")
    res_wood = smart_material.run(objects=wood, wear=0.25, grime=0.3, dust=0.12,
                                  breakup=0.35, scale=0.15, edge_width=0.03)
    res_stone = smart_material.run(objects=stone, wear=0.2, grime=0.35, dust=0.1,
                                   breakup=0.4, scale=0.22, edge_width=0.05)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print(json.dumps({
        "saved": OUT,
        "wood": {"objects": len(res_wood.get("objects", [])), "materials": res_wood.get("materials")},
        "stone": {"objects": len(res_stone.get("objects", [])), "materials": res_stone.get("materials")},
        "notes": [res_wood.get("note"), res_stone.get("note")],
    }, ensure_ascii=False))


main()
