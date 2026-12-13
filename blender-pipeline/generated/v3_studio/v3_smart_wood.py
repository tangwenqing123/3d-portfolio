# -*- coding: utf-8 -*-
"""Apply smart_material to wood only, low amounts (low-poly caveat)."""
import json, sys
import bpy
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "v3_smart_wood.blend"
PLUGIN = r"C:/Users/25714/.zcode/cli/plugins/cache/blender-studio-local/blender-studio/1.0.0/skills/pipeline"
sys.path.insert(0, PLUGIN + "/blender-texturing/scripts")
import smart_material
WOOD = {"wood", "wood_dark"}
names = [o.name for o in bpy.data.objects if o.type == "MESH" and any(s.material and s.material.name in WOOD for s in o.material_slots)]
res = smart_material.run(objects=names, wear=0.12, grime=0.12, dust=0.05, breakup=0.2, scale=0.15, edge_width=0.03)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(json.dumps({"saved": OUT, "objects": len(res.get("objects", [])), "note": res.get("note")}, ensure_ascii=False))
