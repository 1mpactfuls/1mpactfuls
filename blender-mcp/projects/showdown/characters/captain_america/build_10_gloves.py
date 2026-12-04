"""Stage 9b (w1 -> w2): finished tactical gloves. Clean per-segment finger weights, knuckle plates (rigid per proximal bone), back-of-hand plate,
palm pad, wrist strap + buckle, flared cuff, finger seams and joint wrinkles. Body hand geometry masked under the gloves."""
import bpy, bmesh, math, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from capgeo import *
from capmat import G, M, lin
from mathutils import Vector as V, kdtree
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_w1.blend")
rig = bpy.data.objects["RIG_captain_america"]; gl = bpy.data.objects["GEO_captain_america_gloves"]; body = bpy.data.objects["GEO_captain_america_body"]
bm = bmesh.new(); bm.from_mesh(gl.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
dl = bm.verts.layers.deform.verify()
gidx = {g.name: g.index for g in gl.vertex_groups}
def bone(n): b = rig.data.bones[n]; return V(b.head_local), V(b.tail_local)
FING = ["index", "middle", "ring", "pinky", "thumb"]
def segdist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + ab * t)).length
# ---- 1. clean per-segment weights ----
for sfx in (".L", ".R"):
    names = ["forearm", "hand"] + ["%s.%02d" % (f, k) for f in FING for k in (1, 2, 3)]
    segs = {n: bone(n + sfx) for n in names}
    sgn = 1 if sfx == ".L" else -1
    for v in bm.verts:
        if v.co.x * sgn < 0.0: continue
        d = {n: segdist(v.co, *segs[n]) for n in names}
        # fingertip/finger regions are nearer fingers; palm/back nearer hand; z cuff -> forearm blend
        dm = min(d.values()); w = {n: max(0.0, 1 - (dd - dm) / 0.0075) ** 2 for n, dd in d.items()}
        # cuff: above wrist blend to forearm
        if v.co.z > 0.955:
            f = min(1, (v.co.z - 0.955) / 0.045); w["forearm"] = w.get("forearm", 0) + f * 2.0; w["hand"] = w.get("hand", 0) + (1 - f) * 1.0
        s = sum(w.values()); v[dl].clear()
        for n, ww in w.items():
            if ww / s > 0.01: v[dl][gidx[n + sfx]] = ww / s
orig_n = len(bm.verts)
hand_v = [v for v in bm.verts if abs(v.co.x) > 0.3]
for _ in range(3):
    new = {}
    for v in hand_v:
        nb = [e.other_vert(v) for e in v.link_edges]; acc = {}
        for g, w in v[dl].items(): acc[g] = acc.get(g, 0) + w * 0.5
        for u in nb:
            for g, w in u[dl].items(): acc[g] = acc.get(g, 0) + w * 0.5 / len(nb)
        new[v] = acc
    for v, acc in new.items():
        t = sum(acc.values()); v[dl].clear()
        for g, w in acc.items():
            if w / t > 0.01: v[dl][g] = w / t
bm.normal_update()
kd = kdtree.KDTree(orig_n)
for v in bm.verts: kd.insert(v.co, v.index)
kd.balance()
bvh = BVHTree.FromBMesh(bm)
fcs = {f: f.calc_center_median() for f in bm.faces}
orig_faces = list(bm.faces)
slots = {"glove": 0, "pad": 1, "plate": 2, "steel": 3}
forced = {}
def snapn(p, off=0.0):
    loc, n, i, d = bvh.find_nearest(p); return loc + n * off, n
for sfx, sgn in ((".L", 1), (".R", -1)):
    dd = V((sgn, 0, 0))   # dorsal direction
    fb = {f: bone("%s.01%s" % (f, sfx)) for f in FING[:4]}
    hh, ht = bone("hand" + sfx)
    ys = [fb[f][0].y for f in fb]; ylo, yhi = min(ys) - 0.011, max(ys) + 0.011
    zk = max(fb[f][0].z for f in fb)
    Y = V((0, 1, 0))
    def grid(c, u, v, u0, u1, v0, v1, nu, nv, sd):
        return [[c + u * (u0 + (u1 - u0) * i / (nu - 1)) + v * (v0 + (v1 - v0) * j / (nv - 1)) + dd * sd for j in range(nv)] for i in range(nu)]
    # knuckle plates, rigid per proximal bone
    for f in FING[:4]:
        a, b = fb[f]; ax = (b - a).normalized(); L = (b - a).length
        wd = 0.0069 if f != "pinky" else 0.0062
        nv_ = patch(bm, bvh, grid(a, ax, Y, 0.002, L * 0.9, -wd, wd, 6, 5, 0.02), 0.0030, 2)
        for v in nv_: forced[v] = ["%s.01%s" % (f, sfx)]
    # back-of-hand plate (rigid on hand) + palm pad
    hax = (ht - hh).normalized(); hc = hh + hax * 0.0
    nv_ = patch(bm, bvh, grid(hc, hax, Y, 0.022, 0.062, ylo + 0.004, yhi - 0.004, 7, 9, 0.02), 0.0030, 2)
    for v in nv_: forced[v] = ["hand" + sfx]
    patch(bm, bvh, grid(hc, hax, Y, 0.028, 0.074, ylo + 0.008, yhi - 0.008, 7, 9, -0.03), 0.0022, 1, rev=True)
    # wrist strap / flared cuff built from rings snapped to the glove
    def ring(z, off, nseg=40):
        sec = [v.co for v in bm.verts if v.index < orig_n and v.co.x * sgn > 0.3 and abs(v.co.z - z) < 0.004]
        cc = sum(sec, V()) / len(sec); out = []
        for k in range(nseg):
            a_ = 2 * math.pi * k / nseg; d_ = V((math.cos(a_), math.sin(a_), 0))
            h = bvh.ray_cast(V((cc.x, cc.y, z)), d_, 0.2)
            out.append(h[0] + d_ * 0.03 if h[0] is not None else cc + d_ * 0.03)
        return out
    def band(rows, mat):
        P = [ring(z, 0) for z, _ in rows]; offs = [[o] * (len(P[0]) + 1) for _, o in rows]
        P = [r + [r[0]] for r in P]; return patch(bm, bvh, P, offs, mat, bevel=0.0)
    band([(0.980, 0.0), (0.9835, 0.0038), (1.000, 0.0044), (1.016, 0.0058), (1.0225, 0.0030)], 0)
    band([(0.947, 0.0), (0.9495, 0.0042), (0.9645, 0.0042), (0.967, 0.0)], 0)
    sec = [v.co for v in bm.verts if v.index < orig_n and v.co.x * sgn > 0.3 and abs(v.co.z - 0.957) < 0.004]
    cc = sum(sec, V()) / len(sec); h = bvh.ray_cast(cc, dd, 0.2)
    if h[0] is not None:
        c = h[0] + dd * 0.0052
        for (oy, oz, hy, hz) in ((-0.0083, 0, 0.0011, 0.0072), (0.0083, 0, 0.0011, 0.0072), (0, 0.0066, 0.0083, 0.0011), (0, -0.0066, 0.0083, 0.0011), (0, 0, 0.0007, 0.0066)):
            box(bm, c + Y * oy + V((0, 0, 1)) * oz, dd * 0.0017, Y * hy, V((0, 0, 1)) * hz, 3)
    # seams along finger sides + joint wrinkles
    for f in FING:
        pts = [bone("%s.01%s" % (f, sfx))[0]]
        for k in (1, 2, 3): pts.append(bone("%s.%02d%s" % (f, k, sfx))[1])
        a3, b3 = bone("%s.03%s" % (f, sfx)); pts.append(b3 + (b3 - a3) * 0.8)
        for sy in (1, -1):
            P = []; S = []
            for q in pts:
                loc, n = snapn(q + V((0, sy * 0.0072, 0)), 0.0004); P.append(loc); S.append(n)
            sides = [((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()).cross(S[i]).normalized() for i in range(len(P))]
            ribbon(bm, P, sides, 0.0016, 0.0012, 0)
        if f == "thumb": continue
        for k in (2, 3):
            J = bone("%s.%02d%s" % (f, k, sfx))[0]; a, b = bone("%s.%02d%s" % (f, k, sfx)); ax = (b - a).normalized()
            for kk in (-1, 0, 1):
                Jk = J + ax * 0.0034 * kk; P = []; S = []
                for ang in range(-90, 91, 22):
                    r = math.radians(ang); q = Jk + dd * 0.0095 * math.cos(r) + V((0, 1, 0)) * 0.0095 * math.sin(r)
                    loc, n = snapn(q, 0.0003); P.append(loc); S.append(n)
                sides = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized().cross(S[i]).normalized() for i in range(len(P))]
                ribbon(bm, P, sides, 0.0012, 0.0010, 0)
bm.verts.ensure_lookup_table()
# ---- weights for new geometry: nearest original vertex (plates forced rigid) ----
for v in bm.verts:
    if v.index < orig_n: continue
    if v in forced:
        v[dl].clear(); v[dl][gidx[forced[v][0]]] = 1.0
    else:
        _, i, _ = kd.find(v.co); v[dl].clear()
        for g, w in bm.verts[i][dl].items(): v[dl][g] = w
bm.to_mesh(gl.data); bm.free()
gl.data.materials.clear()
def mat_glove():
    g = M("CAP_glove"); p, o = g.princ(); rp = g.rp()
    vo = g.n('ShaderNodeTexVoronoi', inputs={'Scale': 520, 'Randomness': 1.0}); g.L(rp, vo.inputs['Vector'])
    grain = g.maprange(vo.outputs['Distance'], 0.15, 0.6, 1, 0); big = g.noise(rp, 10, 4, 0.55).outputs['Fac']; med = g.noise(rp, 70, 3, 0.6).outputs['Fac']
    ao = g.n('ShaderNodeAmbientOcclusion', inside=False, only_local=True, inputs={'Distance': 0.006})
    col = g.mix(lin("#1a1410"), lin("#2a2019"), g.maprange(big, 0.35, 0.7, 0, 1))
    col = g.mix(col, lin("#0a0807"), g.math('MULTIPLY', g.maprange(ao.outputs['AO'], 0.9, 0.3, 0, 1), 0.75))
    col = g.mix(col, lin("#4d3d2e"), g.math('MULTIPLY', g.maprange(med, 0.6, 0.78, 0, 1), 0.3))
    g.L(col, p.inputs['Base Color']); g.L(g.math('ADD', g.maprange(big, 0.3, 0.7, 0.4, 0.58), 0.0), p.inputs['Roughness'])
    g.L(g.bump(g.math('ADD', g.math('MULTIPLY', grain, 0.7), g.math('MULTIPLY', med, 0.3)), 0.4, 0.001), p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.12; p.inputs['Specular IOR Level'].default_value = 0.5
    return g.m
def mat_pad():
    g = M("CAP_pad"); p, o = g.princ(); rp = g.rp()
    n = g.noise(rp, 300, 3, 0.6).outputs['Fac']; g.L(g.mix(lin("#0f0f10"), lin("#1c1b1a"), n), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.78
    g.L(g.bump(n, 0.25, 0.0006), p.inputs['Normal']); return g.m
for m in (mat_glove(), mat_pad(), bpy.data.materials["CAP_armor"], bpy.data.materials["CAP_steel"]): gl.data.materials.append(m)
for p in gl.data.polygons: p.use_smooth = True
a = gl.data.attributes.get("rp") or gl.data.attributes.new("rp", 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set("vector", [c for v in gl.data.vertices for c in v.co])
gl.color = (1, 1, 1, 1)
# ---- mask the body hands (under gloves) ----
bg = body.vertex_groups["MASK_hidden"]
bg.add([v.index for v in body.data.vertices if abs(v.co.x) > 0.40 and v.co.z < 0.985], 1.0, 'REPLACE')
print("gloves tris", tri_count([gl]), "body tris", tri_count([body]))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_w2.blend")
