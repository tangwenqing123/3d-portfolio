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
lights = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']
variants = [
    ('D', 0.25, 0.06, 0.55, 'AgX - High Contrast'),
    ('E', 0.35, 0.10, 0.70, 'AgX - Medium High Contrast'),
]
for name, exp, wstr, scale, look in variants:
    for o, e in lights:
        o.data.energy = e * scale
    sc.view_settings.exposure = exp
    bg.inputs['Strength'].default_value = wstr
    try:
        sc.view_settings.look = look
    except Exception:
        pass
    sc.render.filepath = base + f'grade3_{name}.png'
    bpy.ops.render.render(write_still=True)
    print('rendered', name)
    # restore energies for the next variant to base values
    for o, e in lights:
        o.data.energy = e
