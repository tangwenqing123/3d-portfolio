import bpy, sys, os
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.render.resolution_x = 960
sc.render.resolution_y = 640
sc.render.resolution_percentage = 100
sc.cycles.samples = 24
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.04
sc.cycles.use_denoising = True
sc.cycles.device = 'CPU'
sc.camera = bpy.data.objects['CAM_Hero']
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print('look fail', e)
base = 'C:/Users/25714/Desktop/3D项目/factory-line-360/work/'
for exp in (0.15, 0.30, 0.45):
    sc.view_settings.exposure = exp
    sc.render.filepath = base + f'grade_{int(exp*100):03d}.png'
    bpy.ops.render.render(write_still=True)
    print('rendered exp', exp)
