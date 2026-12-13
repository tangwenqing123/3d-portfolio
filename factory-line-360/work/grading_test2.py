import bpy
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
w = bpy.data.worlds['W_Factory']
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
base = 'C:/Users/25714/Desktop/3D项目/factory-line-360/work/'
variants = [
    ('A', -0.2, 0.18, 'AgX - High Contrast'),
    ('B', -0.5, 0.10, 'AgX - High Contrast'),
    ('C', 0.0, 0.22, 'AgX - Medium High Contrast'),
]
for name, exp, wstr, look in variants:
    sc.view_settings.exposure = exp
    bg.inputs['Strength'].default_value = wstr
    try:
        sc.view_settings.look = look
    except Exception as e:
        print('look fail', look, e)
    sc.render.filepath = base + f'grade2_{name}.png'
    bpy.ops.render.render(write_still=True)
    print('rendered', name)
