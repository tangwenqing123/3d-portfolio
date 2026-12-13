# -*- coding: utf-8 -*-
import sys, bpy
sys.path.insert(0, r"C:/Users/25714/.zcode/cli/plugins/cache/blender-studio-local/blender-studio/1.0.0/skills/pipeline/blender-texturing/scripts")
import smart_material
WOOD = {"wood", "wood_dark"}
names = [o.name for o in bpy.data.objects if o.type == "MESH" and any(s.material and s.material.name in WOOD for s in o.material_slots)]
res = smart_material.run(objects=names, remove=True)
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/25714/Desktop/3D项目/blender-pipeline/generated/v3_studio/v3_std_clean.blend")
print({"removed": len(res.get("removed", [])), "objects": len(names)})
