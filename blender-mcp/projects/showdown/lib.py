"""Shared helpers for SUPERPOWER SHOWDOWN build scripts (run inside Blender 5.3)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

ASSETS = os.environ.get("SHOWDOWN_ASSETS", "/tmp/blender-projects/showdown/assets")
TEX = ASSETS + "/tex/"


# ---------- collections ----------
def coll(name, parent=None, clear=False):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    if clear:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for ch in list(c.children_recursive):
            bpy.data.collections.remove(ch)
    return c


def link(o, c):
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    c.objects.link(o)
    return o


def obj(name, mesh, c, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, mesh)
    c.objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    return o


# ---------- mesh primitives via bmesh (no operators: works from the MCP timer) ----------
def bm_to_mesh(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def box_mesh(name, sx, sy, sz, origin_bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if origin_bottom:
        bmesh.ops.translate(bm, vec=(0, 0, sz / 2), verts=bm.verts)
    return bm_to_mesh(bm, name)


def cyl_mesh(name, r, h, seg=24, r2=None, origin_bottom=True, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if origin_bottom:
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    return bm_to_mesh(bm, name)


def sphere_mesh(name, r, seg=24, rings=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    return bm_to_mesh(bm, name)


def bevel(o, w=0.02, seg=2, angle=40):
    m = o.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments, m.limit_method = w, seg, "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    return m


def smooth(o, auto=35):
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(auto))
    return o


# ---------- materials ----------
def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        m.node_tree.nodes.clear()
    else:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    return m, nt, out


def mat(name, color=(.5, .5, .5), metal=0.0, rough=.5, emit=None, emit_str=0.0, coat=0.0, alpha=1.0,
        sss=0.0, trans=0.0, ior=1.45, aniso=0.0):
    m, nt, out = _new_mat(name)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["IOR"].default_value = ior
    b.inputs["Anisotropic"].default_value = aniso
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


def emissive(name, color, strength=10.0):
    m, nt, out = _new_mat(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def img(nt, path, cs="Non-Color"):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    t.image.colorspace_settings.name = cs
    return t


def pbr(name, prefix, scale=1.0, wet=0.0, tint=(1, 1, 1), coords="UV", bump=1.0, disp=0.0):
    """Poly Haven texture set → Principled BSDF. coords: 'UV' or 'BOX' (object-space triplanar, meters).
    wet: 0..1 puddle mask strength (darkens, lowers roughness, flattens normals)."""
    m, nt, out = _new_mat(name)
    L = nt.links.new
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.location = (300, 0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(tc.outputs["UV" if coords == "UV" else "Object"], mp.inputs[0])
    proj = "FLAT" if coords == "UV" else "BOX"

    def T(suffix, cs="Non-Color"):
        p = TEX + prefix + "_" + suffix + ".jpg"
        if not os.path.exists(p):
            return None
        t = img(nt, p, cs)
        t.projection = proj
        t.projection_blend = .2
        L(mp.outputs[0], t.inputs[0])
        return t

    d, r, n, met, ao = T("Diffuse", "sRGB"), T("Rough"), T("nor_gl"), T("Metal"), T("AO")
    col = d.outputs[0]
    if tint != (1, 1, 1):
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1; L(col, mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1)
        col = mix.outputs[2]
    if ao:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = .8; L(col, mix.inputs[6]); L(ao.outputs[0], mix.inputs[7])
        col = mix.outputs[2]
    rough = r.outputs[0] if r else None
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = bump
    if n:
        L(n.outputs[0], nm.inputs[1])
    if wet > 0:
        # puddle mask from world-space noise; wet areas: darker, glossy, flat
        tc2 = nt.nodes.new("ShaderNodeTexCoord")
        no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .18; no.inputs["Detail"].default_value = 6
        no.inputs["Roughness"].default_value = .62
        L(tc2.outputs["Object"], no.inputs[0])
        cr = nt.nodes.new("ShaderNodeMapRange")
        cr.inputs[1].default_value = .52 - .1 * wet; cr.inputs[2].default_value = .56 - .1 * wet
        L(no.outputs[0], cr.inputs[0])
        mask = cr.outputs[0]
        dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
        L(mask, dk.inputs[0]); L(col, dk.inputs[6]); dk.inputs[7].default_value = (.45, .45, .47, 1)
        col = dk.outputs[2]
        rm = nt.nodes.new("ShaderNodeMix"); rm.data_type = "FLOAT"
        L(mask, rm.inputs[0])
        if rough:
            # overall damp: roughness scaled down everywhere, then puddles near-mirror
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1 - .45 * wet
            L(rough, mul.inputs[0]); L(mul.outputs[0], rm.inputs[2])
        else:
            rm.inputs[2].default_value = .5
        rm.inputs[3].default_value = .03
        rough = rm.outputs[0]
        ns = nt.nodes.new("ShaderNodeMath"); ns.operation = "SUBTRACT"; ns.inputs[0].default_value = bump
        L(mask, ns.inputs[1]); L(ns.outputs[0], nm.inputs[0])
    L(col, b.inputs["Base Color"])
    if rough is not None:
        L(rough, b.inputs["Roughness"])
    if met:
        L(met.outputs[0], b.inputs["Metallic"])
    L(nm.outputs[0], b.inputs["Normal"])
    L(b.outputs[0], out.inputs[0])
    if disp and T("Displacement"):
        dn = nt.nodes.new("ShaderNodeDisplacement"); dn.inputs["Scale"].default_value = disp
        L(T("Displacement").outputs[0], dn.inputs["Height"]); L(dn.outputs[0], out.inputs["Displacement"])
    return m


def set_mat(o, *mats):
    o.data.materials.clear()
    for m in mats:
        o.data.materials.append(m)
    return o


def rng(seed):
    return random.Random(seed)
