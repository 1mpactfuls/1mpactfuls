"""Stage 9c (w2 -> w3): armour re-grade (dark gunmetal), skin SSS/T-zone/lid AO, eyes (radial iris, limbal ring, wet cornea),
denser brows, subtle stubble, temple hair, and Attach-Hair-Curves deformation so hair/brows/stubble follow shape keys + rig."""
import bpy, bmesh, math, sys, random
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from capmat import G, M, lin
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
random.seed(11)
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_w2.blend")
D = bpy.data.objects; body = D["GEO_captain_america_body"]; rig = D["RIG_captain_america"]
# ---------------- jaw_open: tame the bulky under-chin ----------------
kbs = body.data.shape_keys.key_blocks; kj = kbs["jaw_open"]; kbase = kbs["Basis"]; nV = len(body.data.vertices)
dl_ = [kj.data[i].co - kbase.data[i].co for i in range(nV)]
def sm(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
wj = []
for v in body.data.vertices:
    wj.append(sm(-0.15, -0.7, v.normal.z) * sm(1.70, 1.635, v.co.z) * sm(-0.02, -0.12, v.co.y + 0.12 * 0 - 0.0) if False else sm(-0.15, -0.7, v.normal.z) * sm(1.70, 1.635, v.co.z))
adj = [[] for _ in range(nV)]
for e in body.data.edges: adj[e.vertices[0]].append(e.vertices[1]); adj[e.vertices[1]].append(e.vertices[0])
dl_ = [d * (1 - 0.7 * wj[i]) for i, d in enumerate(dl_)]
sel = [i for i in range(nV) if body.data.vertices[i].co.z < 1.71 and body.data.vertices[i].co.z > 1.5 and wj[i] > 0.02 or (wj[i] > 0.02)]
for _ in range(6):
    nd = list(dl_)
    for i in sel:
        if adj[i]: nd[i] = dl_[i] * 0.4 + sum((dl_[j] for j in adj[i]), V()) / len(adj[i]) * 0.6
    dl_ = nd
for i in range(nV): kj.data[i].co = kbase.data[i].co + dl_[i]
# ---------------- blink keys: soften the hard step around the lids ----------------
for kn in ("blink_L", "blink_R"):
    kk = kbs[kn]; dd_ = [kk.data[i].co - kbase.data[i].co for i in range(nV)]
    mg = [d.length for d in dd_]; mx_ = max(mg)
    band = [i for i in range(nV) if mg[i] < 0.9 * mx_ and (mg[i] > 1e-6 or any(mg[j] > 1e-6 for j in adj[i]))]
    for _ in range(5):
        nd = list(dd_)
        for i in band:
            if adj[i]: nd[i] = dd_[i] * 0.35 + sum((dd_[j] for j in adj[i]), V()) / len(adj[i]) * 0.65
        dd_ = nd
    for i in range(nV): kk.data[i].co = kbase.data[i].co + dd_[i]
    print("smoothed", kn, "band", len(band), "max", round(mx_, 4))
# ---------------- ARMOUR ----------------
g = M("CAP_armor"); p, o = g.princ(); rp = g.rp()
base = g.mix(lin("#141a24"), lin("#1c2330"), g.maprange(g.noise(rp, 7, 3, 0.5).outputs['Fac'], 0.35, 0.65, 0, 1))
streak = g.vmath('MULTIPLY', rp, (900, 900, 22)); nb = g.n('ShaderNodeTexNoise', inputs={'Scale': 1.0, 'Detail': 6, 'Roughness': 0.65}); g.L(streak.outputs[0], nb.inputs['Vector'])
brush = nb.outputs['Fac']
vor = g.n('ShaderNodeTexVoronoi', inputs={'Scale': 95, 'Randomness': 1.0}); vor.feature = 'DISTANCE_TO_EDGE'; g.L(g.vmath('MULTIPLY', rp, (1, 0.12, 1)).outputs[0], vor.inputs['Vector'])
scr = g.maprange(vor.outputs['Distance'], 0.0, 0.015, 1, 0); scr = g.math('MULTIPLY', scr, g.maprange(g.noise(rp, 30, 3, 0.5).outputs['Fac'], 0.52, 0.62, 0, 1))
ao = g.n('ShaderNodeAmbientOcclusion', inside=True, only_local=True, inputs={'Distance': 0.005})
edge = g.maprange(ao.outputs['AO'], 0.78, 0.35, 0, 1)
wearn = g.math('MULTIPLY', edge, g.maprange(g.noise(rp, 22, 4, 0.6).outputs['Fac'], 0.3, 0.6, 0.35, 1))
cav = g.n('ShaderNodeAmbientOcclusion', inside=False, only_local=True, inputs={'Distance': 0.02})
col = g.mix(base, lin("#06080c"), g.math('MULTIPLY', g.maprange(cav.outputs['AO'], 0.8, 0.2, 0, 1), 0.6))
col = g.mix(col, lin("#5d636c"), wearn); col = g.mix(col, lin("#4a4f57"), g.math('MULTIPLY', scr, 0.55))
g.L(col, p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
rough = g.math('ADD', g.maprange(brush, 0.3, 0.7, 0.33, 0.52), g.math('MULTIPLY', g.math('ADD', scr, wearn), -0.08))
g.L(g.math('ADD', rough, g.math('MULTIPLY', g.noise(rp, 14, 3, 0.5).outputs['Fac'], 0.08), True), p.inputs['Roughness'])
p.inputs['Anisotropic'].default_value = 0.55; p.inputs['Anisotropic Rotation'].default_value = 0.0
tg = g.n('ShaderNodeTangent', direction_type='RADIAL', axis='Z'); g.L(tg.outputs[0], p.inputs['Tangent'])
g.L(g.bump(g.math('ADD', g.math('MULTIPLY', brush, 0.35), g.math('MULTIPLY', scr, -0.9)), 0.14, 0.0018), p.inputs['Normal'])
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.get("cap_role") == "armor": ob.color = (1, 1, 1, 1)
# ---------------- SKIN ----------------
sk = bpy.data.materials["CAP_skin"]; nt = sk.node_tree; H = G.__new__(G); H.m = sk; H.nt = nt; H.y = 0
pr = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
pr.inputs['Subsurface Weight'].default_value = 0.4; pr.inputs['Subsurface Scale'].default_value = 0.011; pr.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
pr.inputs['Specular IOR Level'].default_value = 0.5
hv = [v.co for v in body.data.vertices if v.co.z > 1.68]
nose = min((v for v in hv if abs(v.x) < 0.012 and 1.68 < v.z < 1.76), key=lambda v: v.y)
fore = min((v for v in hv if abs(v.x) < 0.012 and 1.78 < v.z < 1.82), key=lambda v: v.y)
chin = min((v.co for v in body.data.vertices if abs(v.co.x) < 0.012 and 1.60 < v.co.z < 1.69), key=lambda v: v.y)
print("nose", nose, "fore", fore, "chin", chin)
rp = H.rp()
tz = H.math('MAXIMUM', H.blob(rp, (0, fore.y, fore.z), 0.045), H.blob(rp, (0, nose.y + 0.01, nose.z + 0.02), 0.03))
tz = H.math('MAXIMUM', tz, H.blob(rp, (0, chin.y, chin.z), 0.025))
nrough = H.ramp(H.noise(rp, 60, 3, 0.6).outputs['Fac'], [(0.3, (0.5, 0.5, 0.5, 1)), (0.7, (0.64, 0.64, 0.64, 1))])
rr = H.math('SUBTRACT', nrough.outputs['Color'], H.math('MULTIPLY', tz, 0.22))
for l in list(nt.links):
    if l.to_socket == pr.inputs['Roughness']: nt.links.remove(l)
H.L(rr, pr.inputs['Roughness'])
lidao = H.n('ShaderNodeAmbientOcclusion', inside=False, only_local=False, inputs={'Distance': 0.008})
lk = [l for l in nt.links if l.to_socket == pr.inputs['Base Color']][0]; src = lk.from_socket; nt.links.remove(lk)
c2 = H.mix(src, lin("#5e2b24"), H.maprange(lidao.outputs['AO'], 0.9, 0.35, 0, 0.55))
# soft fine stubble shadow instead of dots: replace the stubble mask contribution by darkening
low = H.math('MULTIPLY', H.maprange(H.sep(rp).outputs['Z'], 1.725, 1.655, 0, 1), H.maprange(H.sep(rp).outputs['Y'], -0.03, -0.13, 0, 1))
fine = H.maprange(H.noise(rp, 1800, 2, 0.6).outputs['Fac'], 0.3, 0.7, 0.55, 1.0)
c2 = H.mix(c2, lin("#3a3540"), H.math('MULTIPLY', H.math('MULTIPLY', low, fine), 0.32))
H.L(c2, pr.inputs['Base Color'])
# ---------------- EYES ----------------
ge = M("CAP_eye"); p, o = ge.princ(); oi = ge.objinfo()
tc = ge.n('ShaderNodeTexCoord'); loc = tc.outputs['Object']; sp = ge.sep(loc)
rad = ge.math('POWER', ge.math('ADD', ge.math('POWER', sp.outputs['X'], 2), ge.math('POWER', sp.outputs['Y'], 2)), 0.5)
ang = ge.math('ARCTAN2', sp.outputs['Y'], sp.outputs['X'])
front = ge.maprange(sp.outputs['Z'], 0.0, 0.004, 0, 1)
iris_m = ge.math('MULTIPLY', ge.maprange(rad, 0.0063, 0.0059, 0, 1), front); pup = ge.maprange(rad, 0.0027, 0.0022, 0, 1)
cmb = ge.n('ShaderNodeCombineXYZ'); ge.L(ge.math('MULTIPLY', ang, 5.0), cmb.inputs['X']); ge.L(ge.math('MULTIPLY', rad, 90.0), cmb.inputs['Y'])
fib = ge.n('ShaderNodeTexNoise', inputs={'Scale': 3.0, 'Detail': 5, 'Roughness': 0.65}); ge.L(cmb.outputs[0], fib.inputs['Vector'])
ir = ge.ramp(ge.maprange(rad, 0.0022, 0.0062, 0, 1), [(0, lin("#9b7a3c")), (0.35, lin("#5e8199")), (0.8, lin("#2f5673")), (1, lin("#16283a"))])
ic = ge.mix(ir.outputs['Color'], lin("#c9b27a"), ge.math('MULTIPLY', ge.maprange(fib.outputs['Fac'], 0.45, 0.75, 0, 1), 0.5))
ic = ge.mix(ic, lin("#0a1620"), ge.maprange(rad, 0.0054, 0.0062, 0, 0.85))                # limbal ring
sc = ge.mix(lin("#ece6e0"), lin("#c9806f"), ge.math('MULTIPLY', ge.maprange(ge.noise(loc, 300, 3, 0.7).outputs['Fac'], 0.55, 0.75, 0, 1), 0.4))
col = ge.mix(sc, ic, iris_m); col = ge.mix(col, (0, 0, 0), pup)
ge.L(col, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.14; p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.0; p.inputs['Specular IOR Level'].default_value = 0.6
tr = ge.n('ShaderNodeBsdfTransparent'); gl_ = ge.n('ShaderNodeBsdfGlossy', inputs={'Roughness': 0.0}); fr = ge.n('ShaderNodeFresnel', inputs={'IOR': 1.376})
mg = ge.n('ShaderNodeMixShader'); ge.L(fr.outputs[0], mg.inputs[0]); ge.L(tr.outputs[0], mg.inputs[1]); ge.L(gl_.outputs[0], mg.inputs[2])
se = ge.n('ShaderNodeMixShader'); ge.L(oi.outputs['Alpha'], se.inputs[0]); ge.L(p.outputs[0], se.inputs[1]); ge.L(mg.outputs[0], se.inputs[2])
for l in list(ge.nt.links):
    if l.to_node.type == 'OUTPUT_MATERIAL': ge.nt.links.remove(l)
ge.L(se.outputs[0], o.inputs[0])
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ("eye_" in ob.name or "cornea" in ob.name):
        ob.data.materials.clear(); ob.data.materials.append(ge.m)
# ---------------- hair setup: rest_position on the body, parent to rig (no bone) ----------------
ra = body.data.attributes.get("rest_position") or body.data.attributes.new("rest_position", 'FLOAT_VECTOR', 'POINT')
ra.data.foreach_set("vector", [c for v in body.data.vertices for c in v.co])
me = body.data; me.calc_loop_triangles()
verts = [v.co.copy() for v in me.vertices]; tris = [tuple(t.vertices) for t in me.loop_triangles]
bvh = BVHTree.FromPolygons(verts, tris)
uvl = me.uv_layers["UVMap"].data
def uv_at(loc, ti):
    t = me.loop_triangles[ti]; ws = poly_3d_calc([verts[i] for i in t.vertices], loc); ws = [w * 0.82 + 0.06 for w in ws]
    return sum((uvl[l].uv[0] * w for l, w in zip(t.loops, ws)), 0.0), sum((uvl[l].uv[1] * w for l, w in zip(t.loops, ws)), 0.0)
def curves_pts(cv):
    n = len(cv.curves); firsts = [c.first_point_index for c in cv.curves]; cnt = [c.points_length for c in cv.curves]; return n, firsts, cnt
def add_strands(cv, strands):   # strands = list of point lists
    cv.add_curves([len(s) for s in strands])
    n0 = len(cv.points) - sum(len(s) for s in strands); k = n0
    for s in strands:
        for q in s: cv.points[k].position = q; k += 1
# --- brows: denser (2 jittered clones per strand)
brows = D["GEO_captain_america_brows"]; cv = brows.data
n, f0, cnt = curves_pts(cv); P = [V(pt.position) for pt in cv.points]; R = [pt.radius for pt in cv.points]
extra = []
for i in range(n):
    pts = P[f0[i]:f0[i] + cnt[i]]
    for _ in range(2):
        j = V((random.uniform(-0.0012, 0.0012), 0, random.uniform(-0.0011, 0.0011))); sc_ = random.uniform(0.8, 1.15); tw = V((random.uniform(-0.0012, 0.0012), 0, random.uniform(-0.0012, 0.0012)))
        extra.append([pts[0] + j + (q - pts[0]) * sc_ + tw * (k / max(1, len(pts) - 1)) for k, q in enumerate(pts)])
add_strands(cv, extra)
rad_new = sum(R) / len(R)
for k in range(len(P), len(cv.points)): cv.points[k].radius = rad_new * 0.9
print("brows curves", len(cv.curves))
# --- stubble: shorter, finer
st = D["GEO_captain_america_stubble"]; cs = st.data; n, f0, cnt = curves_pts(cs)
for i in range(n):
    r0 = V(cs.points[f0[i]].position)
    for k in range(1, cnt[i]):
        q = V(cs.points[f0[i] + k].position); cs.points[f0[i] + k].position = r0 + (q - r0) * 0.55
for pt in cs.points: pt.radius *= 0.55
# --- temple hair fill
hair = D["GEO_captain_america_hair"]; ch = hair.data
hr = sum(pt.radius for pt in list(ch.points)[:2000]) / 2000
cand = [t for t in me.loop_triangles if 1.745 < (verts[t.vertices[0]].z) < 1.815 and 0.058 < abs(verts[t.vertices[0]].x) < 0.1 and -0.095 < verts[t.vertices[0]].y < 0.0 and abs(t.normal.x) > 0.35 and t.normal.x * verts[t.vertices[0]].x > 0]
print("temple tris", len(cand))
strands = []
for _ in range(2600):
    t = random.choice(cand); a, b, c = [verts[i] for i in t.vertices]; u, w = random.random(), random.random()
    if u + w > 1: u, w = 1 - u, 1 - w
    root = a + (b - a) * u + (c - a) * w; nrm = V(t.normal)
    back = V((0, 0.8, -0.35)).normalized(); d = (nrm * 0.45 + back).normalized(); L = random.uniform(0.012, 0.024)
    pts = []
    for k in range(5):
        s = k / 4; pts.append(root - nrm * 0.0006 + d * (L * s) + V((random.uniform(-1, 1), 0, random.uniform(-1, 1))) * 0.0007 * s + V((0, 0, -1)) * 0.004 * s * s)
    strands.append(pts)
add_strands(ch, strands)
for k in range(len(ch.points) - 5 * len(strands), len(ch.points)): ch.points[k].radius = hr
# --- surface UV attributes + parent to rig + deform modifier
p_ng = "/opt/blender/5.3/datafiles/assets/nodes/procedural_hair_node_assets.blend"
if "Attach Hair Curves to Surface" not in bpy.data.node_groups:
    with bpy.data.libraries.load(p_ng) as (s_, d_): d_.node_groups = ["Attach Hair Curves to Surface"]
ng = bpy.data.node_groups["Attach Hair Curves to Surface"]
ids = {i.name: i.identifier for i in ng.interface.items_tree if i.item_type == 'SOCKET' and i.in_out == 'INPUT'}
print("ng inputs", ids)
for i in ng.interface.items_tree:
    if i.item_type == "SOCKET" and i.name == "Surface Source": i.default_value = "Object"
for ob in (hair, brows, st):
    cvd = ob.data; n, f0, cnt = curves_pts(cvd)
    at = cvd.attributes.get("surface_uv_coordinate") or cvd.attributes.new("surface_uv_coordinate", 'FLOAT2', 'CURVE')
    uvs = []
    for i in range(n):
        r = V(cvd.points[f0[i]].position); h = bvh.find_nearest(r)
        uvs += list(uv_at(h[0], h[2]))
    at.data.foreach_set("vector", uvs)
    cvd.surface = body; cvd.surface_uv_map = "UVMap"
    mw = ob.matrix_world.copy(); ob.parent = rig; ob.parent_type = 'OBJECT'; ob.parent_bone = ""; ob.matrix_parent_inverse = rig.matrix_world.inverted(); ob.matrix_world = mw
    m = ob.modifiers.new("AttachToSurface", 'NODES'); m.node_group = ng
    I = m.properties.inputs
    def setv(name, val):
        try: getattr(I, ids[name]).value = val
        except Exception as ex: print("set fail", name, ex)
    setv('Surface Source', 'Object'); setv('Surface Object', body); setv('Use Existing Attachment', True); setv('Snap to Surface', True); setv('Resting Surface', False)
    try: getattr(I, ids['Surface UV Map']).attribute_name = "UVMap"
    except Exception as ex: print("uv fail", ex)
body.data.update()
kb = body.data.shape_keys.key_blocks
def evpts(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); return [V(p.position) for p in e.data.points]
bad = {n_: set() for n_ in ("hair", "brows", "stubble")}
basep = {n_: evpts(D["GEO_captain_america_" + n_]) for n_ in bad}
for key in [k.name for k in kb if k.name != "Basis"]:
    kb[key].value = 1.0; bpy.context.view_layer.update()
    for n_ in bad:
        ob = D["GEO_captain_america_" + n_]; a_ = evpts(ob); n, f0, cnt = curves_pts(ob.data)
        for i in range(n):
            if max((a_[f0[i] + k] - basep[n_][f0[i] + k]).length for k in range(cnt[i])) > 0.13: bad[n_].add(i)
    kb[key].value = 0.0
for n_, idx in bad.items():
    print("bad strands", n_, len(idx))
    if idx: D["GEO_captain_america_" + n_].data.remove_curves(indices=sorted(idx))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_w3.blend")
# ---- numeric follow test: smile at 1.0 should move stubble/brows points
dg = bpy.context.evaluated_depsgraph_get()
def snap_pts(ob):
    e = ob.evaluated_get(dg); return [tuple(p.position) for p in e.data.points][:4000]
base_p = {n: snap_pts(D["GEO_captain_america_" + n]) for n in ("brows", "stubble")}
kb = body.data.shape_keys.key_blocks
for key, nm in (("brow_up", "brows"), ("smile", "stubble"), ("jaw_open", "stubble")):
    kb[key].value = 1.0; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    a = snap_pts(D["GEO_captain_america_" + nm]); mv = max(((V(x) - V(y)).length for x, y in zip(a, base_p[nm])), default=0)
    print("FOLLOW", key, nm, "max move", round(mv, 4), "outliers>2cm", sum(1 for x, y in zip(a, base_p[nm]) if (V(x) - V(y)).length > 0.02)); kb[key].value = 0.0
