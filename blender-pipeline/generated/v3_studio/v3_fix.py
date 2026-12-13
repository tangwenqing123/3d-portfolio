# -*- coding: utf-8 -*-
import bpy
def move(name, dx=0, dy=0, dz=0):
    o = bpy.data.objects.get(name)
    if o:
        o.location.x += dx; o.location.y += dy; o.location.z += dz
move("shelf_plinth", dz=0.012)
move("shelf_shelf_0", dz=0.09)
move("shelf_pilaster_-1", dx=-0.02)
move("shelf_pilaster_1", dx=0.02)
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/25714/Desktop/3D项目/blender-pipeline/generated/v3_studio/v3_final.blend")
print("saved v3_final")
