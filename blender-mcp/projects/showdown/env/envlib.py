"""ENV helpers (A2). Extends the read-only ../lib.py.

- NB / S: a tiny shader-expression builder (operator overloading -> Math nodes), so procedural masks stay readable.
- pbr maps with anti-tiling, bump from height, world-planar coords.
- interior(): parallax "interior mapping" for windows (room box + furniture plane + blinds), no textures.
- gn_instancer(): geometry-nodes group that instances a collection's children on points (attributes mod/rotz/scl).
- voronoi_cells(): convex Voronoi fracture with mathutils.geometry.points_in_planes.
- linked-duplicate and asset-append helpers.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, geometry

ROOT = "/home/user/1mpactfuls/blender-mcp/projects/showdown"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import lib  # noqa: E402
from lib import coll, obj, bm_to_mesh, box_mesh, cyl_mesh, sphere_mesh, bevel, smooth, set_mat, rng  # noqa

ASSETS = lib.ASSETS
TEX_DIRS = [ASSETS + "/tex/", ASSETS + "/env/tex/"]
MODELS = ASSETS + "/env/models/"
# real-world size (m) of one texture tile (from the Poly Haven API "dimensions")
TEX_SIZE = {"asphalt_02": 3.0, "concrete_pavement": 1.8, "concrete_floor_worn_001": 3.0, "brick_wall_001": 3.0,
            "metal_plate": .5, "painted_metal_shutter": 2.0, "road_damaged": 2.2, "concrete_tile_facade": 2.09,
            "rectangular_facade_tiles_02": 2.1, "granite_tile": 2.3, "plastered_wall_04": 3.2, "bitumen": 20.0,
            "dry_decay_leaves": 2.0, "concrete_panels": 8.0, "gravel_concrete": 2.12}


def tex_path(prefix, sfx):
    for d in TEX_DIRS:
        p = d + prefix + "_" + sfx + ".jpg"
        if os.path.exists(p):
            return p
    return None


# ---------------------------------------------------------------- shader expression builder
class S:
    """Wraps a float output socket; arithmetic builds Math nodes."""
    def __init__(s, nb, sock):
        s.nb, s.o = nb, sock

    def _b(s, op, o, rev=False):
        return s.nb.math(op, o, s) if rev else s.nb.math(op, s, o)
    __add__ = lambda s, o: s._b("ADD", o)
    __radd__ = lambda s, o: s._b("ADD", o, True)
    __sub__ = lambda s, o: s._b("SUBTRACT", o)
    __rsub__ = lambda s, o: s._b("SUBTRACT", o, True)
    __mul__ = lambda s, o: s._b("MULTIPLY", o)
    __rmul__ = lambda s, o: s._b("MULTIPLY", o, True)
    __truediv__ = lambda s, o: s._b("DIVIDE", o)
    __rtruediv__ = lambda s, o: s._b("DIVIDE", o, True)
    __lt__ = lambda s, o: s._b("LESS_THAN", o)
    __gt__ = lambda s, o: s._b("GREATER_THAN", o)
    __neg__ = lambda s: s.nb.math("MULTIPLY", s, -1.0)
    __pow__ = lambda s, o: s._b("POWER", o)
    __abs__ = lambda s: s.nb.math("ABSOLUTE", s)


class NB:
    def __init__(s, nt):
        s.nt, s._c = nt, {}
        s.L = nt.links.new

    def n(s, typ, **props):
        nd = s.nt.nodes.new(typ)
        for k, v in props.items():
            setattr(nd, k, v)
        return nd

    def cached(s, typ):
        if typ not in s._c:
            s._c[typ] = s.n(typ)
        return s._c[typ]

    def put(s, sock, v):
        if v is None:
            return
        if isinstance(v, S):
            s.L(v.o, sock)
        elif isinstance(v, bpy.types.NodeSocket):
            s.L(v, sock)
        else:
            if isinstance(v, (int, float)) and sock.type in ("RGBA",):
                v = (v, v, v, 1)
            elif isinstance(v, (int, float)) and sock.type == "VECTOR":
                v = (v, v, v)
            elif isinstance(v, tuple) and sock.type == "RGBA" and len(v) == 3:
                v = (*v, 1)
            sock.default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        nd = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(nd.inputs[i], v)
        return S(s, nd.outputs[0])

    def f(s, v):
        """constant / socket -> S"""
        if isinstance(v, S):
            return v
        if isinstance(v, bpy.types.NodeSocket):
            return S(s, v)
        nd = s.n("ShaderNodeValue"); nd.outputs[0].default_value = v
        return S(s, nd.outputs[0])

    # common shortcuts
    def clamp(s, x): return s.math("ADD", x, 0.0, clamp=True)
    def minf(s, a, b): return s.math("MINIMUM", a, b)
    def maxf(s, a, b): return s.math("MAXIMUM", a, b)
    def fract(s, x): return s.math("FRACT", x)
    def floor(s, x): return s.math("FLOOR", x)
    def absf(s, x): return s.math("ABSOLUTE", x)
    def sign(s, x): return s.math("SIGN", x)
    def sqrt(s, x): return s.math("SQRT", x)
    def lt(s, a, b): return s.math("LESS_THAN", a, b)
    def gt(s, a, b): return s.math("GREATER_THAN", a, b)

    def band(s, x, lo, hi):
        """1 where lo < x < hi"""
        return s.math("GREATER_THAN", x, lo) * s.math("LESS_THAN", x, hi)

    def sstep(s, e0, e1, x):
        nd = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        s.put(nd.inputs[0], x); s.put(nd.inputs[1], e0); s.put(nd.inputs[2], e1)
        return S(s, nd.outputs[0])

    def remap(s, x, a0, a1, b0, b1, clamp=True):
        nd = s.n("ShaderNodeMapRange", clamp=clamp)
        for i, v in enumerate((x, a0, a1, b0, b1)):
            s.put(nd.inputs[i], v)
        return S(s, nd.outputs[0])

    def lerp(s, t, a, b):
        nd = s.n("ShaderNodeMix", data_type="FLOAT", clamp_factor=True)
        s.put(nd.inputs[0], t); s.put(nd.inputs[2], a); s.put(nd.inputs[3], b)
        return S(s, nd.outputs[0])

    def mixc(s, t, a, b, blend="MIX"):
        nd = s.n("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_factor=True)
        s.put(nd.inputs[0], t); s.put(nd.inputs[6], a); s.put(nd.inputs[7], b)
        return nd.outputs[2]

    def mixv(s, t, a, b):
        nd = s.n("ShaderNodeMix", data_type="VECTOR", clamp_factor=True)
        s.put(nd.inputs[0], t); s.put(nd.inputs[4], a); s.put(nd.inputs[5], b)
        return nd.outputs[1]

    def sep(s, v):
        nd = s.n("ShaderNodeSeparateXYZ"); s.put(nd.inputs[0], v)
        return S(s, nd.outputs[0]), S(s, nd.outputs[1]), S(s, nd.outputs[2])

    def comb(s, x, y, z=0.0):
        nd = s.n("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(nd.inputs[i], v)
        return nd.outputs[0]

    def vm(s, op, a, b=None, scale=None):
        nd = s.n("ShaderNodeVectorMath", operation=op)
        s.put(nd.inputs[0], a)
        if b is not None:
            s.put(nd.inputs[1], b)
        if scale is not None:
            s.put(nd.inputs["Scale"], scale)
        if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE"):
            return S(s, nd.outputs["Value"])
        return nd.outputs["Vector"]

    def cscale(s, col, k):
        """colour * scalar (vector scale keeps it a colour-compatible vector)"""
        return s.vm("SCALE", col, scale=k)

    def noise(s, vec, scale=1.0, detail=2.0, rough=.5, dim="3D", w=None, distortion=0.0):
        if w is not None and dim == "3D":
            dim = "4D"
        nd = s.n("ShaderNodeTexNoise", noise_dimensions=dim)
        s.put(nd.inputs["Vector"], vec); s.put(nd.inputs["Scale"], scale); s.put(nd.inputs["Detail"], detail)
        s.put(nd.inputs["Roughness"], rough); s.put(nd.inputs["Distortion"], distortion)
        if w is not None:
            s.put(nd.inputs["W"], w)
        return S(s, nd.outputs["Fac"]), nd.outputs["Color"]

    def white(s, vec=None, w=None, dim="3D"):
        nd = s.n("ShaderNodeTexWhiteNoise", noise_dimensions=dim)
        if vec is not None:
            s.put(nd.inputs["Vector"], vec)
        if w is not None:
            s.put(nd.inputs["W"], w)
        return S(s, nd.outputs["Value"]), nd.outputs["Color"]

    def voronoi(s, vec, scale=1.0, feature="F1", rand=1.0, dim="3D"):
        nd = s.n("ShaderNodeTexVoronoi", feature=feature, voronoi_dimensions=dim)
        s.put(nd.inputs["Vector"], vec); s.put(nd.inputs["Scale"], scale); s.put(nd.inputs["Randomness"], rand)
        return nd

    def img(s, path, vec, cs="Non-Color", proj="FLAT"):
        t = s.n("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = cs
        t.projection = proj
        s.put(t.inputs[0], vec)
        return t

    def ramp(s, fac, stops):
        nd = s.n("ShaderNodeValToRGB")
        s.put(nd.inputs[0], fac)
        el = nd.color_ramp.elements
        for i, (p, c) in enumerate(stops):
            e = el[i] if i < 2 else el.new(p)
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        return nd.outputs[0]

    def bsdf(s, **kw):
        b = s.n("ShaderNodeBsdfPrincipled")
        for k, v in kw.items():
            s.put(b.inputs[k.replace("_", " ")], v)
        return b

    def bump(s, height, strength=.3, dist=.02, normal=None):
        nd = s.n("ShaderNodeBump")
        s.put(nd.inputs["Strength"], strength); s.put(nd.inputs["Distance"], dist); s.put(nd.inputs["Height"], height)
        if normal is not None:
            s.put(nd.inputs["Normal"], normal)
        return nd.outputs[0]

    def lum(s, col):
        nd = s.n("ShaderNodeRGBToBW"); s.put(nd.inputs[0], col)
        return S(s, nd.outputs[0])

    # coordinates
    def pos(s): return s.cached("ShaderNodeNewGeometry").outputs["Position"]
    def nrm(s): return s.cached("ShaderNodeNewGeometry").outputs["Normal"]
    def incoming(s): return s.cached("ShaderNodeNewGeometry").outputs["Incoming"]
    def uv(s): return s.cached("ShaderNodeTexCoord").outputs["UV"]
    def ocoord(s): return s.cached("ShaderNodeTexCoord").outputs["Object"]
    def rand(s): return S(s, s.cached("ShaderNodeObjectInfo").outputs["Random"])
    def ocolor(s): return s.cached("ShaderNodeObjectInfo").outputs["Color"]

    def to_object(s, vec, vtype="VECTOR"):
        nd = s.n("ShaderNodeVectorTransform", vector_type=vtype, convert_from="WORLD", convert_to="OBJECT")
        s.put(nd.inputs[0], vec)
        return nd.outputs[0]


def new_mat(name):
    m, nt, out = lib._new_mat(name)
    return m, NB(nt), out


# ---------------------------------------------------------------- PBR sampling
def pbr_maps(nb, prefix, vec, size=None, anti_tile=True, seed=0.0, rough_mul=1.0):
    """Sample Diffuse/Rough/AO (+nor_gl) at metre coords `vec` (2D/3D vector socket in metres).
    anti_tile: blend a second lookup (scaled 0.73 and offset) with a low-frequency noise mask.
    Returns dict(col, rough(S), ao(S), nor(color socket or None), height(S))."""
    size = size or TEX_SIZE.get(prefix, 2.0)
    v1 = nb.vm("SCALE", vec, scale=1.0 / size)
    lookups = [v1]
    if anti_tile:
        v2 = nb.vm("ADD", nb.vm("SCALE", vec, scale=0.73 / size), (0.37 + seed, 0.61 + seed * .3, 0))
        lookups.append(v2)
        m, _ = nb.noise(nb.vm("ADD", vec, (seed * 17.3, seed * 5.1, 0)), scale=.09 / max(size, .5) * 3, detail=1.5, rough=.4)
        mask = nb.sstep(.44, .56, m)
    out = {}
    for key, sfx, cs in (("col", "Diffuse", "sRGB"), ("rough", "Rough", "Non-Color"), ("ao", "AO", "Non-Color"),
                         ("nor", "nor_gl", "Non-Color")):
        p = tex_path(prefix, sfx)
        if not p:
            out[key] = None
            continue
        socks = [nb.img(p, v, cs).outputs[0] for v in lookups]
        out[key] = nb.mixc(mask, socks[0], socks[1]) if anti_tile else socks[0]
    for k in ("rough", "ao"):
        if out[k] is not None:
            out[k] = S(nb, out[k]) if k == "ao" else nb.f(out[k]) * rough_mul
    out["height"] = out["ao"] if out["ao"] is not None else nb.lum(out["col"])
    return out


def wall_coords(nb):
    """World-planar facade coords in metres for axis-aligned buildings: (x+y, z)."""
    x, y, z = nb.sep(nb.pos())
    return nb.comb(x + y, z, 0.0)


# ---------------------------------------------------------------- interior mapping
def interior(nb, u, v, du, dv, dw, rnd, depth_ratio=1.0, lit_p=.4, office=True, strength=2.2, blinds=True,
             tint=(1, 1, 1)):
    """Parallax room behind a window. u,v in 0..1 across the window; (du,dv,dw) ray direction into the room
    (dw>0) in units where the window is 1x1 and the room depth is 1 (pass dw already divided by depth).
    rnd: per-window random (S). Returns an emission colour socket."""
    eps = 1e-4
    sx = nb.gt(du, 0.0); sy = nb.gt(dv, 0.0)
    du_ = du + nb.sign(du) * eps + eps * .1
    dv_ = dv + nb.sign(dv) * eps + eps * .1
    tx = (sx - u) / du_
    ty = (sy - v) / dv_
    tw = 1.0 / nb.maxf(dw, .02)
    t = nb.minf(nb.minf(tx, ty), tw)
    hu = u + du * t; hv = v + dv * t; hw = dw * t
    is_back = nb.math("LESS_THAN", tw, nb.minf(tx, ty) + 1e-3)
    is_fc = nb.math("LESS_THAN", ty, tx) * (1.0 - is_back)     # floor or ceiling
    is_ceil = is_fc * sy
    is_floor = is_fc * (1.0 - sy)
    # per-room variation
    r1 = rnd
    r2, _ = nb.white(w=rnd * 13.7 + 1.3, dim="1D")
    r3, _ = nb.white(w=rnd * 7.31 + 4.1, dim="1D")
    r4, _ = nb.white(w=rnd * 3.97 + 9.7, dim="1D")
    lit = nb.lt(r1, lit_p)
    wall_c = nb.ramp(r2, [(0, (.62, .6, .56)), (.5, (.72, .68, .6)), (1, (.5, .55, .6))])
    floor_c = nb.ramp(r3, [(0, (.18, .16, .14)), (1, (.32, .3, .27))])
    ceil_c = (0.8, 0.8, 0.78)
    side_k = 0.72
    col = nb.mixc(is_back, nb.cscale(wall_c, side_k), wall_c)
    col = nb.mixc(is_floor, col, floor_c)
    col = nb.mixc(is_ceil, col, ceil_c)
    # ceiling light panels (offices) / a warm pendant (homes)
    if office:
        panel = nb.band(nb.fract(hw * 2.0 + .25), .1, .45) * nb.band(hu, .2, .8) * is_ceil
        light_k = 1.0 + panel * 6.0
    else:
        d = nb.sqrt((hu - .5) * (hu - .5) + (hw - .55) * (hw - .55)) + (1.0 - is_ceil) * 9
        light_k = 1.0 + nb.sstep(.18, 0.0, d) * 5.0
    # light falloff with depth and toward the floor
    fall = nb.lerp(hw, 1.0, .55) * nb.lerp(is_floor, 1.0, .7)
    # furniture silhouette plane at 45% depth, lower 35% of the room
    tf = .45 / nb.maxf(dw, .02)
    fu = u + du * tf; fv = v + dv * tf
    furn = nb.lt(tf, t) * nb.lt(fv, .30 + r4 * .12) * nb.band(fu, .08 + r3 * .3, .62 + r2 * .35) * nb.gt(fv, 0.0)
    col = nb.mixc(furn, col, (.05, .045, .04))
    # light colour per room: warm / neutral / cool office
    lc = nb.ramp(r4, [(0, (1.0, .72, .45)), (.45, (1.0, .86, .68)), (.8, (.86, .92, 1.0)), (1, (.75, .85, 1.0))])
    lc = nb.mixc(1.0, lc, tint, "MULTIPLY")
    k_lit = nb.f(strength) * light_k * fall
    k_dark = nb.f(.025) * fall
    k = nb.lerp(lit, k_dark, k_lit)
    em = nb.mixc(1.0, col, lc, "MULTIPLY")
    em = nb.cscale(em, k)
    if blinds:
        # venetian blinds lowered to a random height on ~45% of windows
        has = nb.lt(r3, .45)
        bh = 1.0 - r2 * .8
        slat = nb.sstep(.25, .6, nb.fract(v * 46.0))
        cover = has * nb.gt(v, bh)
        bcol = nb.mixc(lit, (.04, .04, .045), nb.cscale(lc, nb.f(strength) * .55 * (0.55 + slat * .45)))
        em = nb.mixc(cover, em, bcol)
    return em


# ---------------------------------------------------------------- geometry nodes instancer
def gn_instancer(name="GN_ENV_kit_instancer"):
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Kit", in_out="INPUT", socket_type="NodeSocketCollection")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes.new, ng.links.new
    gi, go = N("NodeGroupInput"), N("NodeGroupOutput")
    ci = N("GeometryNodeCollectionInfo"); ci.transform_space = "ORIGINAL"
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    L(gi.outputs["Kit"], ci.inputs["Collection"])
    iop = N("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    am = N("GeometryNodeInputNamedAttribute"); am.data_type = "INT"; am.inputs["Name"].default_value = "mod"
    ar = N("GeometryNodeInputNamedAttribute"); ar.data_type = "FLOAT"; ar.inputs["Name"].default_value = "rotz"
    asc = N("GeometryNodeInputNamedAttribute"); asc.data_type = "FLOAT_VECTOR"; asc.inputs["Name"].default_value = "scl"
    cx = N("ShaderNodeCombineXYZ"); L(ar.outputs["Attribute"], cx.inputs[2])
    e2r = N("FunctionNodeEulerToRotation"); L(cx.outputs[0], e2r.inputs[0])
    L(gi.outputs["Geometry"], iop.inputs["Points"]); L(ci.outputs[0], iop.inputs["Instance"])
    L(am.outputs["Attribute"], iop.inputs["Instance Index"]); L(e2r.outputs[0], iop.inputs["Rotation"])
    L(asc.outputs["Attribute"], iop.inputs["Scale"])
    L(iop.outputs[0], go.inputs[0])
    return ng


def point_cloud(name, pts, mods, rots, scls, c):
    """Vertex-only mesh with mod/rotz/scl point attributes + GN instancer modifier."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", [a for p in pts for a in p])
    a = me.attributes.new("mod", "INT", "POINT"); a.data.foreach_set("value", mods)
    a = me.attributes.new("rotz", "FLOAT", "POINT"); a.data.foreach_set("value", rots)
    a = me.attributes.new("scl", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [a_ for s in scls for a_ in s])
    me.update()
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    return o


def add_instancer(o, kit_coll):
    m = o.modifiers.new("kit", "NODES")
    m.node_group = gn_instancer()
    ident = [i.identifier for i in m.node_group.interface.items_tree if getattr(i, "in_out", "") == "INPUT" and i.socket_type == "NodeSocketCollection"][0]
    m[ident] = kit_coll
    return m


# ---------------------------------------------------------------- bmesh builders
def quad(bm, pts, mat=0, normal=None):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat
    if normal is not None:
        f.normal_update()
        if f.normal.dot(Vector(normal)) < 0:
            f.normal_flip()
    return f


def bm_box(bm, x0, x1, y0, y1, z0, z1, mat=0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r["verts"]
    for v in vs:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    fs = {f for v in vs for f in v.link_faces}
    for f in fs:
        f.material_index = mat
    return vs


def bm_cyl(bm, x, y, z0, z1, r, seg=12, mat=0, r2=None, axis="Z"):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
    vs = res["verts"]
    for v in vs:
        v.co.z += (z0 + z1) / 2
    if axis == "X":
        bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, (z0 + z1) / 2), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, (z0 + z1) / 2), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    bmesh.ops.translate(bm, verts=vs, vec=(x, y, 0))
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mat
    return vs


def mesh_from_bm(bm, name, mats=(), smooth_angle=None):
    me = bm_to_mesh(bm, name)
    for m in mats:
        me.materials.append(m)
    if smooth_angle is not None:
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    return me


def planar_uv(me, scale=1.0, mode="XY"):
    """UV = world-ish planar coords (metres * scale). mode XY (top), or BOX (by dominant normal)."""
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers[0].data
    for p in me.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if mode == "XY" or abs(n.z) > max(abs(n.x), abs(n.y)):
                uv[li].uv = (co.x * scale, co.y * scale)
            elif abs(n.x) > abs(n.y):
                uv[li].uv = (co.y * scale, co.z * scale)
            else:
                uv[li].uv = (co.x * scale, co.z * scale)


# ---------------------------------------------------------------- fracture
def voronoi_cells(bounds, seeds, margin=0.002):
    """bounds: (xmin,xmax,ymin,ymax,zmin,zmax); seeds: list of Vector. Returns list of (centroid, [verts rel. centroid])."""
    xmin, xmax, ymin, ymax, zmin, zmax = bounds
    cells = []
    for i, p in enumerate(seeds):
        planes = [Vector((-1, 0, 0, xmin - p.x)), Vector((1, 0, 0, p.x - xmax)),
                  Vector((0, -1, 0, ymin - p.y)), Vector((0, 1, 0, p.y - ymax)),
                  Vector((0, 0, -1, zmin - p.z)), Vector((0, 0, 1, p.z - zmax))]
        for j, q in enumerate(seeds):
            if i == j:
                continue
            nrm = q - p
            ln = nrm.length
            if ln < 1e-6:
                continue
            pl = nrm.normalized().to_4d(); pl[3] = -ln / 2 + margin
            planes.append(pl)
        verts, _ = geometry.points_in_planes(planes)
        if len(verts) < 4:
            continue
        verts = [v + p for v in verts]
        c = sum(verts, Vector()) / len(verts)
        cells.append((c, [v - c for v in verts]))
    return cells


def hull_mesh(name, verts):
    bm = bmesh.new()
    for v in verts:
        bm.verts.new(v)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    # dissolve coplanar triangles into ngons (cleaner shading)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm_to_mesh(bm, name)


# ---------------------------------------------------------------- misc
def instance(src, name, c, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Linked duplicate (shares mesh data)."""
    o = bpy.data.objects.new(name, src.data)
    c.objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    return o


def append_model(model_id, object_names=None, coll_=None):
    """Append objects from a Poly Haven model .blend in assets/env/models/<id>/. Returns {name: obj}."""
    d = MODELS + model_id
    f = [x for x in os.listdir(d) if x.endswith(".blend")][0]
    with bpy.data.libraries.load(os.path.join(d, f), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if object_names is None or n in object_names]
    out = {}
    for o in dst.objects:
        if o is None:
            continue
        if coll_ is not None:
            coll_.objects.link(o)
        out[o.name] = o
    return out


def hide(o, flag=True):
    o.hide_render = flag
    o.hide_viewport = flag
    o.hide_set(flag) if bpy.context.view_layer.objects.get(o.name) else None
