# -*- coding: utf-8 -*-
import bpy
p = bpy.data.objects.get("shelf_plinth")
if p:
    p.scale = (2.0, 0.65, 0.12)
    p.location.z = 0.06
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/25714/Desktop/3D项目/blender-pipeline/generated/v3_studio/v3_final2.blend")
print("saved v3_final2")
