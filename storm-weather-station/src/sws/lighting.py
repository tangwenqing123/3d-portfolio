# -*- coding: utf-8 -*-
"""Lighting rig and the storm sky.

Lighting per the reference: one soft key from the upper left-front (shadows in the courtyard
fall to the right-back, the mountains' left faces are lit), a weak cool fill from the camera
side, cool rim from the back-right, warm practicals (two wall lanterns, cabin interior) and the
cold blue-white discharge light on top of the accumulator.

The storm sky itself is the gnomonic texture pair from skytex.py: camera rays see it mapped
around the hero camera axis; shading rays get a dim blue-grey dome (reflections/ambient).
"""
import math
import os

import bpy
from mathutils import Vector

from . import layout as L
from .common import coll, polar

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")


def _image(fname, name, srgb):
    path = os.path.join(TEX_DIR, fname)
    img = bpy.data.images.get(name) or bpy.data.images.load(path, check_existing=False)
    img.name = name
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    if not img.packed_file:
        img.pack()
    return img


def build_lighting(M, info=None):
    col = coll("COL_Lights", "COL_StormStation")
    sc = bpy.context.scene
    build_world(sc, dome=0.80)
    lights = {}

    def area(name, loc, target, size, energy, color, size_y=None):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        col.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lights[name] = ob
        return ob

    def point(name, loc, energy, color, radius):
        ld = bpy.data.lights.new(name, "POINT")
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        ob = bpy.data.objects.new(name, ld)
        col.objects.link(ob)
        ob.location = loc
        lights[name] = ob
        return ob

    # key: soft overcast break, upper left-front -> shadows fall to the right-back
    # the reference is lit top-down: the floor is the brightest zone, vertical faces sit ~35 % darker
    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1330.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 370.0, (0.86, 0.90, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 500.0, (0.74, 0.82, 1.0), size_y=6.0)
    for i, az in enumerate(L.LANTERN_AZ):
        p = polar(L.R_IN - 0.075, az, L.LANTERN_Z[i])
        point(f"LGT_Lantern_{i + 1}", p, 9.0, (1.0, 0.58, 0.24), 0.06)
    if info and "cabin" in info:
        point("LGT_Cabin_Interior", info["cabin"]["lamp"], 18.0, (1.0, 0.60, 0.26), 0.06)
    if info and "accumulator" in info:
        top = Vector(info["accumulator"]["sphere_top"])
        point("LGT_Discharge_Core", top + Vector((0.0, 0.0, 0.28)), 70.0, (0.62, 0.78, 1.0), 0.10)
        point("LGT_Discharge_Bolt", Vector(info["accumulator"]["bolt_top"]), 22.0, (0.56, 0.74, 1.0), 0.08)
    return lights


def build_world(sc, strength=1.25, streak=3.2, dome=1.0):
    """Camera rays: gnomonic storm-sky texture around the hero camera axis + HDR lightning.
    Shading rays: dim blue-grey dome so copper and glass pick up believable reflections."""
    w = bpy.data.worlds.get("WORLD_Storm") or bpy.data.worlds.new("WORLD_Storm")
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    sky = _image("sky_storm.png", "TEX_Sky_Storm", True)
    stk = _image("sky_storm_streak.png", "TEX_Sky_Storm_Streak", False)

    pos = Vector(L.CAM_POS)
    axis = (Vector(L.CAM_TARGET) - pos).normalized()
    right = axis.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(axis).normalized()
    f_px = L.CAM_LENS / 36.0 * L.REF_RES[0]          # focal length in hero-frame pixels

    def node(type_, x, y, **props):
        n = nt.nodes.new(type_)
        n.location = (x, y)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def math(op, a, b, x, y, c=None):
        n = node("ShaderNodeMath", x, y, operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, n.inputs[i])
            elif hasattr(v, "outputs"):
                # DOT_PRODUCT / LENGTH vector nodes expose the result as "Value" (outputs[0] passes the vector through)
                nt.links.new(v.outputs["Value"] if "Value" in v.outputs else v.outputs[0], n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n

    def dot(v, x, y):
        n = node("ShaderNodeVectorMath", x, y, operation="DOT_PRODUCT")
        n.inputs[1].default_value = v
        return n

    # EEVEE gives no usable "Generated" in the world: the ray direction is -Geometry.Incoming
    geo = node("ShaderNodeNewGeometry", -1600, 300)
    view = node("ShaderNodeVectorMath", -1450, 150, operation="SCALE")
    view.inputs["Scale"].default_value = -1.0
    nt.links.new(geo.outputs["Incoming"], view.inputs[0])
    za = dot(axis[:], -1250, 100)
    xa = dot(right[:], -1250, 300)
    va = dot(up[:], -1250, -100)
    for d in (za, xa, va):
        nt.links.new(view.outputs[0], d.inputs[0])
    u = math("MULTIPLY_ADD", math("DIVIDE", xa, za, -1000, 300), f_px / L.REF_RES[0], -800, 300, 0.5)
    v = math("MULTIPLY_ADD", math("DIVIDE", va, za, -1000, -100), f_px / L.REF_RES[1], -800, -100, 0.5)
    comb = node("ShaderNodeCombineXYZ", -600, 150)
    nt.links.new(u.outputs[0], comb.inputs["X"])
    nt.links.new(v.outputs[0], comb.inputs["Y"])

    # outside the hero frame (other cameras, reflections) fade into a plain storm gradient
    du = math("ABSOLUTE", math("SUBTRACT", u, 0.5, -650, 470), None, -500, 470)
    dv = math("ABSOLUTE", math("SUBTRACT", v, 0.5, -650, 560), None, -500, 560)
    dd = math("MAXIMUM", du, dv, -350, 500)
    inside = node("ShaderNodeMapRange", -200, 500, interpolation_type="SMOOTHSTEP")
    nt.links.new(dd.outputs[0], inside.inputs["Value"])
    inside.inputs["From Min"].default_value = 0.5
    inside.inputs["From Max"].default_value = 0.60
    inside.inputs["To Min"].default_value = 1.0
    inside.inputs["To Max"].default_value = 0.0

    def image(img, x, y):
        n = node("ShaderNodeTexImage", x, y, interpolation="Linear", extension="EXTEND")
        n.image = img
        nt.links.new(comb.outputs["Vector"], n.inputs["Vector"])
        return n

    t_sky = image(sky, -400, 350)
    t_stk = image(stk, -400, 0)
    tint = node("ShaderNodeMix", -100, 0, data_type="RGBA", blend_type="MULTIPLY")
    tint.inputs[0].default_value = 1.0
    A, B = [s for s in tint.inputs if s.identifier == "A_Color"][0], [s for s in tint.inputs if s.identifier == "B_Color"][0]
    stk_m = math("MULTIPLY", t_stk.outputs["Color"], None, -200, 0)
    nt.links.new(inside.outputs["Result"], stk_m.inputs[1])
    nt.links.new(stk_m.outputs[0], A)
    B.default_value = (0.85 * streak, 0.92 * streak, 1.0 * streak, 1.0)
    far_z = node("ShaderNodeSeparateXYZ", -400, -250)
    nt.links.new(view.outputs[0], far_z.inputs["Vector"])
    far = node("ShaderNodeValToRGB", -200, -250)
    fc = far.color_ramp
    fc.elements[0].position, fc.elements[0].color = 0.0, (0.085, 0.09, 0.105, 1.0)     # cloud sea below
    fc.elements[1].position, fc.elements[1].color = 0.45, (0.040, 0.042, 0.053, 1.0)
    e = fc.elements.new(0.8)
    e.color = (0.020, 0.021, 0.029, 1.0)                                                 # dark deck above
    fz = math("MULTIPLY_ADD", far_z.outputs["Z"], 0.5, -350, -250, 0.5)
    nt.links.new(fz.outputs[0], far.inputs[0])
    framed = node("ShaderNodeMix", 150, 420, data_type="RGBA", blend_type="MIX")
    A0, B0 = [s for s in framed.inputs if s.identifier == "A_Color"][0], [s for s in framed.inputs if s.identifier == "B_Color"][0]
    nt.links.new(inside.outputs["Result"], framed.inputs[0])
    nt.links.new(far.outputs["Color"], A0)
    nt.links.new(t_sky.outputs["Color"], B0)
    add = node("ShaderNodeMix", 150, 200, data_type="RGBA", blend_type="ADD")
    add.inputs[0].default_value = 1.0
    A2, B2 = [s for s in add.inputs if s.identifier == "A_Color"][0], [s for s in add.inputs if s.identifier == "B_Color"][0]
    nt.links.new([s for s in framed.outputs if s.identifier == "Result_Color"][0], A2)
    nt.links.new([s for s in tint.outputs if s.identifier == "Result_Color"][0], B2)
    emit = node("ShaderNodeEmission", 400, 250)
    emit.inputs["Strength"].default_value = strength
    nt.links.new([s for s in add.outputs if s.identifier == "Result_Color"][0], emit.inputs["Color"])

    # ambient dome for shading rays (cloud sea below is a little brighter than the deck above)
    gsep = node("ShaderNodeSeparateXYZ", -800, -500)
    nt.links.new(view.outputs[0], gsep.inputs["Vector"])
    grad = math("ADD", math("MULTIPLY", gsep.outputs["Z"], 0.5, -600, -500), 0.5, -450, -500)
    ramp = node("ShaderNodeValToRGB", -300, -500)
    cr = ramp.color_ramp
    # the lighting dome is the bright overcast the reference implies (a soft box for the
    # metals and the courtyard); only the camera sees the dark painted storm deck
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.16, 0.155, 0.16, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.18, 0.185, 0.20, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.46, 0.48, 0.53, 1.0)
    e = cr.elements.new(1.0)
    e.color = (1.30, 1.32, 1.38, 1.0)
    nt.links.new(grad.outputs[0], ramp.inputs[0])
    # metals need a brighter room than the storm deck suggests: glossy rays see the dome
    # boosted (Cycles honours "Is Glossy Ray"; EEVEE ignores the branch)
    lp = node("ShaderNodeLightPath", 400, 550)
    boost = node("ShaderNodeMix", 250, -700, data_type="RGBA", blend_type="MULTIPLY")
    boost.inputs[0].default_value = 1.0
    Ab, Bb = [s for s in boost.inputs if s.identifier == "A_Color"][0], [s for s in boost.inputs if s.identifier == "B_Color"][0]
    nt.links.new(ramp.outputs["Color"], Ab)
    Bb.default_value = (2.4, 2.4, 2.4, 1.0)
    lift = node("ShaderNodeMix", 420, -700, data_type="RGBA", blend_type="ADD")
    lift.inputs[0].default_value = 1.0
    Al, Bl = [s for s in lift.inputs if s.identifier == "A_Color"][0], [s for s in lift.inputs if s.identifier == "B_Color"][0]
    nt.links.new([s for s in boost.outputs if s.identifier == "Result_Color"][0], Al)
    Bl.default_value = (0.10, 0.105, 0.12, 1.0)
    gsel = node("ShaderNodeMix", 600, -300, data_type="RGBA", blend_type="MIX")
    Ag, Bg = [s for s in gsel.inputs if s.identifier == "A_Color"][0], [s for s in gsel.inputs if s.identifier == "B_Color"][0]
    nt.links.new(lp.outputs["Is Glossy Ray"], gsel.inputs[0])
    nt.links.new(ramp.outputs["Color"], Ag)
    nt.links.new([s for s in lift.outputs if s.identifier == "Result_Color"][0], Bg)
    bg = node("ShaderNodeBackground", 800, -300)
    bg.inputs["Strength"].default_value = dome
    nt.links.new([s for s in gsel.outputs if s.identifier == "Result_Color"][0], bg.inputs["Color"])
    mx = node("ShaderNodeMixShader", 650, 0)
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(emit.outputs[0], mx.inputs[2])
    out = node("ShaderNodeOutputWorld", 900, 0)
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return w
