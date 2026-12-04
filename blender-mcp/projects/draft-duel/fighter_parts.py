"""Draft Duel: original armored fighter kit (procedural, no third-party assets).
Run: blender -b --factory-startup --python fighter_parts.py -- [--preview]
Part origin = the joint it hangs from (matches the game's rig). Blender front is -Y.
Material slots: ARMOR (character colour), TRIM (metal), SUIT (muscle under-suit), GLOW (emissive)."""
import bpy, bmesh, math, os, sys
from mathutils import Matrix, Vector, Euler
OUT = "/tmp/blender-projects/draft-duel"; os.makedirs(OUT, exist_ok=True)
PREVIEW = "--preview" in sys.argv
bpy.ops.wm.read_homefile(use_empty=True)
MI = {"ARMOR": 0, "TRIM": 1, "SUIT": 2, "GLOW": 3}; MATS = {}
for n, col, met, rough, em in [("ARMOR", (.1, .45, .5), .5, .3, 0), ("TRIM", (.8, .8, .82), 1, .2, 0),
                               ("SUIT", (.04, .04, .05), .15, .55, 0), ("GLOW", (.5, .9, 1), 0, .3, 8)]:
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rough
    if em: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = em
    MATS[n] = m
F = -1
def M(loc=(0, 0, 0), rot=(0, 0, 0), scl=(1, 1, 1)): return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(scl))
def merge(dst, src, mat):
    vm = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try: nf = dst.faces.new([vm[v] for v in f.verts]); nf.material_index = MI[mat]
        except ValueError: pass
    src.free()
class Part:
    def __init__(s, name): s.name = name; s.bm = bmesh.new(); s.balls = []
    def mb(s, co, ext):  # muscle: ellipsoid metaball with the given half-extents
        s.balls.append((co, ext))
    def shell(s, mat, c, r, keep, t=.012, rot=(0, 0, 0), seg=40):
        """keep: limits on the unit sphere, e.g. dict(ymax=-.2, zmin=-.45); cut with clean planes."""
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=1)
        for k, v in keep.items():
            ax = "xyz".index(k[0]); n = [0, 0, 0]; n[ax] = 1 if k[1:] == "min" else -1
            co = [0, 0, 0]; co[ax] = v
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-5, plane_co=co, plane_no=n, clear_inner=True)
        if not b.faces: b.free(); return
        bmesh.ops.transform(b, matrix=M(c, rot, r), verts=b.verts)
        b.normal_update(); bmesh.ops.solidify(b, geom=b.faces[:], thickness=t); merge(s.bm, b, mat)
    def ball(s, mat, c, r, rot=(0, 0, 0), seg=20):
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=1, matrix=M(c, rot, r)); merge(s.bm, b, mat)
    def cyl(s, mat, c, r1, r2, d, rot=(0, 0, 0), seg=20, scl=(1, 1, 1)):
        b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=d, matrix=M(c, rot, scl)); merge(s.bm, b, mat)
    def torus(s, mat, c, R, r, rot=(0, 0, 0), scl=(1, 1, 1), seg=28, rs=8):
        b = bmesh.new(); mt = M(c, rot, scl); vs = []
        for i in range(seg):
            a = i / seg * 2 * math.pi
            for j in range(rs):
                q = j / rs * 2 * math.pi; d = R + r * math.cos(q); vs.append(b.verts.new(mt @ Vector((d * math.cos(a), d * math.sin(a), r * math.sin(q)))))
        for i in range(seg):
            for j in range(rs): b.faces.new([vs[i * rs + j], vs[(i + 1) % seg * rs + j], vs[(i + 1) % seg * rs + (j + 1) % rs], vs[i * rs + (j + 1) % rs]])
        merge(s.bm, b, mat)
    def gem(s, mat, c, size, rot=(math.pi / 2, 0, 0), depth=.02):  # diamond emblem
        s.cyl(mat, c, size, size * .75, depth, rot=rot, seg=4)
    def build(s, res=.016):
        if s.balls:
            mb = bpy.data.metaballs.new("mb_" + s.name); mb.resolution = mb.render_resolution = res; mb.threshold = .6
            for co, ext in s.balls:
                e = mb.elements.new(type="ELLIPSOID"); e.co = co; e.radius = .1; e.size_x, e.size_y, e.size_z = (x / .062 for x in ext)
            o = bpy.data.objects.new("mb_" + s.name, mb); bpy.context.scene.collection.objects.link(o)
            dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
            b = bmesh.new(); b.from_mesh(me); o.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(o); merge(s.bm, b, "SUIT")
        me = bpy.data.meshes.new(s.name); bmesh.ops.remove_doubles(s.bm, verts=s.bm.verts, dist=1e-5); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free()
        for n in MI: me.materials.append(MATS[n])
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50))
        ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob); return ob
P = {}
# ---------------- torso (origin: spine joint, up to neck at z .58) ----------------
p = Part("torso")
for co, ext in [((0, 0, .37), (.17, .11, .15)), ((0, 0, .2), (.11, .08, .14)), ((0, 0, .06), (.12, .085, .08)), ((0, 0, .56), (.06, .055, .05))]: p.mb(co, ext)
for s in (-1, 1):
    for co, ext in [((s * .075, -.055, .43), (.085, .055, .065)), ((s * .145, .02, .34), (.065, .075, .12)), ((s * .1, .02, .52), (.08, .05, .055)), ((s * .1, -.01, .12), (.05, .07, .09))]: p.mb(co, ext)
p.shell("ARMOR", (0, .0, .38), (.192, .142, .176), dict(ymax=-.25, zmin=-.15), t=.014)
p.shell("ARMOR", (0, .0, .38), (.185, .13, .17), dict(ymin=.3, zmin=-.35), t=.014)
for s in (-1, 1):
    for z in (.11, .18, .25): p.mb((s * .036, -.068, z), (.036, .026, .03))
p.torus("TRIM", (0, 0, .565), .08, .022, scl=(1.25, 1, 1))
p.gem("TRIM", (0, F * .152, .4), .055); p.gem("GLOW", (0, F * .158, .4), .038)
P["torso"] = p.build()
# ---------------- pelvis (origin: hips) ----------------
p = Part("pelvis")
p.mb((0, 0, -.01), (.15, .1, .1))
for s in (-1, 1): p.mb((s * .06, .05, -.05), (.07, .06, .07))
p.torus("TRIM", (0, 0, .05), .135, .022, scl=(1.05, .78, 1))
p.gem("GLOW", (0, F * .113, .05), .035)
for kk in (dict(xmin=.6, ymin=-.55, zmax=.3), dict(xmax=-.6, ymin=-.55, zmax=.3)): p.shell("ARMOR", (0, 0, -.03), (.175, .13, .13), kk, t=.012)
p.shell("ARMOR", (0, 0, -.03), (.165, .125, .13), dict(ymax=-.6, zmax=.25, xmin=-.45, xmax=.45), t=.012)
P["pelvis"] = p.build()
# ---------------- heads (origin: neck joint) ----------------
def skull(p, mat="SUIT"):
    p.mb((0, 0, .03), (.05, .05, .06)); p.mb((0, .005, .15), (.1, .115, .12)); p.mb((0, -.035, .085), (.07, .07, .055))
p = Part("head_helm"); skull(p)
for kk in (dict(ymin=-.45), dict(ymax=-.45, zmin=.4), dict(ymax=-.45, zmax=-.3), dict(ymax=-.45, zmin=-.3, zmax=.4, xmin=.7), dict(ymax=-.45, zmin=-.3, zmax=.4, xmax=-.7)):
    p.shell("ARMOR", (0, 0, .15), (.13, .145, .155), kk, t=.012)
p.shell("GLOW", (0, 0, .15), (.118, .132, .142), dict(ymax=-.4, zmin=.02, zmax=.32, xmin=-.78, xmax=.78), t=.008)
p.shell("TRIM", (0, 0, .15), (.122, .136, .148), dict(ymax=-.5, zmin=-.7, zmax=-.18, xmin=-.6, xmax=.6), t=.01)
p.cyl("TRIM", (0, .02, .29), .02, .004, .1, rot=(math.radians(-70), 0, 0), seg=4, scl=(.5, 1, 1))
P["head_helm"] = p.build()
p = Part("head_cowl"); skull(p)
p.shell("ARMOR", (0, 0, .15), (.124, .138, .15), dict(zmin=-.05), t=.01)
for s in (-1, 1): p.shell("GLOW", (s * .045, F * .108, .165), (.04, .025, .024), dict(ymax=0), t=.006, rot=(0, 0, s * .4))
p.shell("TRIM", (0, 0, .15), (.13, .143, .155), dict(xmin=-.18, xmax=.18, zmin=.2), t=.008)
P["head_cowl"] = p.build()
p = Part("head_crown"); skull(p)
p.shell("ARMOR", (0, 0, .15), (.13, .145, .155), dict(), t=.01)
p.shell("GLOW", (0, 0, .15), (.134, .149, .159), dict(ymax=-.5, zmin=.18, zmax=.32), t=.006)
for s in (-1, 1):
    p.cyl("TRIM", (s * .1, .03, .26), .03, .002, .22, rot=(math.radians(-35), s * math.radians(22), 0), seg=6)
    p.cyl("TRIM", (s * .14, .05, .17), .02, .002, .16, rot=(math.radians(-80), s * math.radians(50), 0), seg=6)
p.gem("GLOW", (0, F * .15, .24), .025)
P["head_crown"] = p.build()
# ---------------- arm (LEFT, outer = +X; the game mirrors it for the right side) ----------------
p = Part("upperarm")
for co, ext in [((.02, 0, 0), (.09, .085, .085)), ((0, -.02, -.15), (.055, .06, .1)), ((0, .022, -.16), (.05, .055, .11)), ((0, 0, -.28), (.045, .045, .05))]: p.mb(co, ext)
p.shell("ARMOR", (.02, 0, .01), (.112, .105, .1), dict(zmin=-.1, xmin=-.3), t=.014)
p.shell("ARMOR", (.025, 0, -.05), (.108, .1, .1), dict(zmin=-.6, zmax=.0, xmin=.35), t=.012)
p.shell("TRIM", (.02, 0, .01), (.117, .11, .105), dict(zmin=-.2, zmax=-.06, xmin=-.25), t=.01)
P["upperarm"] = p.build()
p = Part("forearm")
for co, ext in [((0, 0, -.06), (.055, .055, .08)), ((0, 0, -.17), (.048, .045, .08)), ((0, 0, -.25), (.035, .035, .03)), ((0, -.005, -.315), (.045, .052, .055))]: p.mb(co, ext)
p.shell("ARMOR", (0, 0, -.15), (.068, .068, .115), dict(zmin=-.85, zmax=.65), t=.012, seg=32)
p.torus("GLOW", (0, 0, -.235), .062, .011)
p.shell("TRIM", (0, -.005, -.315), (.05, .057, .06), dict(ymax=-.3), t=.01, seg=24)
P["forearm"] = p.build()
# ---------------- leg ----------------
p = Part("thigh")
for co, ext in [((0, -.02, -.16), (.085, .08, .17)), ((0, 0, -.32), (.07, .07, .1)), ((0, 0, -.44), (.055, .055, .04)), ((-.03, 0, -.1), (.06, .07, .1))]: p.mb(co, ext)
p.shell("ARMOR", (0, 0, -.19), (.1, .095, .2), dict(ymax=-.25, zmin=-.8, zmax=.75), t=.012)
p.shell("ARMOR", (0, 0, -.2), (.1, .095, .19), dict(xmin=.5, zmin=-.6, zmax=.6), t=.012)
P["thigh"] = p.build()
p = Part("shin")
for co, ext in [((0, .025, -.15), (.06, .065, .12)), ((0, 0, -.3), (.045, .05, .1)), ((0, 0, -.42), (.04, .04, .04))]: p.mb(co, ext)
p.shell("TRIM", (0, -.035, .005), (.058, .045, .068), dict(ymax=-.3), t=.01, seg=24)
p.shell("ARMOR", (0, 0, -.25), (.078, .085, .21), dict(ymax=.3, zmin=-.85), t=.012)
p.shell("ARMOR", (0, -.06, -.455), (.065, .14, .055), dict(zmin=-.55), t=.012)
p.cyl("TRIM", (0, -.06, -.49), .07, .07, .022, scl=(1, 2.05, 1), seg=24)
p.torus("TRIM", (0, 0, -.07), .07, .012)
p.cyl("GLOW", (0, F * .084, -.24), .012, .012, .16, seg=8)
P["shin"] = p.build()
# ---------------- props ----------------
p = Part("prop_shield")
p.shell("TRIM", (0, 0, 0), (.34, .34, .08), dict(zmin=.1), t=.02, seg=48)
p.shell("ARMOR", (0, 0, .005), (.27, .27, .075), dict(zmin=.3), t=.02, seg=48)
p.torus("TRIM", (0, 0, .05), .17, .015, seg=40)
p.gem("GLOW", (0, 0, .085), .07, rot=(0, 0, 0))
P["prop_shield"] = p.build()
p = Part("prop_hammer")
p.cyl("SUIT", (0, 0, -.2), .022, .022, .42, seg=12); p.torus("TRIM", (0, 0, -.38), .026, .01)
p.shell("TRIM", (0, 0, .05), (.15, .09, .09), dict(), t=.01, rot=(0, math.pi / 2, 0), seg=24)
p.cyl("TRIM", (0, 0, .05), .085, .085, .3, rot=(0, math.pi / 2, 0), seg=8)
for s in (-1, 1): p.cyl("ARMOR", (s * .155, 0, .05), .095, .095, .025, rot=(0, math.pi / 2, 0), seg=8)
p.gem("GLOW", (0, F * .09, .05), .04)
P["prop_hammer"] = p.build()
p = Part("prop_blade")
p.cyl("SUIT", (0, 0, -.08), .018, .018, .16, seg=12); p.cyl("TRIM", (0, 0, .01), .1, .1, .03, seg=4, scl=(1, .25, 1))
p.cyl("GLOW", (0, 0, .35), .04, .008, .66, seg=4, scl=(1, .25, 1))
P["prop_blade"] = p.build()
# ---------------- export ----------------
for ob in bpy.data.objects: ob.select_set(ob.name in P)
bpy.ops.export_scene.gltf(filepath=OUT + "/fighter_parts.glb", export_format="GLB", use_selection=True, export_apply=True,
                          export_animations=False, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
                          export_draco_position_quantization=12, export_draco_normal_quantization=8)
tris = sum(sum(len(pl.vertices) - 2 for pl in o.data.polygons) for o in P.values())
print("PARTS_OK", len(P), "tris", tris, "bytes", os.path.getsize(OUT + "/fighter_parts.glb"), {k: len(o.data.polygons) for k, o in P.items()})
if PREVIEW:
    sc = bpy.context.scene
    def inst(name, loc, mirror, tag):
        o = bpy.data.objects.new("pv", P[name].data); o.location = loc; o["fig"] = tag
        if mirror: o.scale.x = -1
        sc.collection.objects.link(o)
    figs = [(-1.0, "head_helm", 1.0, (.04, .35, .42), (.85, .85, .9)), (0, "head_crown", 1.25, (.35, .08, .45), (.9, .7, .3)), (1.0, "head_cowl", .92, (.85, .3, .04), (.15, .15, .17))]
    for k, (x0, head, bw, arm, trim) in enumerate(figs):
        tag = str(k); s2 = math.sqrt(bw)
        inst("pelvis", (x0, 0, 1.0), 0, tag); inst("torso", (x0, 0, 1.08), 0, tag); inst(head, (x0, 0, 1.66), 0, tag)
        for s in (1, -1):
            inst("upperarm", (x0 + s * .23 * bw, 0, 1.56), s < 0, tag); inst("forearm", (x0 + s * .23 * bw, 0, 1.24), s < 0, tag)
            inst("thigh", (x0 + s * .1 * bw, 0, .96), s < 0, tag); inst("shin", (x0 + s * .1 * bw, 0, .5), s < 0, tag)
        A = MATS["ARMOR"].copy(); A.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*arm, 1)
        T = MATS["TRIM"].copy(); T.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*trim, 1)
        for o in sc.objects:
            if o.get("fig") == tag:
                for i, m in ((0, A), (1, T)): o.material_slots[i].link = "OBJECT"; o.material_slots[i].material = m
                if o.scale.x > 0 or True: o.scale = (o.scale.x * (bw if "torso" in o.data.name else 1), o.scale.y, o.scale.z)
    for o in P.values(): o.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.view_layer.objects.active
    fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fb = fm.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (.02, .02, .03, 1); fb.inputs["Roughness"].default_value = .18; fb.inputs["Metallic"].default_value = .7; fl.data.materials.append(fm)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.015, .015, .04, 1)
    tgt = bpy.data.objects.new("tgt", None); tgt.location = (0, 0, 1.15); sc.collection.objects.link(tgt)
    for n, t, loc, e, col in [("Key", "AREA", (2.5, -3.5, 3.2), 500, (1, .95, .9)), ("Fill", "AREA", (-3, -2.5, 1.6), 110, (.6, .75, 1)),
                              ("RimL", "SPOT", (-2.2, 2.8, 2.6), 1400, (1, .5, .25)), ("RimR", "SPOT", (2.4, 2.8, 2.6), 1400, (.35, .55, 1))]:
        d = bpy.data.lights.new(n, t); d.energy = e; d.color = col
        if t == "AREA": d.size = 2.5
        o = bpy.data.objects.new(n, d); o.location = loc; sc.collection.objects.link(o); o.constraints.new("TRACK_TO").target = tgt
    cd = bpy.data.cameras.new("cam"); cd.lens = 45; cam = bpy.data.objects.new("cam", cd); cam.location = (1.2, -5.0, 1.6); sc.collection.objects.link(cam)
    cam.constraints.new("TRACK_TO").target = tgt; sc.camera = cam
    sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 1400, 900; sc.render.filepath = OUT + "/fighters_preview.png"
    bpy.ops.render.render(write_still=True); print("PREVIEW_OK")
