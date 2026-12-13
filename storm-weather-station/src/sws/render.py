# -*- coding: utf-8 -*-
"""Render settings, compositor (bloom) and render helpers shared by build and review tools."""
import math
import os

import bpy

from . import layout as L


def setup_render(engine="EEVEE", res=L.REF_RES, samples=16, look="AgX - Medium High Contrast",
                 exposure=0.0, bloom=True, pct=100):
    sc = bpy.context.scene
    eid = {"EEVEE": "BLENDER_EEVEE", "CYCLES": "CYCLES", "WORKBENCH": "BLENDER_WORKBENCH"}[engine]
    try:
        sc.render.engine = eid
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = pct
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.film_transparent = False
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = False
    sc.render.filter_size = 1.5
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = look
    except TypeError:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = exposure
    sc.view_settings.gamma = 1.0
    ee = sc.eevee
    ee.taa_render_samples = samples if engine == "EEVEE" else 16
    if engine == "EEVEE":
        ee.use_raytracing = True
        try:
            ee.ray_tracing_method = "SCREEN"
        except (TypeError, AttributeError):
            pass
        ee.use_fast_gi = True
        rt = ee.ray_tracing_options
        rt.resolution_scale = "1"
        rt.use_denoise = True
        rt.screen_trace_quality = 0.5
        rt.trace_max_roughness = 0.6
        ee.use_shadows = True
        ee.shadow_ray_count = 2
        ee.shadow_step_count = 8
        ee.shadow_resolution_scale = 1.0
        ee.use_volumetric_shadows = True
        ee.volumetric_tile_size = "8"
        ee.volumetric_samples = 64
        ee.volumetric_end = 220.0
        ee.use_overscan = True
        ee.overscan_size = 3.0
    if engine == "CYCLES":
        cy = sc.cycles
        cy.device = "CPU"
        cy.samples = samples
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.02
        cy.use_denoising = True
        cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        cy.max_bounces = 8
        cy.diffuse_bounces = 4
        cy.glossy_bounces = 4
        cy.transmission_bounces = 8
        cy.transparent_max_bounces = 12
        cy.sample_clamp_indirect = 8.0
        cy.use_light_tree = True
        cy.blur_glossy = 0.5
    if engine == "WORKBENCH":
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = True
        sh.show_cavity = True
        sh.cavity_type = "BOTH"
    if bloom:
        build_compositor()
    return sc


def _vignette(ng, src, strength, bottom=0.0):
    """Lens fall-off toward the corners (1 - strength * smoothstep(radius)) and, with `bottom`, a
    light falloff over the lowest third of the frame, where the reference sits markedly darker
    (outer wall, foot of the tower). Uniform coordinates: x in [-1, 1], y in [-H/W, H/W], y up."""
    ic = ng.nodes.new("CompositorNodeImageCoordinates")
    ic.location = (300, -350)
    ng.links.new(src, ic.inputs["Image"])
    ln = ng.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ln.location = (480, -350)
    ng.links.new(ic.outputs["Uniform"], ln.inputs[0])
    mr = ng.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.location = (640, -350)
    ng.links.new(ln.outputs["Value"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.62
    mr.inputs["From Max"].default_value = 1.25
    mul = ng.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    mul.location = (800, -350)
    ng.links.new(mr.outputs["Result"], mul.inputs[0])
    mul.inputs[1].default_value = -strength
    mul.inputs[2].default_value = 1.0
    fac = mul.outputs[0]
    if bottom > 0.0:
        dy = ng.nodes.new("ShaderNodeVectorMath")
        dy.operation = "DOT_PRODUCT"
        dy.location = (480, -600)
        ng.links.new(ic.outputs["Uniform"], dy.inputs[0])
        dy.inputs[1].default_value = (0.0, 1.0, 0.0)
        mr2 = ng.nodes.new("ShaderNodeMapRange")
        mr2.interpolation_type = "SMOOTHSTEP"
        mr2.location = (640, -600)
        ng.links.new(dy.outputs["Value"], mr2.inputs["Value"])
        mr2.inputs["From Min"].default_value = -0.667
        mr2.inputs["From Max"].default_value = -0.24
        f2 = ng.nodes.new("ShaderNodeMath")
        f2.operation = "MULTIPLY_ADD"
        f2.location = (800, -600)
        ng.links.new(mr2.outputs["Result"], f2.inputs[0])
        f2.inputs[1].default_value = bottom
        f2.inputs[2].default_value = 1.0 - bottom
        both = ng.nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        both.location = (880, -450)
        ng.links.new(fac, both.inputs[0])
        ng.links.new(f2.outputs[0], both.inputs[1])
        fac = both.outputs[0]
    cc = ng.nodes.new("CompositorNodeCombineColor")
    cc.location = (960, -350)
    for sock in ("Red", "Green", "Blue"):
        ng.links.new(fac, cc.inputs[sock])
    mx = ng.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.location = (1140, 0)
    mx.inputs[0].default_value = 1.0
    ng.links.new(src, [s for s in mx.inputs if s.identifier == "A_Color"][0])
    ng.links.new(cc.outputs[0], [s for s in mx.inputs if s.identifier == "B_Color"][0])
    return [s for s in mx.outputs if s.identifier == "Result_Color"][0]


def build_compositor(threshold=1.7, strength=0.10, size=0.50, fog=0.0, vignette=0.12, bottom=0.30):
    """Render layers -> Bloom glare -> group output (5.x compositor API). Only lamps and lightning
    pass the threshold: a wide bloom around the console digits washed the dark screen and the alarm
    tile next to them orange."""
    sc = bpy.context.scene
    old = bpy.data.node_groups.get("COMP_StormStation")
    if old:
        bpy.data.node_groups.remove(old)
    ng = bpy.data.node_groups.new("COMP_StormStation", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (0, 0)
    out = ng.nodes.new("NodeGroupOutput")
    out.location = (1400, 0)
    last = rl.outputs["Image"]
    if strength > 0:
        g = ng.nodes.new("CompositorNodeGlare")
        g.location = (300, 0)
        g.inputs["Type"].default_value = "Bloom"
        g.inputs["Quality"].default_value = "High"
        g.inputs["Threshold"].default_value = threshold
        g.inputs["Smoothness"].default_value = 0.4
        g.inputs["Strength"].default_value = strength
        g.inputs["Size"].default_value = size
        g.inputs["Saturation"].default_value = 1.0
        ng.links.new(last, g.inputs["Image"])
        last = g.outputs["Image"]
    if vignette > 0.0 or bottom > 0.0:
        last = _vignette(ng, last, vignette, bottom)
    ng.links.new(last, out.inputs[0])
    try:
        sc.compositing_node_group = ng
    except AttributeError:
        sc.use_nodes = True
        sc.node_tree = ng
    sc.render.use_compositing = True
    return ng


def render_to(path, camera=None, res=None, pct=None):
    sc = bpy.context.scene
    if camera is not None:
        sc.camera = bpy.data.objects[camera] if isinstance(camera, str) else camera
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    if pct:
        sc.render.resolution_percentage = pct
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path
