"""Shared helpers for the Factory Line 360 reconstruction.

All units are meters (1 BU = 1 m), floor at Z=0, hall centered on origin.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

DEG = math.radians

ROOT = "Factory_Line_360"
SUBS = {
    "shell": "ENV_Shell",
    "conveyor": "ENV_Conveyor",
    "stations": "ENV_Stations",
    "equipment": "ENV_Equipment",
    "storage": "ENV_Storage",
    "logistics": "ENV_Logistics",
    "signage": "ENV_Signage",
    "figures": "ENV_Figures",
    "lights": "LTG_Lights",
    "cameras": "CAM_Cameras",
    "helpers": "REF_Helpers",
}


# ---------------------------------------------------------------------------
# collections / material helpers
# ---------------------------------------------------------------------------
def ensure_root():
    root = bpy.data.collections.get(ROOT)
    if root is None:
        root = bpy.data.collections.new(ROOT)
        bpy.context.scene.collection.children.link(root)
    for key, sub in SUBS.items():
        c = bpy.data.collections.get(sub)
        if c is None:
            c = bpy.data.collections.new(sub)
            root.children.link(c)
    return root


def col(key):
    ensure_root()
    return bpy.data.collections[SUBS[key]]


def set_units():
    us = bpy.context.scene.unit_settings
    us.system = "METRIC"
    us.scale_length = 1.0
    us.length_unit = "METERS"


def _bsdf(m):
    return m.node_tree.nodes.get("Principled BSDF") or next(
        n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
    )


def mat(name, base, metallic=0.0, rough=0.5, emission=None, emission_strength=0.0):
    """Create (or reuse) a simple Principled material. `base` is linear RGB."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (base[0], base[1], base[2], 1.0)
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (base[0], base[1], base[2], 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = emission_strength
    return m


def mat_emit(name, color, strength):
    m = mat(name, (0.02, 0.02, 0.02), 0.0, 0.4, emission=color, emission_strength=strength)
    return m


def mat_noise(name, base_a, base_b, metallic=0.0, rough_a=0.35, rough_b=0.6,
              scale=6.0, bump=0.1, bump_scale=8.0):
    """Procedural two-tone material with noise-driven albedo/roughness/bump."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*base_a, 1.0)
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-900, 0)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-650, 120)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*base_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*base_b, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = metallic
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.location = (-650, -80)
    rr.inputs["From Min"].default_value = 0.0
    rr.inputs["From Max"].default_value = 1.0
    rr.inputs["To Min"].default_value = rough_a
    rr.inputs["To Max"].default_value = rough_b
    nt.links.new(noise.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.location = (-420, -320)
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.02
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.location = (-900, -380)
        fine.inputs["Scale"].default_value = bump_scale
        fine.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
        nt.links.new(fine.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_concrete():
    m = mat_noise(
        "M_Concrete_Floor",
        (0.145, 0.140, 0.130), (0.265, 0.255, 0.238),
        metallic=0.0, rough_a=0.55, rough_b=0.78, scale=2.2, bump=0.16, bump_scale=18.0,
    )
    return m


def mat_cladding():
    return mat_noise(
        "M_Wall_Cladding",
        (0.40, 0.42, 0.44), (0.52, 0.54, 0.56),
        metallic=0.15, rough_a=0.42, rough_b=0.6, scale=3.0, bump=0.06, bump_scale=6.0,
    )


def mat_metal_noise(name, a, b, metallic=0.9, rough_a=0.28, rough_b=0.5, scale=5.0, bump=0.05):
    return mat_noise(name, a, b, metallic=metallic, rough_a=rough_a, rough_b=rough_b,
                     scale=scale, bump=bump, bump_scale=10.0)


def make_screen_image(name, style="dashboard", seed=0):
    """Generate a flat UI image (packed) for emissive screens."""
    W, H = 1024, 512
    if style == "station":
        W, H = 512, 384
    rng = np.random.default_rng(seed)
    px = np.zeros((H, W, 4), dtype=np.float32)
    px[..., 3] = 1.0

    def rect(x0, y0, x1, y1, color):
        x0, x1 = int(max(0, x0)), int(min(W, x1))
        y0, y1 = int(max(0, y0)), int(min(H, y1))
        px[y0:y1, x0:x1, :3] = color

    bg = (0.012, 0.028, 0.05)
    rect(0, 0, W, H, bg)
    if style == "dashboard":
        rect(0, H - 70, W, H, (0.03, 0.15, 0.33))          # header (image bottom-up)
        rect(0, H - 74, W, H - 70, (0.08, 0.42, 0.75))
        # faux nav / text lines
        for i in range(6):
            rect(30 + i * 150, H - 52, 30 + i * 150 + 100, H - 40, (0.35, 0.55, 0.7))
        # KPI cards
        for i in range(3):
            x0 = 40 + i * 320
            rect(x0, 250, x0 + 290, 400, (0.02, 0.06, 0.11))
            rect(x0, 250, x0 + 290, 254, (0.05, 0.35, 0.6))
        # bar chart
        for i in range(14):
            h = int(40 + (rng.random() * 0.35 + 0.3) * 180)
            x = 60 + i * 20
            rect(x, 70, x + 12, 70 + h, (0.06, 0.55, 0.78))
        # line chart
        for x in range(40, 980, 8):
            y = int(300 + 30 * math.sin(x * 0.03) + rng.normal(0, 4))
            rect(x, y, x + 8, y + 3, (0.55, 0.82, 0.95))
        # footer status strip
        rect(0, 0, W, 26, (0.02, 0.09, 0.16))
        for i in range(8):
            rect(20 + i * 120, 8, 90 + i * 120, 18, (0.1, 0.45, 0.6))
    elif style == "station":
        rect(0, H - 46, W, H, (0.03, 0.14, 0.3))
        rect(14, H - 38, 190, H - 22, (0.4, 0.65, 0.85))     # title
        rect(14, 20, W - 14, H - 60, (0.02, 0.05, 0.09))     # content panel
        for i in range(4):
            y = 50 + i * 62
            rect(30, y, 200, y + 10, (0.3, 0.45, 0.6))
            rect(30, y + 20, 200 + int(rng.random() * 100), y + 28, (0.08, 0.55, 0.8))
        for i in range(5):
            rect(270, 50 + i * 42, 480, 60 + i * 42, (0.06, 0.2, 0.32))
        rect(270, 50, 350, 58, (0.1, 0.7, 0.85))
    elif style == "andon":
        rect(0, 0, W, H, (0.01, 0.02, 0.04))
        rect(30, 60, W - 30, H - 60, (0.02, 0.08, 0.14))
        for i in range(9):
            rect(70 + i * 100, 110, 140 + i * 100, 180, (0.05, 0.4, 0.65))
        rect(40, 40, W - 40, 54, (0.1, 0.6, 0.8))

    img = bpy.data.images.new(name, width=W, height=H, alpha=True)
    img.pixels.foreach_set(px.ravel())
    img.file_format = "PNG"
    img.pack()
    return img


def mat_screen(name, style="dashboard", seed=0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = _bsdf(m)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = make_screen_image(f"T_{name[2:] if name.startswith('M_') else name}_UI", style, seed)
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 2.2
    b.inputs["Base Color"].default_value = (0.005, 0.01, 0.02, 1.0)
    b.inputs["Roughness"].default_value = 0.25
    return m


# ---------------------------------------------------------------------------
# mesh building
# ---------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates primitive islands into one mesh object."""

    def __init__(self, name, material, collection):
        self.name = name
        self.material = material
        self.collection = collection
        self.bm = bmesh.new()

    # -- primitives ---------------------------------------------------------
    def box(self, size, loc, rot=(0, 0, 0), bevel=0.0, segments=2):
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = set(ret["verts"])
        M = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4() \
            @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.transform(self.bm, matrix=M, verts=list(verts))
        if bevel > 0:
            nv = list(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in verts and e.verts[1] in verts]
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, segments=segments,
                            affect="EDGES", clamp_overlap=True)
        return self

    def cyl(self, radius, depth, loc, axis="Z", segments=16, rot=(0, 0, 0), r2=None):
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segments,
                                    radius1=radius, radius2=(radius if r2 is None else r2),
                                    depth=depth)
        verts = list(ret["verts"])
        base_rot = {"Z": (0, 0, 0), "Y": (DEG(90), 0, 0), "X": (0, DEG(90), 0)}[axis]
        M = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4() \
            @ Euler(base_rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        return self

    def sphere(self, radius, loc, segs=16, rings=8, scale=(1, 1, 1)):
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=radius)
        verts = list(ret["verts"])
        M = Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((*scale, 1.0))
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        return self

    def tube(self, p1, p2, radius, segments=12, r2=None):
        p1, p2 = Vector(p1), Vector(p2)
        d = p2 - p1
        length = d.length
        if length < 1e-6:
            return self
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segments,
                                    radius1=radius, radius2=(radius if r2 is None else r2),
                                    depth=length)
        verts = list(ret["verts"])
        M = Matrix.Translation((p1 + p2) / 2) @ q.to_matrix().to_4x4()
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        return self

    def beam(self, p1, p2, width, height, bevel=0.0):
        p1, p2 = Vector(p1), Vector(p2)
        d = p2 - p1
        length = d.length
        if length < 1e-6:
            return self
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = set(ret["verts"])
        M = Matrix.Translation((p1 + p2) / 2) @ q.to_matrix().to_4x4() \
            @ Matrix.Diagonal((width, height, length, 1.0))
        bmesh.ops.transform(self.bm, matrix=M, verts=list(verts))
        if bevel > 0:
            edges = [e for e in self.bm.edges if e.verts[0] in verts and e.verts[1] in verts]
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, segments=2,
                            affect="EDGES", clamp_overlap=True)
        return self

    # -- finish -------------------------------------------------------------
    def finish(self, smooth=False, name=None):
        me = bpy.data.meshes.new(name or self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        if self.material:
            me.materials.append(self.material)
        if smooth:
            for p in me.polygons:
                p.use_smooth = len(p.vertices) <= 4
        ob = bpy.data.objects.new(name or self.name, me)
        self.collection.objects.link(ob)
        return ob


def prim_box(name, size, loc, material, collection, rot=(0, 0, 0), bevel=0.0, smooth=False):
    return MeshBuilder(name, material, collection).box(size, loc, rot, bevel).finish(smooth)


def prim_cyl(name, radius, depth, loc, material, collection, axis="Z", segments=16, rot=(0, 0, 0), smooth=True):
    return MeshBuilder(name, material, collection).cyl(radius, depth, loc, axis, segments, rot).finish(smooth)


def plane(name, w, h, loc, material, collection, rot=(0, 0, 0)):
    """Single quad with a 0..1 UV map."""
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2.0, h / 2.0
    me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)])
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def text_obj(name, body, size, loc, material, collection, rot=(0, 0, 0), extrude=0.012,
             align="CENTER", space_line=0.9):
    cu = bpy.data.curves.new(name, type="FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.space_line = space_line
    if material:
        cu.materials.append(material)
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def join_objs(objs, name, collection=None):
    """Join objects (preserving materials) into the first one; safe in background."""
    objs = [o for o in objs if o and o.name in bpy.data.objects]
    if not objs:
        return None
    base = objs[0]
    if len(objs) > 1:
        vl = bpy.context.view_layer
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        vl.objects.active = base
        bpy.ops.object.join()
        for o in bpy.context.selected_objects:
            o.select_set(False)
    base.name = name
    base.data.name = name
    if collection and base.name not in collection.objects:
        for c in list(base.users_collection):
            c.objects.unlink(base)
        collection.objects.link(base)
    return base


def empty_collection_cleanup():
    for c in list(bpy.data.collections):
        if not c.objects and c.name not in SUBS.values() and c.name != ROOT:
            if len(c.children) == 0:
                bpy.data.collections.remove(c)


# ---------------------------------------------------------------------------
# lights / cameras / scene
# ---------------------------------------------------------------------------
def area_light(name, loc, size, energy, color=(1, 1, 1), rot=(0, 0, 0), shape="RECTANGLE",
               size_y=None, collection=None):
    c = collection or col("lights")
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = shape
    ld.size = size[0]
    if size_y is not None:
        ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    c.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def point_light(name, loc, energy, color=(1, 1, 1), radius=0.08, collection=None):
    c = collection or col("lights")
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    c.objects.link(ob)
    ob.location = loc
    return ob


def spot_light(name, loc, target, energy, color=(1, 1, 1), size=0.5, blend=0.4, collection=None):
    c = collection or col("lights")
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.energy = energy
    ld.color = color
    ld.spot_size = DEG(65)
    ld.spot_blend = blend
    ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    c.objects.link(ob)
    ob.location = loc
    direction = Vector(target) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


def camera(name, loc, target, lens=26.0, res=None, pano=False, collection=None):
    c = collection or col("cameras")
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 100.0
    if pano:
        cd.type = "PANO"
        try:
            cd.panorama_type = "EQUIRECTANGULAR"
        except Exception:
            pass
    ob = bpy.data.objects.new(name, cd)
    c.objects.link(ob)
    ob.location = loc
    direction = Vector(target) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if res:
        ob["render_res"] = res
    return ob


def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("SAVED", path)


def finish_scene():
    """Purge orphans/pack images and print scene stats."""
    for m in bpy.data.materials:
        m.use_fake_user = True
    for img in bpy.data.images:
        if img.users:
            img.use_fake_user = True
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    tris = 0
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print(f"STATS objects={len(bpy.data.objects)} meshes={len(bpy.data.meshes)} "
          f"materials={len(bpy.data.materials)} tris={tris}")
