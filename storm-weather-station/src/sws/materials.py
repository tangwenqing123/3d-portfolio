# -*- coding: utf-8 -*-
"""Procedural, self-contained PBR materials (no external textures).

Every material is built from shader nodes so the .blend stays editable and pack-free.
Colours sampled from the reference are sRGB hex and converted to scene-linear here.
"""
import math

import bpy

from .common import coll  # noqa: F401  (keep package import order explicit)


def srgb(hexstr):
    """'#rrggbb' (sRGB) -> linear RGBA tuple."""
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def _mix_sockets(n):
    """(A, B, Result) colour sockets of a ShaderNodeMix in RGBA mode."""
    ins = {s.identifier: s for s in n.inputs}
    outs = {s.identifier: s for s in n.outputs}
    return ins["A_Color"], ins["B_Color"], outs["Result_Color"]


class NB:
    """Tiny node-tree builder."""

    def __init__(self, mat):
        self.mat = mat
        self.nt = mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.out = next(n for n in self.nt.nodes if n.type == "OUTPUT_MATERIAL")
        self.bsdf.location = (200, 0)
        self.out.location = (500, 0)
        self._x = -1400
        self._y = 0

    def node(self, type_, **props):
        """Create a node; socket inputs and node properties are both accepted as kwargs."""
        n = self.nt.nodes.new(type_)
        n.location = (self._x, self._y)
        self._y -= 220
        if self._y < -1400:
            self._y = 0
            self._x += 260
        for k, v in props.items():
            if self._try_in(n, k.replace("_", " "), v) or self._try_in(n, k, v):
                continue
            setattr(n, k.lower(), v)
        return n

    @classmethod
    def _try_in(cls, n, name, v):
        sock = cls._find_in(n, name)
        if sock is None:
            return False
        if isinstance(v, (int, float)) and sock.type == "RGBA":
            v = (v, v, v, 1.0)
        sock.default_value = v
        return True

    @staticmethod
    def _find_in(n, name):
        for s in n.inputs:
            if s.name == name or s.identifier == name:
                return s
        key = name.lower().replace(" ", "").replace("_", "")
        for s in n.inputs:
            if s.name.lower().replace(" ", "").replace("_", "") == key:
                return s
        return None

    def link(self, a, ao, b, bi):
        self.nt.links.new(a.outputs[ao] if isinstance(ao, str) else ao, self._find_in(b, bi))

    def _feed(self, sock, val):
        """Connect or set a socket from a literal, a node (first output) or a (node, output) tuple."""
        if isinstance(val, bpy.types.Node):
            self.nt.links.new(val.outputs[0], sock)
        elif isinstance(val, tuple) and len(val) == 2 and isinstance(val[0], bpy.types.Node):
            self.nt.links.new(val[0].outputs[val[1]], sock)
        elif isinstance(val, (int, float)) and sock.type == "RGBA":
            sock.default_value = (val, val, val, 1.0)
        else:
            sock.default_value = val

    def set(self, name, v):
        self._find_in(self.bsdf, name).default_value = v

    def mix(self, fac, a, b, blend="MIX"):
        """Colour mix node. fac/a/b may be values, nodes or (node, output) tuples."""
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        A, B, _ = _mix_sockets(n)
        self._feed(n.inputs[0], fac)
        self._feed(A, a)
        self._feed(B, b)
        return n

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, val in enumerate((a, b, c)):
            if val is not None:
                self._feed(n.inputs[i], val)
        return n

    def noise(self, scale, detail=2.0, rough=0.5, coords=None, distortion=0.0, dim="3D"):
        n = self.node("ShaderNodeTexNoise", noise_dimensions=dim)
        self._find_in(n, "Scale").default_value = scale
        self._find_in(n, "Detail").default_value = detail
        self._find_in(n, "Roughness").default_value = rough
        self._find_in(n, "Distortion").default_value = distortion
        if coords is not None:
            self._feed(self._find_in(n, "Vector"), coords)
        return n

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]
        cr.elements[0].color = stops[0][1]
        for pos, colr in stops[1:]:
            e = cr.elements.new(pos)
            e.color = colr
        self._feed(n.inputs[0], fac)
        return n

    def bump(self, height, strength=0.3, distance=0.02, normal_in=None):
        n = self.node("ShaderNodeBump")
        self._find_in(n, "Strength").default_value = strength
        self._find_in(n, "Distance").default_value = distance
        self._feed(self._find_in(n, "Height"), height)
        self.link(n, "Normal", self.bsdf, "Normal")
        if normal_in is not None:
            self._feed(self._find_in(n, "Normal"), normal_in)
        return n

    def coords(self):
        return self.node("ShaderNodeTexCoord")

    def obj_coords(self):
        tc = self.coords()
        return (tc, "Object")


def _new(name):
    mat = bpy.data.materials.new(name)
    return mat, NB(mat)


def _simple(name, color, rough=0.5, metallic=0.0, spec=0.5, coat=0.0, emission=None, emit_strength=0.0,
            sheen=0.0):
    mat, b = _new(name)
    b.set("Base Color", color)
    b.set("Roughness", rough)
    b.set("Metallic", metallic)
    b.set("Specular IOR Level", spec)
    if coat:
        b.set("Coat Weight", coat)
    if sheen:
        b.set("Sheen Weight", sheen)
    if emission is not None:
        b.set("Emission Color", emission)
        b.set("Emission Strength", emit_strength)
    return mat


# ---------------------------------------------------------------------------------------------- build
def build_materials():
    M = {}

    # --- terracotta render (outer ring wall): mottled plaster, cast in arc segments --------------
    # The reference's outer face is plain weathered terracotta with a seam every ~1.4 m, not bricks.
    mat, b = _new("MAT_Terracotta_Wall")
    tc = b.coords()
    n1 = b.noise(0.35, 3.0, 0.55, b.obj_coords())
    tint = b.ramp((n1, "Fac"), [(0.35, srgb("#614b3f")), (0.65, srgb("#917968"))])
    n1b = b.noise(3.5, 5.0, 0.6, b.obj_coords())
    mott = b.ramp((n1b, "Fac"), [(0.3, srgb("#d0b4a4")), (0.7, srgb("#fff4ea"))])
    col = b.mix(1.0, (tint, "Color"), (mott, "Color"), blend="MULTIPLY")
    # segment seams: 26 per turn (13.85 deg = 1.37 m on the outer face), none on the front centre
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(tc, "Object", sep, "Vector")
    ang = b.math("ARCTAN2", (sep, "Y"), (sep, "X"))
    seg = b.math("MULTIPLY_ADD", (ang, "Value"), 26.0 / (2.0 * math.pi), 0.5)
    frac = b.math("FRACT", (seg, "Value"))
    edge = b.math("MINIMUM", (frac, "Value"), b.math("SUBTRACT", 1.0, (frac, "Value")))
    seam = b.ramp((edge, "Value"), [(0.0, srgb("#b0a49c")), (0.010, srgb("#ffffff"))])
    sidx = b.math("FLOOR", (seg, "Value"))
    wn = b.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    b.link(sidx, "Value", wn, "W")
    stint = b.math("MULTIPLY_ADD", (wn, "Value"), 0.12, 0.94)
    col2 = b.mix(1.0, (col, "Result"), (seam, "Color"), blend="MULTIPLY")
    col3 = b.mix(1.0, (col2, "Result"), stint, blend="MULTIPLY")
    b.link(col3, "Result", b.bsdf, "Base Color")
    grain = b.noise(90.0, 3.0, 0.6, b.obj_coords())
    dents = b.noise(6.0, 4.0, 0.6, b.obj_coords())
    h = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.08, dents)
    h2 = b.math("MULTIPLY_ADD", (seam, "Color"), -0.6, h)
    b.bump(h2, strength=0.35, distance=0.02)
    b.set("Roughness", 0.78)
    M["wall"] = mat

    # --- smooth terracotta (coping, caps, podium steps, pads) ---------------------------------
    mat, b = _new("MAT_Terracotta_Coping")
    tc = b.coords()
    n1 = b.noise(1.6, 3.0, 0.5, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.3, srgb("#5d2413")), (0.7, srgb("#763a1c"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    grain = b.noise(70.0, 4.0, 0.6, b.obj_coords())
    b.bump((grain, "Fac"), strength=0.18, distance=0.01)
    b.set("Roughness", 0.66)
    M["terracotta"] = mat

    # --- glazed dark terracotta (wainscot band) -------------------------------------------------
    M["wainscot"] = _simple("MAT_Terracotta_Wainscot", srgb("#6e3d28"), rough=0.55)

    # --- inner plaster wall -------------------------------------------------------------------
    mat, b = _new("MAT_Plaster_Wall")
    tc = b.coords()
    n1 = b.noise(0.9, 4.0, 0.55, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.3, srgb("#9e8462")), (0.7, srgb("#c0a27e"))])
    # darker, cooler towards the floor (fake contact shading)
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(tc, "Object", sep, "Vector")
    zr = b.ramp((sep, "Z"), [(0.0, srgb("#6e6258")), (0.9, srgb("#ffffff"))])
    col2 = b.mix(1.0, (col, "Color"), (zr, "Color"), blend="MULTIPLY")
    b.link(col2, "Result", b.bsdf, "Base Color")
    n2 = b.noise(22.0, 5.0, 0.65, b.obj_coords())
    n3 = b.noise(160.0, 2.0, 0.5, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (n3, "Fac"), 0.25, n2)
    b.bump(hm, strength=0.22, distance=0.02)
    b.set("Roughness", 0.86)
    M["plaster"] = mat

    # --- floor: large pale paving slabs with thin, soft joints (per image_1 / image_2) ---------------
    mat, b = _new("MAT_Floor_Stone")
    tc = b.coords()
    slabs = b.node("ShaderNodeTexBrick")
    slabs.offset = 0.37                               # staggered joints
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Mortar Size"].default_value = 0.008
    slabs.inputs["Mortar Smooth"].default_value = 0.8
    slabs.inputs["Bias"].default_value = 0.0
    slabs.inputs["Brick Width"].default_value = 2.3
    slabs.inputs["Row Height"].default_value = 1.9
    slabs.inputs["Color1"].default_value = srgb("#c9ad8c")
    slabs.inputs["Color2"].default_value = srgb("#bfa384")
    slabs.inputs["Mortar"].default_value = srgb("#9c8e72")
    b.link(tc, "Object", slabs, "Vector")
    n1 = b.noise(0.9, 4.0, 0.55, b.obj_coords())
    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#dcc6b0")), (0.65, srgb("#fff2e2"))])
    col = b.mix(1.0, (slabs, "Color"), (mott, "Color"), blend="MULTIPLY")
    b.link(col, "Result", b.bsdf, "Base Color")
    grain = b.noise(110.0, 3.0, 0.6, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.04, (slabs, "Fac"))
    b.bump(hm, strength=0.25, distance=0.01)
    rr = b.math("MULTIPLY_ADD", (slabs, "Fac"), 0.10, 0.74)
    b.link(rr, "Value", b.bsdf, "Roughness")
    M["floor"] = mat

    # --- copper ---------------------------------------------------------------------------------
    mat, b = _new("MAT_Copper")
    tc = b.coords()
    n1 = b.noise(9.0, 3.0, 0.5, b.obj_coords())
    pat = b.ramp((n1, "Fac"), [(0.36, srgb("#a8633c")), (0.64, srgb("#d99566"))])
    b.link(pat, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 1.0)
    rr = b.math("MULTIPLY_ADD", (n1, "Fac"), 0.12, 0.22)
    b.link(rr, "Value", b.bsdf, "Roughness")
    M["copper"] = mat

    # --- teal painted metal -----------------------------------------------------------------------
    mat, b = _new("MAT_Teal_Metal")
    tc = b.coords()
    n1 = b.noise(6.0, 3.0, 0.5, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.35, srgb("#44655f")), (0.7, srgb("#6b8c84"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 0.20)
    b.set("Roughness", 0.42)
    M["teal"] = mat

    # --- cream ceramic / enamel (console body, pedestals, keys) -----------------------------------
    mat, b = _new("MAT_Cream_Ceramic")
    tc = b.coords()
    n1 = b.noise(2.5, 3.0, 0.5, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.35, srgb("#b39374")), (0.7, srgb("#d4b593"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    grain = b.noise(220.0, 2.0, 0.5, b.obj_coords())
    b.bump((grain, "Fac"), strength=0.06, distance=0.004)
    b.set("Roughness", 0.50)
    M["cream"] = mat

    # --- cabin stucco (smooth cream, trowel mottling) ------------------------------------------------
    mat, b = _new("MAT_Stucco_Cabin")
    tc = b.coords()
    n1 = b.noise(1.1, 4.0, 0.55, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.3, srgb("#c4a888")), (0.7, srgb("#e4ccae"))])
    n1b = b.noise(6.0, 3.0, 0.5, b.obj_coords())
    mott = b.ramp((n1b, "Fac"), [(0.35, srgb("#d9c3a8")), (0.65, srgb("#fff6ea"))])
    col2 = b.mix(1.0, (col, "Color"), (mott, "Color"), blend="MULTIPLY")
    b.link(col2, "Result", b.bsdf, "Base Color")
    grain = b.noise(160.0, 3.0, 0.6, b.obj_coords())
    n2 = b.noise(14.0, 4.0, 0.6, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (n2, "Fac"), 0.12, grain)
    b.bump(hm, strength=0.16, distance=0.01)
    b.set("Roughness", 0.78)
    M["stucco"] = mat

    # --- wooden door (vertical planks) -------------------------------------------------------------
    mat, b = _new("MAT_Wood_Door")
    tc = b.coords()
    mp = b.node("ShaderNodeMapping")
    b.link(tc, "Object", mp, "Vector")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.12)
    grain = b.noise(9.0, 5.0, 0.6, (mp, "Vector"))
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(tc, "Object", sep, "Vector")
    pl = b.math("MULTIPLY", (sep, "X"), 1.0 / 0.125)
    frac = b.math("WRAP", pl)
    frac.inputs[1].default_value = 1.0
    frac.inputs[2].default_value = 0.0
    groove = b.ramp((frac, "Value"), [(0.0, srgb("#3a1d10")), (0.08, srgb("#ffffff")), (0.92, srgb("#ffffff")), (1.0, srgb("#3a1d10"))])
    col = b.ramp((grain, "Fac"), [(0.35, srgb("#6a3a22")), (0.7, srgb("#a4653c"))])
    col2 = b.mix(1.0, (col, "Color"), (groove, "Color"), blend="MULTIPLY")
    b.link(col2, "Result", b.bsdf, "Base Color")
    hgt = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.25, groove)
    b.bump(hgt, strength=0.35, distance=0.01)
    b.set("Roughness", 0.52)
    M["wood"] = mat

    # --- summit rock / boulders (light grey-tan, fractured) ------------------------------------------
    mat, b = _new("MAT_Rock")
    tc = b.coords()
    n1 = b.noise(1.6, 6.0, 0.62, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.32, srgb("#35302c")), (0.52, srgb("#544e47")), (0.74, srgb("#6f665c"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    vor = b.node("ShaderNodeTexVoronoi", Feature="DISTANCE_TO_EDGE")
    vor.inputs["Scale"].default_value = 4.5
    b.link(tc, "Object", vor, "Vector")
    n2 = b.noise(26.0, 6.0, 0.7, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (vor, "Distance"), 0.5, n2)
    b.bump(hm, strength=0.5, distance=0.05)
    b.set("Roughness", 0.88)
    M["rock"] = mat

    # --- dark storm horns (blue-grey rock; relief painted by normal direction, feet in the cloud sea) --
    mat, b = _new("MAT_Mountain")
    tc = b.coords()
    geo = b.node("ShaderNodeNewGeometry")
    lit = b.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(geo, "Normal", lit, "Vector")
    lit.inputs[1].default_value = (-0.55, -0.60, 0.58)      # storm break: front-left, above the camera
    lit_scale = b.math("MULTIPLY", (lit, "Value"), 1.0, clamp=True)
    lit_scale.label = "lit_scale"        # the far variant (below) keeps only half of the painted light
    relief = b.ramp((lit_scale, "Value"), [(0.02, srgb("#262a34")), (0.30, srgb("#5e616d")), (0.62, srgb("#9c948c"))])
    n1 = b.noise(0.9, 6.0, 0.6, b.obj_coords())
    var = b.ramp((n1, "Fac"), [(0.3, srgb("#b9b4ae")), (0.7, srgb("#ffffff"))])
    col = b.mix(1.0, (relief, "Color"), (var, "Color"), blend="MULTIPLY")
    b.link(col, "Result", b.bsdf, "Base Color")
    b.set("Roughness", 0.95)
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(geo, "Position", sep, "Vector")
    haze = b.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    b.link(sep, "Z", haze, "Value")
    haze.inputs["From Min"].default_value = -3.0
    haze.inputs["From Max"].default_value = -8.0
    # only the cloud sea hugging the summit: the peaks framed by the portholes stay crisp
    flat = b.node("ShaderNodeVectorMath", operation="MULTIPLY")
    b.link(geo, "Position", flat, "Vector")
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    rad = b.node("ShaderNodeVectorMath", operation="LENGTH")
    b.nt.links.new(flat.outputs[0], rad.inputs[0])
    near = b.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    b.nt.links.new(rad.outputs["Value"], near.inputs["Value"])
    near.inputs["From Min"].default_value = 11.0
    near.inputs["From Max"].default_value = 16.0
    near.inputs["To Min"].default_value = 1.0
    near.inputs["To Max"].default_value = 0.0
    # the cloud sea hugging the summit hazes fully, the far peaks (seen through the portholes)
    # partly, so their feet sit in mist instead of ending in black
    far = b.math("MULTIPLY_ADD", (near, "Result"), 0.85, 0.15)
    haze_f = b.math("MULTIPLY", (haze, "Result"), (far, "Value"))
    em = b.node("ShaderNodeEmission")
    haze_col = b.mix(1.0, (0.085, 0.09, 0.105, 1.0), (0.135, 0.14, 0.16, 1.0), blend="MIX")
    n3 = b.noise(0.25, 3.0, 0.5, b.obj_coords())
    b.nt.links.new(n3.outputs["Fac"], haze_col.inputs[0])
    b.link(haze_col, "Result", em, "Color")
    # distant rock reads as painted relief: mostly self-lit, so scene lights cannot blacken it
    core = b.node("ShaderNodeEmission")
    b.link(col, "Result", core, "Color")
    core.inputs["Strength"].default_value = 0.9
    lit_mix = b.node("ShaderNodeMixShader")
    lit_mix.inputs[0].default_value = 0.72
    b.nt.links.new(b.bsdf.outputs[0], lit_mix.inputs[1])
    b.nt.links.new(core.outputs[0], lit_mix.inputs[2])
    mixs = b.node("ShaderNodeMixShader")
    b.link(haze_f, "Value", mixs, "Fac")
    b.nt.links.new(lit_mix.outputs[0], mixs.inputs[1])
    b.nt.links.new(em.outputs[0], mixs.inputs[2])
    b.nt.links.new(mixs.outputs[0], b.out.inputs["Surface"])
    M["mountain"] = mat
    # the low peaks framed by the portholes are dark silhouettes in the reference: the terrain
    # gives their faces this variant, which keeps only half of the painted light
    mfar = mat.copy()
    mfar.name = "MAT_Mountain_Far"
    assert mfar.node_tree is not mat.node_tree, "material copy shares its node tree"
    next(n for n in mfar.node_tree.nodes if n.label == "lit_scale").inputs[1].default_value = 0.5
    M["mountain_far"] = mfar

    # --- simple materials -----------------------------------------------------------------------------
    M["orange"] = _simple("MAT_Orange_Button", srgb("#e08a2a"), rough=0.30, coat=0.4)
    M["dark_text"] = _simple("MAT_Dark_Teal_Text", srgb("#16302f"), rough=0.45)
    M["label"] = _simple("MAT_Label_Emboss", srgb("#5c3a24"), rough=0.6)
    M["screen"] = _simple("MAT_Screen_Dark", srgb("#0a101c"), rough=0.50, spec=0.3)   # matte: no amber mirror image
    M["tile"] = _simple("MAT_Alarm_Tile_Dark_Teal", srgb("#1d3a38"), rough=0.65)
    M["cushion"] = _simple("MAT_Fabric_Cushion", srgb("#27433d"), rough=0.92, sheen=0.6)
    M["mat"] = _simple("MAT_Doormat_Teal", srgb("#33564f"), rough=0.95)
    M["interior"] = _simple("MAT_Interior_Warm_Plaster", srgb("#d8b48c"), rough=0.85)
    M["cabin_floor"] = _simple("MAT_Interior_Floor", srgb("#3a2c22"), rough=0.8)
    M["glass_blue"] = _simple("MAT_Glass_Opaque_Blue", srgb("#5f7786"), rough=0.06, spec=0.7, coat=0.5)
    M["thermo_face"] = _simple("MAT_Thermo_Face", srgb("#e6dccb"), rough=0.5)
    M["red"] = _simple("MAT_Mercury_Red", srgb("#c8321e"), rough=0.3, coat=0.3)
    M["blue"] = _simple("MAT_Tick_Blue", srgb("#2d5d9a"), rough=0.5)
    M["black"] = _simple("MAT_Needle_Black", srgb("#14120f"), rough=0.45)
    M["ground_sym"] = _simple("MAT_Ground_Symbol", srgb("#d9b98a"), rough=0.4, metallic=0.5)
    M["windsock"] = _windsock()
    M["glass"], M["glass_inner"] = _porthole_glass()

    # --- emissives ------------------------------------------------------------------------------------
    M["emit_core"] = _simple("MAT_Emit_Lightning_Core", (1, 1, 1, 1), emission=(0.86, 0.94, 1.0, 1.0), emit_strength=40.0)
    M["emit_glow"] = _simple("MAT_Emit_Lightning_Glow", (1, 1, 1, 1), emission=(0.36, 0.62, 1.0, 1.0), emit_strength=1.7)
    M["emit_lantern"] = _simple("MAT_Emit_Lantern", (1, 1, 1, 1), emission=(1.0, 0.50, 0.15, 1.0), emit_strength=5.0)
    M["emit_cabin"] = _simple("MAT_Emit_Cabin_Lamp", (1, 1, 1, 1), emission=(1.0, 0.60, 0.26, 1.0), emit_strength=16.0)
    # console readouts glow just past the bloom threshold: bright enough to read as lit, not so
    # bright that AgX bleaches them to white
    M["emit_seg"] = _simple("MAT_Emit_Segment_Amber", (1, 1, 1, 1), emission=(1.0, 0.66, 0.34, 1.0), emit_strength=1.2)
    M["emit_lock"] = _simple("MAT_Emit_Lock_Cyan", (1, 1, 1, 1), emission=(0.40, 1.0, 0.86, 1.0), emit_strength=1.8)
    M["emit_bolt_icon"] = _simple("MAT_Amber_Bolt_Icon", srgb("#f08a2a"), rough=0.5,
                                  emission=(1.0, 0.40, 0.06, 1.0), emit_strength=0.6)
    return M


def _windsock():
    mat, b = _new("MAT_Windsock_Striped")
    tc = b.coords()
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(tc, "Object", sep, "Vector")
    # stripes along the cone axis (object X): 0.13 m period
    s = b.math("DIVIDE", (sep, "X"), 0.145)
    w = b.math("WRAP", s)
    w.inputs[1].default_value = 1.0
    w.inputs[2].default_value = 0.0
    col = b.ramp((w, "Value"), [(0.0, srgb("#d2653f")), (0.5, srgb("#d2653f")), (0.52, srgb("#efe2d0")), (1.0, srgb("#efe2d0"))],
                 interp="CONSTANT")
    b.link(col, "Color", b.bsdf, "Base Color")
    b.set("Roughness", 0.85)
    b.set("Sheen Weight", 0.4)
    return mat


def _porthole_glass():
    """Nearly clear thin glass: transparent + a touch of glossy reflection."""
    mat, b = _new("MAT_Glass_Porthole")
    nt = b.nt
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.03          # clear glass
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.022
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], b.out.inputs["Surface"])
    mat2 = mat.copy()
    mat2.name = "MAT_Glass_Porthole_Inner"
    for m in (mat, mat2):                 # EEVEE: smooth (non-dithered) transparency, light passes through
        m.surface_render_method = "BLENDED"
        m.use_transparent_shadow = True
        m.use_backface_culling = False
    return mat, mat2
