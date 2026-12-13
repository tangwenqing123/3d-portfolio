# -*- coding: utf-8 -*-
import bpy
p = bpy.data.objects.get("shelf_plinth")
if p:
    bpy.data.objects.remove(p, do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/25714/Desktop/3D项目/blender-pipeline/generated/v3_studio/v3_final3.blend")
print("saved v3_final3")
