import bpy, time
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64; sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 768, 512; sc.render.resolution_percentage = 100
print("CPU cores", __import__("os").cpu_count(), "denoiser", sc.cycles.denoiser)
sc.render.filepath = bpy.path.abspath("//cycles_hero.png")
t0 = time.time(); bpy.ops.render.render(write_still=True); print("CYCLES %.1fs" % (time.time() - t0), flush=True)
