"""Stage 10 (cap_v09 -> cap_v10): fixes from review.
1 eyes: iris + pupil caps; 2 blink keys rebuilt as skin sheet closing over the eyeball; 3 mouth slit + jaw_open = 13 deg hinge rotation (+dark mouth cavity);
4 stubble: align to normal + numeric root-attachment test / prune; 6 emblem+buckle reweighted from feet to spine."""
import bpy, bmesh, math, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v09.blend")
D = bpy.data.objects; body = D["GEO_captain_america_body"]; rig = D["RIG_captain_america"]; me = body.data
def S(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
# ---------- 6. emblem / buckle reweight ----------
for nm, bone in (("emblem", "spine.03"), ("buckle", "spine.01")):
    for part in ("hex", "rim", "chevron"):
        o = D["GEO_captain_america_%s_%s" % (nm, part)]
        for g in list(o.vertex_groups): o.vertex_groups.remove(g)
        vg = o.vertex_groups.new(name=bone); vg.add([v.index for v in o.data.vertices], 1.0, 'REPLACE')
# ---------- 1. eyes: iris + pupil caps ----------
def cap_mesh(name, R, rad, rings=8, seg=32):
    m = bpy.data.meshes.new(name); bm = bmesh.new(); th_max = math.asin(rad / R)
    rows = [[bm.verts.new((0, 0, R))]]
    for r in range(1, rings + 1):
        th = th_max * r / rings
        rows.append([bm.verts.new((R * math.sin(th) * math.cos(2 * math.pi * k / seg), R * math.sin(th) * math.sin(2 * math.pi * k / seg), R * math.cos(th))) for k in range(seg)])
    for k in range(seg): bm.faces.new((rows[0][0], rows[1][k], rows[1][(k + 1) % seg]))
    for r in range(1, rings):
        for k in range(seg): bm.faces.new((rows[r][k], rows[r + 1][k], rows[r + 1][(k + 1) % seg], rows[r][(k + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mat_iris():
    m = bpy.data.materials.new("CAP_iris"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pr = nt.nodes.new('ShaderNodeBsdfPrincipled'); tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ'); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 0.0058; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.30, 0.55, 0.72, 1); e[1].position = 1.0; e[1].color = (0.01, 0.03, 0.05, 1)
    e.new(0.35).color = (0.12, 0.34, 0.52, 1); e.new(0.8).color = (0.06, 0.16, 0.26, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 3
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = 0.35
    L = nt.links.new
    L(tc.outputs['Object'], sp.inputs[0]); L(sp.outputs[0], cb.inputs[0]); L(sp.outputs[1], cb.inputs[1]); L(cb.outputs[0], ln.inputs[0]); L(ln.outputs['Value'], mr.inputs[0]); L(mr.outputs[0], cr.inputs[0])
    L(tc.outputs['Object'], nz.inputs['Vector'])
    L(cr.outputs[0], mx.inputs[6]); L(nz.outputs['Color'], mx.inputs[7]); L(mx.outputs[2], pr.inputs['Base Color'])
    pr.inputs['Roughness'].default_value = 0.25; L(pr.outputs[0], out.inputs[0]); return m
def mat_pupil():
    m = bpy.data.materials.new("CAP_pupil"); m.use_nodes = True; pr = m.node_tree.nodes['Principled BSDF']
    pr.inputs['Base Color'].default_value = (0.005, 0.005, 0.006, 1); pr.inputs['Roughness'].default_value = 0.15; return m
mi, mp = mat_iris(), mat_pupil()
cg = coll("GEO_captain_america") if bpy.data.collections.get("GEO_captain_america") else D["GEO_captain_america_eye_L"].users_collection[0]
for sf in ("L", "R"):
    eye = D["GEO_captain_america_eye_" + sf]; R = 0.0123
    for nm, rad, rr, mt in (("iris", 0.0056, R * 1.004, mi), ("pupil", 0.0024, R * 1.007, mp)):
        o = bpy.data.objects.new("GEO_captain_america_%s_%s" % (nm, sf), cap_mesh(nm + sf, rr, rad)); cg.objects.link(o)
        o.parent = eye; o.parent_type = 'OBJECT'; o.matrix_parent_inverse = Matrix.Identity(4); o.data.materials.append(mt)
# ---------- 3a. mouth slit ----------
mz = 1.6765
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
for hh in (0.0007, 0.0011, 0.0016, 0.0022, 0.003):
    sel = [f for f in bm.faces if f.calc_center_median().y < -0.158 and f.normal.y < -0.2 and abs(f.calc_center_median().x) < 0.026 and abs(f.calc_center_median().z - mz) < hh]
    zs = sorted({round(f.calc_center_median().z, 4) for f in sel})
    print("slit try", hh, len(sel), zs[:6])
    if len(sel) >= 10: break
bmesh.ops.delete(bm, geom=sel, context='FACES_ONLY')
loose = [e for e in bm.edges if not e.link_faces]; bmesh.ops.delete(bm, geom=loose, context='EDGES')
rim = [v.index for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
bm.to_mesh(me); bm.free(); me.update()
zm = sum(me.vertices[i].co.z for i in rim) / len(rim)
for kb_ in me.shape_keys.key_blocks:
    for i in rim:
        c = me.vertices[i].co
        if kb_.name == "Basis": continue
for i in rim:
    d_ = (me.vertices[i].co.z - zm) * -0.75; me.vertices[i].co.z += d_
    for kb_ in me.shape_keys.key_blocks: kb_.data[i].co.z += d_
print("rim verts", len(rim), "z", round(min(me.vertices[i].co.z for i in rim), 4), round(max(me.vertices[i].co.z for i in rim), 4))
# ---------- unique (non-overlapping) UV map for hair attachment ----------
uvm = me.uv_layers["UVMap"]; ua = me.uv_layers.new(name="UVAttach"); me.uv_layers.active = ua
bpy.context.view_layer.objects.active = body
for o_ in bpy.context.selected_objects: o_.select_set(False)
body.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003); bpy.ops.object.mode_set(mode='OBJECT')
me.uv_layers.active = uvm; uvm.active_render = True
me.calc_loop_triangles(); verts_r = [v.co.copy() for v in me.vertices]; tris_r = [tuple(t.vertices) for t in me.loop_triangles]; bvh_r = BVHTree.FromPolygons(verts_r, tris_r)
from mathutils.interpolate import poly_3d_calc
def uva_at(loc, ti):
    t = me.loop_triangles[ti]; ws = poly_3d_calc([verts_r[i] for i in t.vertices], loc); ws = [w * 0.82 + 0.06 for w in ws]; d_ = me.uv_layers["UVAttach"].data
    return (sum((d_[l].uv[0] * w for l, w in zip(t.loops, ws)), 0.0), sum((d_[l].uv[1] * w for l, w in zip(t.loops, ws)), 0.0))
for nm_ in ("stubble", "brows", "hair"):
    ob_ = D["GEO_captain_america_" + nm_]; cd_ = ob_.data; uvs_ = []
    for c_ in cd_.curves:
        r_ = V(cd_.points[c_.first_point_index].position); h_ = bvh_r.find_nearest(r_); uvs_ += list(uva_at(h_[0], h_[2]))
    cd_.attributes["surface_uv_coordinate"].data.foreach_set("vector", uvs_); cd_.surface_uv_map = "UVAttach"
    try: getattr(ob_.modifiers["AttachToSurface"].properties.inputs, "Input_2").attribute_name = "UVAttach"
    except Exception as ex: print("uvmap input fail", ex)
print("UVAttach done")
# ---------- 3b. jaw_open: 13 deg about the hinge ----------
kbs = me.shape_keys.key_blocks; kb0 = kbs["Basis"]; nV = len(me.vertices); H = V((0, -0.015, 1.705)); AJ = math.radians(13)
rimz = {i: (0.0 if me.vertices[i].co.z > mz else 1.0) for i in rim}
def jaw_w(i):
    if i in rimz: return rimz[i]
    c = kb0.data[i].co; wd = 0.0005 + 0.016 * S(0.02, 0.05, abs(c.x))
    return S(1.598, 1.652, c.z) * (1 - S(mz - wd, mz + wd, c.z)) * S(-0.01, -0.07, c.y)
def rot_x(c, a):
    d = c - H; return H + V((d.x, d.y * math.cos(a) - d.z * math.sin(a), d.y * math.sin(a) + d.z * math.cos(a)))
kj = kbs["jaw_open"]; Wj = [jaw_w(i) for i in range(nV)]
for i in range(nV): kj.data[i].co = rot_x(kb0.data[i].co, AJ * Wj[i])
chin = min(range(nV), key=lambda i: (kb0.data[i].co - V((0, -0.1786, 1.6673))).length)
print("jaw chin move", [round(x, 4) for x in (kj.data[chin].co - kb0.data[chin].co)], "moved verts", sum(1 for w in Wj if w > 0.01))
# driver sign/scale (verify with lower teeth)
fc = [d for d in rig.animation_data.drivers if d.data_path == 'pose.bones["jaw"].rotation_euler'][0]; idx = fc.array_index
pj = rig.pose.bones["jaw"]; tl = D["GEO_captain_america_teeth_lower"]
def tz():
    bpy.context.view_layer.update(); e = tl.evaluated_get(bpy.context.evaluated_depsgraph_get()); return sum((tl.matrix_world @ v.co).z for v in e.data.vertices) / len(e.data.vertices)
fc.mute = True; z0 = tz(); pj.rotation_euler[idx] = 0.2; z1 = tz(); pj.rotation_euler[idx] = 0.0; fc.mute = False
sg = 1.0 if z1 < z0 else -1.0
fc.driver.expression = "%s0.2269*v" % ("" if sg > 0 else "-"); print("jaw driver idx", idx, "sign", sg, "teeth dz", round(z1 - z0, 4))
# ---------- 2. blink keys ----------
for sf, kn in (("L", "blink_L"), ("R", "blink_R")):
    e = D["GEO_captain_america_eye_" + sf]; c = e.matrix_world.translation; R = 0.0123; kk = kbs[kn]; zc = -0.0035; n = 0; RO = 0.025
    for i in range(nV):
        p = kb0.data[i].co; dx, dz = p.x - c.x, p.z - c.z; r = math.hypot(dx, dz)
        if r >= RO or p.y > c.y + 0.012: kk.data[i].co = p; continue
        s = S(0.0125, RO, r); dz2 = zc + (dz - zc) * s; q = V(p); q.z = c.z + dz2; r2 = math.hypot(dx, dz2)
        if r2 < R + 0.0008:
            fy = c.y - math.sqrt(max(0.0, (R + 0.0008) ** 2 - r2 * r2))
            q.y = min(q.y, fy) if s < 1 else q.y
        kk.data[i].co = q; n += 1
    print("blink", kn, "verts", n)
# ---------- mouth cavity ----------
cav_me = bpy.data.meshes.new("mouth_cavity"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0); bm.to_mesh(cav_me); bm.free()
cav = bpy.data.objects.new("GEO_captain_america_mouth_cavity", cav_me); cg.objects.link(cav)
cm = bpy.data.materials.new("CAP_mouth"); cm.use_nodes = True; pr = cm.node_tree.nodes['Principled BSDF']; pr.inputs['Base Color'].default_value = (0.09, 0.015, 0.02, 1); pr.inputs['Roughness'].default_value = 0.5
cav_me.materials.append(cm)
tu = D["GEO_captain_america_teeth_upper"]; cav.parent = rig; cav.parent_type = 'BONE'; cav.parent_bone = tu.parent_bone; cav.matrix_parent_inverse = tu.matrix_parent_inverse.copy()
def wb(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]; return min(p.y for p in pts), max(p.y for p in pts)
ty = max(wb(tu)[1], wb(D["GEO_captain_america_teeth_lower"])[1], wb(D["GEO_captain_america_tongue"])[1]); print("teeth/tongue y max", round(ty, 4))
for p_ in cav_me.polygons: p_.use_smooth = True
cav.matrix_basis = Matrix.Translation((0, ty + 0.003 + 0.034, 1.662)) @ Matrix.Diagonal((0.031, 0.034, 0.034, 1.0))
bpy.context.view_layer.update(); print("cavity world", [round(x, 3) for x in cav.matrix_world.translation], "teeth_upper world", [round(x, 3) for x in tu.matrix_world.translation])
for o in (cav,): o.visible_shadow = False
# ---------- 4. stubble ----------
dg0 = lambda: bpy.context.evaluated_depsgraph_get()
def pose_set(turn, jaw, smile):
    for b in ("head", "neck"):
        if b in rig.pose.bones: rig.pose.bones[b].rotation_mode = 'XYZ'; rig.pose.bones[b].rotation_euler = (0.25 * turn, 0.7 * turn, 0.15 * turn)
    kbs["jaw_open"].value = jaw; kbs["smile"].value = smile; bpy.context.view_layer.update()
def stub_err(ob, tag):
    e_b = body.evaluated_get(dg0()); mb = e_b.to_mesh(); vv = [body.matrix_world @ v.co for v in mb.vertices]; tris = [tuple(t.vertices) for t in mb.loop_triangles]
    bvh = BVHTree.FromPolygons(vv, tris); e_b.to_mesh_clear()
    e = ob.evaluated_get(dg0()); cd = e.data; pts = [ob.matrix_world @ V(p.position) for p in cd.points]
    errs = []; tips = []; i0 = 0
    for c in cd.curves:
        n_ = c.points_length; root = pts[c.first_point_index]; h = bvh.find_nearest(root); errs.append(h[3]); tips.append((pts[c.first_point_index + n_ - 1] - root).length)
    print("STUB", tag, ob.name[-8:], "n", len(errs), "root>1mm", sum(1 for x in errs if x > 0.001), "max root", round(max(errs), 4), "max len", round(max(tips), 4))
    return errs
st = D["GEO_captain_america_stubble"]; I = st.modifiers["AttachToSurface"].properties.inputs
for al in (False, True):
    I.Input_7.value = al; pose_set(1.0, 1.0, 1.0); stub_err(st, "turn+jaw align=%s" % al); pose_set(0, 0, 0); stub_err(st, "rest align=%s" % al)
I.Input_7.value = True
tot = 0
for it in range(4):
    bad = set()
    for pz in ((1.0, 1.0, 1.0), (0, 0, 0), (1.0, 0.0, 0.0), (-1.0, 1.0, 0.0)):
        pose_set(*pz); bad |= set(i for i, x in enumerate(stub_err(st, "prune%d" % it)) if x > 0.0012)
    pose_set(0, 0, 0)
    if not bad: break
    st.data.remove_curves(indices=sorted(bad)); tot += len(bad)
bad = range(tot)
print("stubble pruned", len(bad)); pose_set(1.0, 1.0, 1.0); stub_err(st, "after prune turn+jaw"); pose_set(0, 0, 0)
for ob in (D["GEO_captain_america_brows"], D["GEO_captain_america_hair"]):
    bd = set(); pose_set(1.0, 1.0, 0); bd |= set(i for i, x in enumerate(stub_err(ob, "check")) if x > 0.002); pose_set(0, 0, 0); bd |= set(i for i, x in enumerate(stub_err(ob, "check0")) if x > 0.002)
    if bd: ob.data.remove_curves(indices=sorted(bd))
    print("pruned", ob.name[-6:], len(bd)); pose_set(1.0, 1.0, 0); stub_err(ob, "final"); pose_set(0, 0, 0)
# ---------- 5. fingers: replace the fused glove fingers by separate tapered digit tubes + knuckle plates ----------
import re, statistics
from capgeo import box
gl = D["GEO_captain_america_gloves"]; gm = gl.data
bmg = bmesh.new(); bmg.from_mesh(gm); bmg.verts.ensure_lookup_table(); dl = bmg.verts.layers.deform.verify()
gi = {g.name: g.index for g in gl.vertex_groups}; gn = {v: k for k, v in gi.items()}
rpl = bmg.verts.layers.float_vector.get("rest_position")
pat = re.compile(r"^(index|middle|ring|pinky|thumb)\.0([123])\.[LR]$")
def bseg(n): b = rig.data.bones[n]; return V(b.head_local), V(b.tail_local)
def fsum(v): return sum(w for g, w in v[dl].items() if pat.match(gn.get(g, "")))
fs_ = {v.index: fsum(v) for v in bmg.verts}
meas = {}
for sfx in (".L", ".R"):
    for f in ("index", "middle", "ring", "pinky", "thumb"):
        segs = [bseg("%s.0%d%s" % (f, k, sfx)) for k in (1, 2, 3)]; rk = []
        for k in range(3):
            a_, b_ = segs[k]; ab = b_ - a_; gid = gi["%s.0%d%s" % (f, k + 1, sfx)]; ds = []
            for v in bmg.verts:
                if v[dl].get(gid, 0) < 0.6: continue
                t = (v.co - a_).dot(ab) / ab.length_squared
                if 0.15 < t < 0.85: ds.append((v.co - (a_ + ab * t)).length)
            rk.append(((0.0075, 0.0071, 0.0064) if f in ('index', 'middle') else (0.0069, 0.0065, 0.0058) if f == 'ring' else (0.0062, 0.0058, 0.0052) if f == 'pinky' else (0.0090, 0.0084, 0.0074))[k])
        a3, b3 = segs[2]; ab = b3 - a3; gid = gi["%s.03%s" % (f, sfx)]
        tm = max([(v.co - a3).dot(ab) / ab.length_squared for v in bmg.verts if v[dl].get(gid, 0) > 0.3] or [1.2])
        meas[f + sfx] = (segs, rk, min(0.9, max(0.15, tm - 1.0)) * ab.length)
        print("finger", f + sfx, "radii", [round(x, 4) for x in rk], "tip ext", round(meas[f + sfx][2], 4))
# delete fused glove fingers
zk = {sf_: min(bseg("%s.01%s" % (f_, sf_))[0].z for f_ in ("index", "middle", "ring", "pinky")) for sf_ in (".L", ".R")}
ncol = 0
for v in list(bmg.verts):   # thumb: collapse into the thumb tube
    fw = {gn[g]: w for g, w in v[dl].items() if pat.match(gn.get(g, "")) and gn[g].startswith("thumb")}
    if not fw: continue
    nmx = max(fw, key=fw.get); c = S(0.6, 0.92, sum(fw.values())) * S(0.929, 0.92, v.co.z)
    if c <= 0: continue
    a_, b_ = bseg(nmx); ab = b_ - a_; t = max(0.0, min(1.0, (v.co - a_).dot(ab) / ab.length_squared)); cpt = a_ + ab * t
    v.co = cpt + (v.co - cpt) * (1 - 0.8 * c); ncol += 1
def isdead(fc):
    sf_ = ".L" if fc.calc_center_median().x > 0 else ".R"
    return any(fs_[v.index] > 0.15 and not all(gn.get(g, "").startswith("thumb") for g, w in v[dl].items() if pat.match(gn.get(g, ""))) and v.co.z < zk[sf_] - 0.001 for v in fc.verts)
dead = [fc for fc in bmg.faces if isdead(fc)]
bmesh.ops.delete(bmg, geom=dead, context='FACES'); bmesh.ops.delete(bmg, geom=[v for v in bmg.verts if not v.link_faces], context='VERTS')
bmg.edges.ensure_lookup_table(); be_ = [e for e in bmg.edges if e.is_boundary and e.verts[0].co.z < 0.9 and e.verts[1].co.z < 0.9]
r_ = bmesh.ops.triangle_fill(bmg, edges=be_, use_beauty=True); 
for fc in r_["geom"]:
    if isinstance(fc, bmesh.types.BMFace): fc.material_index = 0; fc.smooth = False
bmg.verts.ensure_lookup_table(); print("collapsed thumb verts", ncol, "deleted faces", len(dead), "boundary edges filled", len(be_))
Yv = V((0, 1, 0)); NS = 12
def newv(co, wts):
    v = bmg.verts.new(co)
    if rpl: v[rpl] = co
    for n_, w_ in wts.items(): v[dl][gi[n_]] = w_
    return v
def wts_at(q, segs, names):
    d = [(_seg_d(q, a_, b_)) for a_, b_ in segs]; dm = min(d); w = [max(0.0, 1 - (x - dm) / 0.006) ** 2 for x in d]; sm_ = sum(w)
    return {names[i]: w[i] / sm_ for i in range(3) if w[i] / sm_ > 0.02}
def _seg_d(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + ab * t)).length
for sfx in (".L", ".R"):
    sgn = 1 if sfx == ".L" else -1; dd = V((sgn, 0, 0))
    for f in ("index", "middle", "ring", "pinky", "thumb"):
        segs, rk, ext = meas[f + sfx]; names = ["%s.0%d%s" % (f, k, sfx) for k in (1, 2, 3)]
        rl = []   # (centre, dir, radius)
        d0 = (segs[0][1] - segs[0][0]).normalized(); rl.append((segs[0][0] - d0 * 0.004, d0, rk[0] * 0.95))
        for k in range(3):
            a_, b_ = segs[k]; dk = (b_ - a_).normalized(); r1_ = rk[k]; r2_ = rk[k + 1] if k < 2 else rk[2] * 0.86
            for t in ((0.0, 0.33, 0.66, 1.0) if k == 0 else (0.33, 0.66, 1.0)):
                if k == 0 and t == 0.0: continue
                rl.append((a_ + (b_ - a_) * t, dk, (r1_ + (r2_ - r1_) * t) * (0.90 + 0.14 * (2 * t - 1) ** 2)))
        d3 = (segs[2][1] - segs[2][0]).normalized(); rt = rk[2] * 0.86
        for dfac, rf in ((0.3, 0.92), (0.65, 0.78), (0.9, 0.5)): rl.append((segs[2][1] + d3 * ext * dfac, d3, rt * rf))
        rings = []
        for q, dv, r in rl:
            e1 = (Yv - dv * Yv.dot(dv)).normalized(); e2 = dv.cross(e1)
            if e2.dot(dd) < 0: e2 = -e2
            w_ = wts_at(q, segs, names); rings.append([newv(q + e1 * (r * math.cos(2 * math.pi * k / NS)) + e2 * (r * 0.92 * math.sin(2 * math.pi * k / NS)), w_) for k in range(NS)])
        apex = newv(segs[2][1] + d3 * ext * 1.0, {names[2]: 1.0}); base = newv(rl[0][0], {names[0]: 1.0})
        fl = []
        for r_i in range(len(rings) - 1):
            for k in range(NS): fl.append(bmg.faces.new((rings[r_i][k], rings[r_i][(k + 1) % NS], rings[r_i + 1][(k + 1) % NS], rings[r_i + 1][k])))
        for k in range(NS): fl.append(bmg.faces.new((rings[-1][k], rings[-1][(k + 1) % NS], apex))); fl.append(bmg.faces.new((rings[0][(k + 1) % NS], rings[0][k], base)))
        bmesh.ops.recalc_face_normals(bmg, faces=fl)
        for fc in fl: fc.smooth = True; fc.material_index = 0
        if f != "thumb":
            for k, (lf, wf) in ((0, (0.40, 0.80)), (1, (0.30, 0.72))):
                a_, b_ = segs[k]; dk = (b_ - a_).normalized(); L = (b_ - a_).length; e1 = (Yv - dk * Yv.dot(dk)).normalized()
                c = a_ + (b_ - a_) * 0.5 + dd * (rk[k] * 0.9 + 0.0012)
                n0 = len(bmg.verts); vs_ = box(bmg, c, dk * (L * lf), e1 * (rk[k] * wf), dd * 0.0016, 2)
                for v in vs_:
                    v[dl][gi[names[k]]] = 1.0
                    if rpl: v[rpl] = v.co
bmg.to_mesh(gm); bmg.free(); gm.update()
for p_ in gm.polygons:
    pass
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v10.blend")
print("TRIS", tri_count([o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]))
