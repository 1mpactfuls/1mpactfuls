"""Stage 9a (cap_v08 -> work w1): real tactical combat boots. Voxel-fused offset shell of the body lower leg/foot (toes fused) + lugged sole,
toe cap, lace panel, eyelets, laces, padded collar, heel tab, seams; rigid weights foot/toe/shin; body foot geometry masked."""
import bpy, bmesh, math, sys, random
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from capgeo import *
from capmat import G, M, lin
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
random.seed(7)
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v08.blend")
body = bpy.data.objects["GEO_captain_america_body"]; boots = bpy.data.objects["GEO_captain_america_boots"]
ZTOP = 0.335
# ---------- 1. source region from body (left leg), offset, cap, voxel remesh ----------
bm = bmesh.new(); bm.from_mesh(body.data)
for l in list(bm.verts.layers.shape): pass
keep = [f for f in bm.faces if all(v.co.x > 0.03 and v.co.z < 0.36 for v in f.verts)]
rest = [f for f in bm.faces if f not in set(keep)]
bmesh.ops.delete(bm, geom=rest, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts:
    toe = 1.0 if (v.co.y < -0.075 and v.co.z < 0.075) else 0.0
    v.co = v.co + v.normal * (0.0075 + 0.0095 * toe)
bd = [e for e in bm.edges if e.is_boundary]
bmesh.ops.holes_fill(bm, edges=bd, sides=200)
me = bpy.data.meshes.new("boot_tmp"); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new("boot_tmp", me); bpy.context.scene.collection.objects.link(ob); activate(ob)
me.remesh_voxel_size = 0.0075; bpy.ops.object.voxel_remesh()
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > ZTOP], context='VERTS')
for _ in range(5): bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.normal_update()
print("upper tris", len(bm.faces))
# inner lip at the collar
bd = [e for e in bm.edges if e.is_boundary]
cen = V((sum(v.co.x for e in bd for v in e.verts) / (2 * len(bd)), sum(v.co.y for e in bd for v in e.verts) / (2 * len(bd)), 0))
r = bmesh.ops.extrude_edge_only(bm, edges=bd)
for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
    d = V((cen.x - v.co.x, cen.y - v.co.y, 0)).normalized(); v.co += d * 0.0045 + V((0, 0, -0.004))
bm.normal_update()
bm.faces.ensure_lookup_table()
UP_N = len(bm.faces)
bvh = BVHTree.FromBMesh(bm)
vs0 = [v.co.copy() for v in bm.verts]
# ---------- helpers on the upper ----------
fb = {}; sb = {}
for p in vs0:
    if p.z < 0.12: fb.setdefault(round(p.y / 0.012), []).append(p)
    if p.z >= 0.09: sb.setdefault(round(p.z / 0.02), []).append(p)
def near_key(d, k):
    if k in d: return d[k]
    return d[min(d, key=lambda q: abs(q - k))]
def cen_of(lst): return V((sum(p.x for p in lst) / len(lst), sum(p.y for p in lst) / len(lst), sum(p.z for p in lst) / len(lst)))
def xmid(c):
    if c.z > 0.11: return cen_of(near_key(sb, round(c.z / 0.02))).x
    return cen_of(near_key(fb, round(c.y / 0.012))).x
def smooth01(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
ytip = min(p.y for p in vs0); print("ytip", ytip)
def hit(o, d):
    h = bvh.ray_cast(o, d, 1.0); return (h[0], h[1]) if h[0] is not None else (None, None)
# ---------- 2. sole ----------
bot = [p for p in vs0 if p.z < 0.016]
c0 = V((sum(p.x for p in bot) / len(bot), sum(p.y for p in bot) / len(bot), 0))
NB = 96; R = [0.0] * NB
for p in bot:
    a = math.atan2(p.y - c0.y, p.x - c0.x); b = int((a + math.pi) / (2 * math.pi) * NB) % NB
    R[b] = max(R[b], math.hypot(p.x - c0.x, p.y - c0.y))
for _ in range(2):
    R = [max(R[i], (R[i - 1] + R[(i + 1) % NB]) / 2) if R[i] < 0.02 else R[i] for i in range(NB)]
R = [(R[i - 1] + 2 * R[i] + R[(i + 1) % NB]) / 4 for i in range(NB)]
def Rat(a): return R[int((a + math.pi) / (2 * math.pi) * NB) % NB]
rings_def = [(0.016, 0.0035, 0), (0.009, 0.0085, 0), (-0.004, 0.0085, 0), (-0.018, 0.0085, 0), (-0.0235, 0.0045, 0)]
rings = []
for z, off, _ in rings_def:
    ring = []
    for i in range(NB):
        a = -math.pi + 2 * math.pi * (i + 0.5) / NB; rr = R[i] + off
        heel = smooth01(0.03, 0.06, c0.y + rr * math.sin(a) - c0.y) if False else 0
        y = c0.y + rr * math.sin(a)
        extra = 0.003 * smooth01(c0.y + 0.03, c0.y + 0.06, y) if z < 0.0 else 0.0     # heel block
        rr += extra
        ring.append(bm.verts.new(V((c0.x + rr * math.cos(a), c0.y + rr * math.sin(a), z))))
    rings.append(ring)
sf = []
for A, B in zip(rings[:-1], rings[1:]):
    for i in range(NB): sf.append(poly(bm, [A[i], A[(i + 1) % NB], B[(i + 1) % NB], B[i]], 1))
sf.append(poly(bm, rings[0][::-1], 1)); sf.append(poly(bm, rings[-1], 1))
bmesh.ops.recalc_face_normals(bm, faces=[f for f in sf if f])
# lugs
nl = 0
yy = c0.y - 0.17; row = 0
while yy < c0.y + 0.15:
    xx = c0.x - 0.12
    while xx < c0.x + 0.12:
        ang = math.atan2(yy - c0.y, xx - c0.x)
        if math.hypot(xx - c0.x, yy - c0.y) < Rat(ang) - 0.0095 and not (0.0 < yy - c0.y < 0.03 and abs(xx - c0.x) < 0.02):
            rot = math.radians(38 if (int((xx - c0.x) / 0.013) % 2 == 0) else -38)
            cx, cy = math.cos(rot), math.sin(rot); hx, hy = 0.0052, 0.0034
            def P(a, b, z, s=1.0): return bm.verts.new(V((xx + (a * cx - b * cy) * s, yy + (a * cy + b * cx) * s, z)))
            t = [P(-hx, -hy, -0.0235), P(hx, -hy, -0.0235), P(hx, hy, -0.0235), P(-hx, hy, -0.0235)]
            b2 = [P(-hx, -hy, -0.0305, 0.8), P(hx, -hy, -0.0305, 0.8), P(hx, hy, -0.0305, 0.8), P(-hx, hy, -0.0305, 0.8)]
            lf = [poly(bm, [t[i], t[(i + 1) % 4], b2[(i + 1) % 4], b2[i]], 1) for i in range(4)] + [poly(bm, b2[::-1], 1)]
            bmesh.ops.recalc_face_normals(bm, faces=[f for f in lf if f]); nl += 1
        xx += 0.0125
    yy += 0.0125; row += 1
print("lugs", nl)
# ---------- 3. toe cap, panel, collar ----------
bm.normal_update(); bm.faces.ensure_lookup_table()
upf = [f for f in bm.faces if f.index < UP_N]
fc = {f: f.calc_center_median() for f in upf}
toecap = [f for f in upf if fc[f].y < ytip + 0.072 and fc[f].z > 0.017]
overlay(bm, toecap, 0.0042, 0)
panel = []
for f in upf:
    c = fc[f]; n = f.normal
    w = smooth01(0.06, 0.13, c.z); front = (-n.y) * w + n.z * (1 - w)
    if front > 0.5 and abs(c.x - xmid(c)) < 0.021 and c.y > ytip + 0.085 and c.z < ZTOP - 0.012 and c.z > 0.03: panel.append(f)
overlay(bm, panel, 0.0028, 0); print("panel faces", len(panel))
collar = [f for f in upf if fc[f].z > ZTOP - 0.032]
overlay(bm, collar, 0.0052, 0, bevel=0.6)
# ---------- 4. eyelets, laces, path ----------
st = []
for y in [ytip + 0.09 + 0.0215 * i for i in range(5)]:
    xm = xmid(V((0, y, 0.05))); p, n = hit(V((xm, y, 0.25)), V((0, 0, -1)))
    if p and p.z < 0.12: st.append((p, n))
for z in [0.125 + 0.0215 * i for i in range(10)]:
    xm = xmid(V((0, 0, z))); p, n = hit(V((xm, -0.3, z)), V((0, 1, 0)))
    if p and z < ZTOP - 0.02: st.append((p, n))
print("lace stations", len(st))
E_L, E_R = [], []
for i, (p, n) in enumerate(st):
    pa = st[max(i - 1, 0)][0]; pb = st[min(i + 1, len(st) - 1)][0]
    t = (pb - pa).normalized(); s = t.cross(n).normalized()
    if s.x < 0: s = -s
    for sg, lst in ((1, E_L), (-1, E_R)):
        c = p + s * 0.0165 * sg + n * 0.0036
        cyl(bm, c, n, 0.0042, 0.0016, 10, 2, hole=0.0022); lst.append((c, n, s))
for i in range(len(st) - 1):
    for A, B in ((E_L, E_R), (E_R, E_L)):
        a = A[i][0] + A[i][1] * 0.0012; b = B[i + 1][0] + B[i + 1][1] * 0.0012
        m = (a + b) / 2 + (A[i][1] + B[i + 1][1]).normalized() * 0.0016
        nn = (A[i][1] + B[i + 1][1]).normalized(); d = (b - a).normalized(); sd = nn.cross(d).normalized()
        v0 = ribbon(bm, [a, m, b], [nn.cross(d).normalized()] * 3 if False else [sd] * 3, 0.0034, 0.0018, 3)
# lace bow ends
if st:
    p, n = st[-1]; s = (E_L[-1][0] - E_R[-1][0]).normalized()
    for sg in (1, -1):
        a = E_L[-1][0] if sg > 0 else E_R[-1][0]
        pts = [a + n * 0.002, a + n * 0.009 + s * 0.012 * sg, a + n * 0.012 + s * 0.022 * sg]
        ribbon(bm, pts, [n.cross((pts[2] - pts[0]).normalized()).normalized()] * 3, 0.0038, 0.0018, 3)
# ---------- 5. heel tab ----------
xm = xmid(V((0, 0, 0.31))); pb_, nb_ = hit(V((xm, 0.3, 0.30)), V((0, -1, 0)))
if pb_:
    prof = [(0.0035, 0.285), (0.011, 0.306), (0.0135, 0.330), (0.010, 0.349), (0.0035, 0.356), (0.0, 0.346)]
    pts = [V((xm, pb_.y + dy, z)) for dy, z in prof]
    ribbon(bm, pts, [V((1, 0, 0))] * len(pts), 0.024, 0.0034, 0)
# ---------- 6. seams (ridges) ----------
def ridge(pts, w=0.0022, th=0.0018, mat=0):
    P = []; S = []
    for q in pts:
        loc, n = snap(bvh, q, 0.0003); P.append(loc + n * 0.0004); S.append(n)
    sides = []
    for i in range(len(P)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); sides.append(t.cross(S[i]).normalized())
    ribbon(bm, P, sides, w, th, mat)
def ring_pts(z, nseg=56):
    lst = [p for p in vs0 if abs(p.z - z) < 0.006]
    if not lst: return []
    cc = cen_of(lst); out = []
    for k in range(nseg):
        a = 2 * math.pi * k / nseg; d = V((math.cos(a), math.sin(a), 0))
        h = bvh.ray_cast(V((cc.x, cc.y, z)) + d * 0.001, d, 0.3)
        if h[0] is not None: out.append(h[0])
    return out
for z, wd in ((0.020, 0.0034), (0.066, 0.0022), (0.288, 0.0022)):
    pts = ring_pts(z)
    if pts: pts.append(pts[0]); ridge(pts, wd, 0.0016)
for z0, z1 in ((0.04, 0.325),):
    pts = []
    for z in [z0 + (z1 - z0) * i / 14 for i in range(15)]:
        xm = xmid(V((0, 0, z))); p, n = hit(V((xm, 0.3, z)), V((0, -1, 0)))
        if p: pts.append(p)
    if len(pts) > 3: ridge(pts, 0.0026, 0.0016)
for sgx in (1, -1):
    pts = []
    for z in [0.10 + 0.0225 * i for i in range(10)]:
        lst = near_key(sb, round(z / 0.02)); cc = cen_of(lst)
        o = V((cc.x - sgx * 0.2, cc.y, z)); h = bvh.ray_cast(o, V((sgx, 0, 0)), 0.5) if False else bvh.ray_cast(V((cc.x + sgx * 0.2, cc.y, z)), V((-sgx, 0, 0)), 0.5)
        if h[0] is not None: pts.append(h[0])
    if len(pts) > 3: ridge(pts, 0.0022, 0.0016)
# ---------- 7. mirror to R, positional rigid weights, write to the boots object ----------
bm.normal_update()
def build_mesh(bm_src, flip):
    me2 = bpy.data.meshes.new("boots_new"); bmm = bmesh.new()
    mp = {}
    for v in bm_src.verts: mp[v] = bmm.verts.new(V((-v.co.x, v.co.y, v.co.z)) if flip else v.co)
    for f in bm_src.faces:
        vs = [mp[v] for v in f.verts]
        if flip: vs = vs[::-1]
        nf = bmm.faces.new(vs); nf.material_index = f.material_index; nf.smooth = True
    return bmm
bL = build_mesh(bm, False); bR = build_mesh(bm, True)
tot = bmesh.new()
for b_ in (bL, bR):
    tmp = bpy.data.meshes.new("t"); b_.to_mesh(tmp); tot.from_mesh(tmp); bpy.data.meshes.remove(tmp)
tot.to_mesh(me); 
# reload into boots object
newme = bpy.data.meshes.new("GEO_captain_america_boots"); tot.to_mesh(newme); tot.free()
old = boots.data; boots.data = newme
boots.vertex_groups.clear()
names = ["toe", "foot", "shin"]
vg = {}
for sf_ in (".L", ".R"):
    for n in names: vg[n + sf_] = boots.vertex_groups.new(name=n + sf_)
acc = {k: [] for k in vg}
for v in newme.vertices:
    sfx = ".L" if v.co.x > 0 else ".R"; p = v.co
    t = smooth01(-0.045, -0.075, p.y) if False else (1 - smooth01(ytip + 0.125, ytip + 0.095, p.y) * 0 )
    ty = smooth01(-0.045, -0.078, -(-p.y)) if False else smooth01(0.045, 0.078, -p.y)
    wt = ty * (1 - smooth01(0.075, 0.105, p.z))
    ws = smooth01(0.105, 0.165, p.z); wf = max(0.0, 1.0 - wt - ws)
    for n, w in (("toe", wt), ("foot", wf), ("shin", ws)):
        if w > 0.002: acc[n + sfx].append((v.index, w))
for k, lst in acc.items():
    for i, w in lst: vg[k].add([i], w, 'REPLACE')
for me_ in [bpy.data.meshes["boot_tmp"]]: pass
bpy.data.objects.remove(ob, do_unlink=True)
# materials
def boot_mats():
    g = M("CAP_boot"); p, o = g.princ(); rp = g.rp()
    vo = g.n('ShaderNodeTexVoronoi', inputs={'Scale': 700, 'Randomness': 1.0}); g.L(rp, vo.inputs['Vector'])
    grain = g.maprange(vo.outputs['Distance'], 0.15, 0.55, 1, 0)
    big = g.noise(rp, 9, 4, 0.55).outputs['Fac']; med = g.noise(rp, 55, 3, 0.6).outputs['Fac']
    ao = g.n('ShaderNodeAmbientOcclusion', inside=False, only_local=True, inputs={'Distance': 0.01})
    col = g.mix(lin("#1d140e"), lin("#2d1f15"), g.maprange(big, 0.35, 0.7, 0, 1))
    col = g.mix(col, lin("#0c0907"), g.math('MULTIPLY', g.maprange(ao.outputs['AO'], 0.9, 0.3, 0, 1), 0.7))
    scuff = g.maprange(med, 0.55, 0.75, 0, 1); col = g.mix(col, lin("#4a3a2c"), g.math('MULTIPLY', scuff, 0.35))
    g.L(col, p.inputs['Base Color'])
    g.L(g.math('ADD', g.maprange(big, 0.3, 0.7, 0.38, 0.62), g.math('MULTIPLY', scuff, -0.12)), p.inputs['Roughness'])
    g.L(g.bump(g.math('ADD', g.math('MULTIPLY', grain, 0.7), g.math('MULTIPLY', med, 0.3)), 0.35, 0.0012), p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.35; p.inputs['Specular IOR Level'].default_value = 0.5
    mb = g.m
    g = M("CAP_sole"); p, o = g.princ(); rp = g.rp()
    n1 = g.noise(rp, 420, 3, 0.6).outputs['Fac']; n2 = g.noise(rp, 14, 4, 0.55).outputs['Fac']
    col = g.mix(lin("#0d0d0e"), lin("#232220"), g.maprange(n2, 0.4, 0.7, 0, 1))
    col = g.mix(col, lin("#3a352c"), g.math('MULTIPLY', g.maprange(g.noise(rp, 9, 3, 0.7).outputs['Fac'], 0.5, 0.8, 0, 1), 0.6))   # dirt
    g.L(col, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.88
    g.L(g.bump(n1, 0.25, 0.0008), p.inputs['Normal']); p.inputs['Specular IOR Level'].default_value = 0.3
    ms = g.m
    g = M("CAP_lace"); p, o = g.princ(); rp = g.rp()
    ck = g.n('ShaderNodeTexChecker', inputs={'Scale': 900}); g.L(rp, ck.inputs['Vector'])
    g.L(g.mix(lin("#2b2a24"), lin("#3b3a30"), ck.outputs['Fac']), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.8
    ml = g.m
    return mb, ms, ml
mb, ms, ml = boot_mats()
boots.data.materials.clear()
for m in (mb, ms, bpy.data.materials["CAP_steel"], ml): boots.data.materials.append(m)
for p in boots.data.polygons: p.use_smooth = True
a = boots.data.attributes.get("rp") or boots.data.attributes.new("rp", 'FLOAT_VECTOR', 'POINT')
a.data.foreach_set("vector", [c for v in boots.data.vertices for c in v.co])
# lace material index: ribbons made with mat 3 -> already; eyelets mat 2
boots.color = (1, 1, 1, 1); boots["cap_role"] = "leather"
# body: mask feet (z<0.30) and hands later
bg = body.vertex_groups.get("MASK_hidden") or body.vertex_groups.new(name="MASK_hidden")
bg.add([v.index for v in body.data.vertices if v.co.z < 0.30 and abs(v.co.x) > 0.02], 1.0, 'REPLACE')
if not any(m.type == 'MASK' for m in body.modifiers):
    mk = body.modifiers.new("Mask_hidden", 'MASK'); mk.vertex_group = "MASK_hidden"; mk.invert_vertex_group = True
print("boots tris", tri_count([boots]), "body tris", tri_count([body]))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_w1.blend")
