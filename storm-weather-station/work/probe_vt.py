import bpy, time
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 768, 512; sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 64
print("VT options", [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items])
print("LOOKS", [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items][:40])
for name, vt, look in (("agx_mhc", "AgX", "AgX - Medium High Contrast"), ("agx_punchy", "AgX", "AgX - Punchy"),
                       ("agx_base", "AgX", "None"), ("neutral", "Khronos PBR Neutral", "None"), ("filmic", "Filmic", "Medium High Contrast")):
    try:
        sc.view_settings.view_transform = vt; sc.view_settings.look = look
    except TypeError as e:
        print("SKIP", name, e); continue
    sc.render.filepath = bpy.path.abspath("//vt_%s.png" % name)
    t0 = time.time(); bpy.ops.render.render(write_still=True); print("VT", name, "%.1fs" % (time.time() - t0), flush=True)
