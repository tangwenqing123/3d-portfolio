# -*- coding: utf-8 -*-
"""Headless engine smoke test: time a small EEVEE and Cycles render."""
import sys, time, os
import bpy

sc = bpy.context.scene
for o in list(sc.objects):
    bpy.data.objects.remove(o)
me = bpy.data.meshes.new("Cube"); import bmesh
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new("Cube", me); sc.collection.objects.link(ob)
mat = bpy.data.materials.new("M"); mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.3, 0.1, 1)
me.materials.append(mat)
ld = bpy.data.lights.new("L", "AREA"); ld.energy = 800; ld.size = 4
lo = bpy.data.objects.new("L", ld); sc.collection.objects.link(lo); lo.location = (3, -3, 6)
lo.rotation_euler = (0.6, 0.2, 0.5)
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
cam.location = (5, -6, 4); cam.rotation_euler = (1.1, 0, 0.7); sc.camera = cam
sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
sc.render.resolution_x, sc.render.resolution_y = 640, 480
sc.render.image_settings.file_format = "PNG"
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "work")
for eng in ("BLENDER_EEVEE", "CYCLES"):
    sc.render.engine = eng
    if eng == "CYCLES":
        sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
    sc.render.filepath = os.path.join(out, f"engine_test_{eng}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"ENGINE {eng} OK {time.time()-t:.1f}s -> {sc.render.filepath}", flush=True)
prefs = bpy.context.preferences.addons["cycles"].preferences
for dt in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        prefs.compute_device_type = dt; prefs.refresh_devices()
        print("DEVTYPE", dt, [(d.name, d.type) for d in prefs.devices])
    except Exception as e:
        print("DEVTYPE", dt, "unavailable", e)
