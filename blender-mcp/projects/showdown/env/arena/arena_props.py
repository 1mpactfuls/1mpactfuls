"""Prop helpers: asset instancing via collection instances, streetlight / traffic light / shelter / cone meshes."""
from arena_cars import *

AMODELS = ["/tmp/blender-projects/showdown/assets/arena/models/", "/tmp/blender-projects/showdown/assets/env/models/"]
_asset_cache = {}


def asset(model, names=None, lod=None, recenter=True):
    """Append model objects into an unlinked source collection (cached). Returns the collection (instance it with Empties)."""
    key = (model, tuple(names or ()))
    if key in _asset_cache: return _asset_cache[key]
    d = None
    for base in AMODELS:
        if os.path.isdir(base + model): d = base + model; break
    f = [x for x in os.listdir(d) if x.endswith(".blend")][0]
    with bpy.data.libraries.load(os.path.join(d, f), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if (names is None or n in names)]
    c = bpy.data.collections.new("SRC_" + model + ("_" + names[0] if names and len(names) == 1 and names[0] != model else ""))
    ox = None
    for o in dst.objects:
        if o is None: continue
        c.objects.link(o)
        if ox is None: ox = o.location.x
    if recenter:
        for o in c.objects: o.location.x -= ox
    # repair relative texture paths
    for im in bpy.data.images:
        if im.source == "FILE" and not os.path.exists(bpy.path.abspath(im.filepath)):
            cand = os.path.join(d, "textures", os.path.basename(im.filepath))
            if os.path.exists(cand): im.filepath = cand
    _asset_cache[key] = c
    return c


def inst(src_coll, name, into, loc, rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"; e.instance_collection = src_coll
    e.empty_display_size = .3
    into.objects.link(e)
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,) * 3 if not isinstance(scale, tuple) else scale
    return e


def tube(bm, p0, p1, r, seg=10, mat=0, r2=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=L)
    q = d.to_track_quat("Z", "Y")
    bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=q.to_matrix())
    bmesh.ops.translate(bm, verts=res["verts"], vec=(p0 + p1) / 2)
    for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = mat


def streetlight_mesh(M, arm=2.8, h=9.2):
    """arterial luminaire. local +X = arm direction. slots: 0 pole(paint), 1 lamp (emissive)"""
    bm = bmesh.new()
    bm_cyl(bm, 0, 0, 0, .6, .26, 12, 0); bm_cyl(bm, 0, 0, .6, .75, .2, 12, 0)
    tube(bm, (0, 0, .75), (0, 0, h), .15, 12, 0, r2=.085)
    pts = []
    R_ = 1.1
    for i in range(7):
        a = (math.pi / 2) * i / 6
        pts.append((R_ - R_ * math.cos(a), 0, h - .1 + R_ * math.sin(a) - R_ + R_ * (1 - math.sin(a)) * 0))
    # arc from the pole top bending to +X
    pts = [(R_ * (1 - math.cos(a)), 0, h + R_ * math.sin(a)) for a in [(math.pi / 2) * i / 6 for i in range(7)]]
    for a, b in zip(pts, pts[1:]): tube(bm, a, b, .075, 8)
    ex = arm
    tube(bm, pts[-1], (ex, 0, pts[-1][2]), .07, 8)
    zl = pts[-1][2]
    bm_box(bm, ex - .55, ex + .45, -.2, .2, zl - .16, zl + .02, 0)
    bm_box(bm, ex - .5, ex + .4, -.16, .16, zl - .185, zl - .16, 1)
    me = bm_to_mesh(bm, "streetlight"); me.materials.append(M["pole"]); me.materials.append(M["lamp"])
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    return me, (ex, 0, zl - .2)


def signal_head_mesh(M, state):
    """3-lens vehicle signal head. slots: 0 housing, 1 red, 2 amber, 3 green"""
    bm = bmesh.new()
    bm_box(bm, -.2, .2, -.12, .12, 0, 1.05, 0)
    bm_box(bm, -.3, .3, .12, .16, -.05, 1.1, 0)                      # backplate
    for i, z in enumerate((.85, .52, .19)):
        m = [1, 2, 3][i]
        on = (state == i)
        bm_cyl(bm, 0, -.125, z - .01, z + .01, .12, 14, m + (3 if on else 0), axis="Y") if False else None
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.125, radius2=.125, depth=.04)
        for v in res["verts"]:
            v.co = Vector((v.co.x, v.co.z - 0.0, v.co.y))
        bmesh.ops.translate(bm, verts=res["verts"], vec=(0, -.125, z))
        for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = m + (3 if on else 0)
        bm_box(bm, -.16, .16, -.2, -.12, z + .09, z + .13, 0)       # visor
    me = bm_to_mesh(bm, "signal_head_%d" % state)
    for k in ("housing", "red_off", "amber_off", "green_off", "red_on", "amber_on", "green_on"): me.materials.append(M[k])
    return me


def cone_mesh(M):
    bm = bmesh.new()
    bm_box(bm, -.22, .22, -.22, .22, 0, .03, 1)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.15, radius2=.03, depth=.66)
    # lift the cone: second pass done by translation of the last verts
    for v in bm.verts:
        if abs(v.co.z) <= .331 and v.co.z != .03 and v.co.z != 0: pass
    bm.clear()
    bm_box(bm, -.22, .22, -.22, .22, 0, .035, 1)
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=.16, radius2=.035, depth=.62)
    bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, .035 + .31))
    for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index = 0
    me = bm_to_mesh(bm, "cone"); me.materials.append(M["cone"]); me.materials.append(M["cone_base"])
    me.shade_smooth()
    return me


def bin_mesh(M):
    bm = bmesh.new()
    bm_cyl(bm, 0, 0, 0, .95, .28, 14, 0)
    bm_cyl(bm, 0, 0, .95, 1.02, .31, 14, 1)
    me = bm_to_mesh(bm, "bin"); me.materials.append(M["bin"]); me.materials.append(M["trim"])
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    return me


def glass_pane_mat(name="shelter_glass", tint=(.55, .7, .75), alpha=.16):
    m, nb, out = new_mat(name)
    bs = nb.bsdf(Base_Color=tint, Roughness=.04, Alpha=alpha, Specular_IOR_Level=1.0)
    nb.L(bs.outputs[0], out.inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def steam_mat(name="steam_card"):
    m, nb, out = new_mat(name)
    u, v, _ = nb.sep(nb.uv())
    n1, _ = nb.noise(nb.comb(u * 2.0, v * 1.2, nb.rand() * 20.0), scale=2.5, detail=5.0, rough=.65, distortion=.8)
    prof = nb.sstep(.0, .35, v) * (1.0 - nb.sstep(.5, 1.0, v)) * (1.0 - nb.sstep(.3, .5, abs(u - .5)))
    a = nb.clamp((n1 - .38) * 2.2) * prof * .55
    bs = nb.bsdf(Base_Color=(.75, .72, .72), Roughness=1.0, Alpha=a, Emission_Color=(.9, .62, .45), Emission_Strength=.5)
    nb.L(bs.outputs[0], out.inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def paper_mat(name="litter_paper"):
    m, nb, out = new_mat(name)
    r = S(nb, nb.n("ShaderNodeAttribute", attribute_name="wr", attribute_type="GEOMETRY").outputs["Fac"])
    col = nb.ramp(r, [(0, (.55, .52, .45)), (.5, (.62, .6, .58)), (1, (.75, .62, .35))])
    bs = nb.bsdf(Base_Color=col, Roughness=.35, Specular_IOR_Level=.7)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


DEST_LAMP_XY = (-8.75, -17.0)


def lamp_positions(R=None):
    """(x, y, arm_dir_x) for arterial streetlights: along both sides of the avenue and the cross street."""
    out = []
    for i, y in enumerate([-190, -150, -110, -78, -50, -33, 24, 40, 62, 88, 120, 160, 200, 250, 300]):
        side = 1 if i % 2 == 0 else -1
        out.append((side * 8.9, y, -side, 0))
    for i, x in enumerate([-190, -140, -100, -64, -38, 34, 60, 95, 140, 190]):
        side = 1 if i % 2 == 0 else -1
        out.append((x, side * 8.9, 0, -side))
    # remove anything within 4 m of the destructible lamp
    return [p for p in out if abs(p[0] - DEST_LAMP_XY[0]) + abs(p[1] - DEST_LAMP_XY[1]) > 4]


SIGNAL_POSTS = [(9.9, 9.9), (-9.9, 9.9), (9.9, -9.9), (-9.9, -9.9)]
