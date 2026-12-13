import bpy
sc = bpy.context.scene
ee = sc.eevee
props = [p.identifier for p in ee.bl_rna.properties if not p.is_readonly and p.identifier not in ("rna_type",)]
print("EEVEE_PROPS", props)
for k in ("taa_render_samples","use_raytracing","ray_tracing_method","use_fast_gi","fast_gi_method","use_shadows","shadow_ray_count","shadow_step_count","use_volumetric_lights","volumetric_tile_size","volumetric_samples","volumetric_start","volumetric_end","use_motion_blur","ray_tracing_options","use_light_tree","shadow_pool_size","use_shadow_jitter_viewport","clamp_world_indirect_light"):
    if hasattr(ee, k):
        v = getattr(ee, k)
        try: print("  ", k, "=", v, [i.identifier for i in v.bl_rna.properties['ray_tracing_method'].enum_items] if k=="ray_tracing_method" else "")
        except Exception as e: print("  ", k, "?", e)
if hasattr(ee, "ray_tracing_options"):
    o = ee.ray_tracing_options
    print("RT_OPTS", [(p.identifier, getattr(o, p.identifier)) for p in o.bl_rna.properties if not p.is_readonly and p.identifier != "rna_type"])
ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
print("COMP_IFACE", [s for s in dir(ng.interface) if not s.startswith("_")])
g = ng.nodes.new("CompositorNodeGlare")
print("GLARE_IN", [(s.identifier, s.name, s.type, getattr(s, "default_value", None)) for s in g.inputs])
print("GLARE_OUT", [s.name for s in g.outputs])
print("GLARE_PROPS", [p.identifier for p in g.bl_rna.properties if not p.is_readonly])
rl = ng.nodes.new("CompositorNodeRLayers"); print("RL_OUT", [s.name for s in rl.outputs][:12])
try:
    b = ng.nodes.new("CompositorNodeBlur"); print("BLUR_IN", [(s.identifier, s.name) for s in b.inputs])
except Exception as e: print("noblur", e)
for t in ("CompositorNodeLensdist","CompositorNodeMixRGB","CompositorNodeEllipseMask","CompositorNodeColorBalance","CompositorNodeCurveRGB","CompositorNodeHueSat","CompositorNodeExposure","CompositorNodeVignette"):
    try:
        n = ng.nodes.new(t); print(t, "IN", [(s.identifier, s.name) for s in n.inputs], "PROPS", [p.identifier for p in n.bl_rna.properties if not p.is_readonly and p.identifier not in ("rna_type","name","label","location","width","height","inputs","outputs","dimensions","parent","select","show_options","show_preview","hide","mute","show_texture","use_custom_color","color","location_absolute","warning_propagation")])
    except Exception as e:
        print(t, "ERR", e)
vs = sc.view_settings
print("VIEW", vs.view_transform, vs.look, [i.identifier for i in vs.bl_rna.properties["look"].enum_items][:20])
try:
    vs.view_transform = "AgX"
    for lk in ("AgX - Medium High Contrast", "AgX - Punchy", "AgX - High Contrast", "AgX - Base Contrast", "Medium High Contrast", "Punchy"):
        try:
            vs.look = lk; print("LOOK_OK", lk)
        except TypeError as e:
            print("LOOK_BAD", lk, str(e)[:200])
except Exception as e: print(e)
print("CYCLES_PROPS", [p for p in ("samples","use_adaptive_sampling","adaptive_threshold","use_denoising","denoiser","denoising_input_passes","max_bounces","diffuse_bounces","glossy_bounces","transmission_bounces","transparent_max_bounces","sample_clamp_indirect","use_light_tree","caustics_reflective","caustics_refractive","blur_glossy","device","preview_samples","use_fast_gi","fast_gi_method") if hasattr(sc.cycles, p)])
print("RENDER_PROPS", [p for p in ("use_persistent_data","film_transparent","use_motion_blur","filter_size","use_compositing","use_sequencer","dither_intensity","use_border","use_freestyle","hair_type","use_high_quality_normals") if hasattr(sc.render, p)])
print("LIGHT_PROPS", [p.identifier for p in bpy.data.lights.new("L","POINT").bl_rna.properties if not p.is_readonly])
w = bpy.data.worlds.new("W"); print("WORLD", w.node_tree, [n.type for n in w.node_tree.nodes] if w.node_tree else None)
print("IMG", [i.identifier for i in sc.render.image_settings.bl_rna.properties["media_type"].enum_items])
