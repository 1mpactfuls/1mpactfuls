"""Stage 6 (cap_v05 -> cap_v06): triangle budget, full armature RIG_captain_america, skinning, IK controls, face shape keys.
blender -b --factory-startup --python build_06_rig.py"""
import bpy, bmesh, math, sys, time
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
V = Vector
T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v05.blend")
CH = bpy.data.collections["CH_captain_america"]
body = bpy.data.objects["GEO_captain_america_body"]
meshes = [o for o in CH.all_objects if o.type == 'MESH']
def tris(o): return tri_count([o])

# ---------------------------------------------------------------- 1. triangle budget (decimate hidden / dense layers)
def decimate(o, ratio, vg=None):
    activate(o)
    m = o.modifiers.new("Dec", "DECIMATE"); m.decimate_type = 'COLLAPSE'; m.ratio = ratio; m.use_collapse_triangulate = False
    if vg: m.vertex_group = vg; m.vertex_group_factor = 1.0; m.invert_vertex_group = True
    bpy.ops.object.modifier_apply(modifier=m.name)
# body: protect head/neck (z>1.53) and the hands (gloves are thin) by vertex group; the rest is hidden under the costume
vg = body.vertex_groups.new(name="keep")
keep = [v.index for v in body.data.vertices if v.co.z > 1.53 or (abs(v.co.x) > 0.40 and v.co.z < 0.99)]
vg.add(keep, 1.0, 'REPLACE')
b0 = tris(body); decimate(body, 0.65, "keep"); [body.vertex_groups.remove(g) for g in list(body.vertex_groups)]
print("body tris", b0, "->", tris(body))
for nm, r in (("boots", 0.5), ("suit", 0.62), ("gloves", 0.6)):
    o = bpy.data.objects["GEO_captain_america_" + nm]; t0 = tris(o); decimate(o, r); print(nm, t0, "->", tris(o))
gl = bpy.data.objects["GEO_captain_america_gloves"]   # thicken gloves slightly so fingers never show through when curled
gb = bmesh.new(); gb.from_mesh(gl.data); gb.normal_update()
for v in gb.verts: v.co += v.normal*0.0013
gb.to_mesh(gl.data); gb.free()
for o in meshes:   # decimate drops custom attributes: restore rest-position attribute everywhere
    if o.type == 'MESH':
        at = o.data.attributes.get("rp") or o.data.attributes.new("rp", 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set("vector", [c for v in o.data.vertices for c in v.co])
        o.data.shade_smooth()

# ---------------------------------------------------------------- 2. armature
vs = [v.co.copy() for v in body.data.vertices]
hv = [v for v in vs if v.x > 0.43 and 0.79 < v.z < 0.87]
ymin = min(v.y for v in hv); ymax = max(v.y for v in hv); xc = sum(v.x for v in hv)/len(hv)
zt = min(v.z for v in vs if v.x > 0.43 and v.z > 0.6)
print("hand ymin/ymax/xc/zt", round(ymin, 3), round(ymax, 3), round(xc, 3), round(zt, 3))
rigd = bpy.data.armatures.new("RIG_captain_america_data")
rig = bpy.data.objects.new("RIG_captain_america", rigd); CH.objects.link(rig)
rig.show_in_front = True
activate(rig); bpy.ops.object.mode_set(mode='EDIT')
EB = rigd.edit_bones
BONES = {}
def bone(name, head, tail, parent=None, deform=True, roll=0.0):
    b = EB.new(name); b.head = V(head); b.tail = V(tail); b.roll = roll
    if parent: b.parent = EB[parent]
    b.use_deform = deform; BONES[name] = (V(head), V(tail), parent, deform)
    return b
def both(name, head, tail, parent, deform=True):
    for sg, sf in ((1, ".L"), (-1, ".R")):
        par = (parent[:-1] + sf) if (parent and parent.endswith("*")) else parent
        bone(name + sf, (head[0]*sg, head[1], head[2]), (tail[0]*sg, tail[1], tail[2]), par, deform)
bone("root", (0, 0.02, 0), (0, 0.02, 0.16), None, False)
bone("hips", (0, 0, 0.93), (0, 0, 1.02), "root")
bone("spine.01", (0, 0, 1.02), (0, 0, 1.15), "hips")
bone("spine.02", (0, 0, 1.15), (0, 0, 1.29), "spine.01")
bone("spine.03", (0, 0, 1.29), (0, 0, 1.50), "spine.02")
bone("neck", (0, 0, 1.50), (0, -0.004, 1.65), "spine.03")
bone("head", (0, -0.004, 1.65), (0, -0.004, 1.88), "neck")
bone("jaw", (0, -0.015, 1.705), (0, -0.10, 1.595), "head", False)
both("eye", (0.0366, -0.1255, 1.752), (0.0366, -0.16, 1.752), "head", False)
both("clavicle", (0.03, -0.015, 1.52), (0.20, 0.0, 1.50), "spine.03")
E_ = V((0.335, -0.005, 1.20)); W_ = V((0.418, -0.095, 0.965)); S_ = V((0.20, 0.0, 1.47))
both("upperarm", S_, E_, "clavicle*")
both("forearm", E_, W_, "upperarm*")
palm_end = V((xc, (ymin+ymax)/2 - 0.005, 0.862))
both("hand", W_, palm_end, "forearm*")
seg = (0.862 - zt)/3.0
fy = {"index": ymin + 0.05, "middle": ymin + 0.07 + (ymax-ymin-0.095)/3, "ring": ymin + 0.07 + 2*(ymax-ymin-0.095)/3, "pinky": ymax - 0.018}
flen = {"index": 0.97, "middle": 1.0, "ring": 0.94, "pinky": 0.80}
for fn in ("index", "middle", "ring", "pinky"):
    for k in range(3):
        z0 = 0.862 - seg*flen[fn]*k; z1 = 0.862 - seg*flen[fn]*(k+1)
        both("%s.%02d" % (fn, k+1), (xc, fy[fn], z0), (xc, fy[fn], z1), ("hand*" if k == 0 else "%s.%02d*" % (fn, k)))
ty = ymin + 0.012
tz = [0.93, 0.895, 0.862, 0.832]
for k in range(3):
    both("thumb.%02d" % (k+1), (xc-0.004, ty, tz[k]), (xc-0.004, ty-0.004, tz[k+1]), ("hand*" if k == 0 else "thumb.%02d*" % k))
dirv = (W_ - E_).normalized()
both("prop", E_.lerp(W_, 0.5), E_.lerp(W_, 0.5) + dirv*0.14, "forearm*", False)
both("thigh", (0.10, 0.0, 0.93), (0.148, -0.01, 0.50), "hips")
both("shin", (0.148, -0.01, 0.50), (0.165, 0.035, 0.095), "thigh*")
both("foot", (0.165, 0.035, 0.095), (0.165, -0.06, 0.03), "shin*")
both("toe", (0.165, -0.06, 0.03), (0.165, -0.15, 0.025), "foot*")
both("hand_ik", W_, W_ + V((0, -0.08, 0)), "root", False)
both("foot_ik", (0.165, 0.035, 0.095), (0.165, -0.06, 0.03), "root", False)
both("elbow_pole", (0.42, 0.50, 1.20), (0.42, 0.50, 1.28), "root", False)
both("knee_pole", (0.15, -0.65, 0.50), (0.15, -0.65, 0.58), "root", False)
# connect where tail == parent tail
for n, (h, t, par, d) in BONES.items():
    if par and (EB[par].tail - EB[n].head).length < 1e-6 and not n.startswith(("hand_ik", "foot_ik", "eye", "prop")) and not n.startswith("clavicle"):
        EB[n].use_connect = True
bpy.ops.object.mode_set(mode='OBJECT')
print("bones", len(rigd.bones), "deform", sum(1 for b in rigd.bones if b.use_deform))

# ---------------------------------------------------------------- 3. skin the body (custom distance weights + smoothing; heat weighting failed on this mesh)
rigd.bones["jaw"].use_deform = False
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_NAME')
def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab)/max(ab.length_squared, 1e-12))); return (p - (a + ab*t)).length
def get_w(v):
    return {body.vertex_groups[g.group].name: g.weight for g in v.groups}
def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x-a)/(b-a))); return t*t*(3-2*t)
def set_w(v, wd):
    for g in list(v.groups): body.vertex_groups[g.group].remove([v.index])
    top = sorted(((k, x) for k, x in wd.items() if x > 0.004), key=lambda kv: -kv[1])[:4]; tt = sum(x for _, x in top) or 1.0
    for k, x in top: body.vertex_groups[k].add([v.index], x/tt, 'REPLACE')
FINGERS = ("index", "middle", "ring", "pinky", "thumb")
def tau_of(n):
    b = n.split(".")[0]
    return {"hips": 0.05, "spine": 0.05, "neck": 0.04, "clavicle": 0.03, "upperarm": 0.035, "thigh": 0.04, "forearm": 0.03, "shin": 0.03, "hand": 0.02, "foot": 0.02, "toe": 0.02}.get(b, 0.03)
cands = [n for n, (h, t, par, d) in BONES.items() if d and n != "jaw" and n != "head" and n.split(".")[0] not in FINGERS]
W = []
for v in body.data.vertices:
    p = v.co; ds = {}
    for n in cands:
        if n.endswith(".L") and p.x < -0.03: continue
        if n.endswith(".R") and p.x > 0.03: continue
        ds[n] = seg_dist(p, BONES[n][0], BONES[n][1])
    dmin = min(ds.values()); wd = {n: math.exp(-(d-dmin)/tau_of(n)) for n, d in ds.items()}
    sm = sum(wd.values()); wd = {n: x/sm for n, x in wd.items() if x/sm > 0.01}
    if abs(p.x) < 0.13 and p.z > 1.58:
        hw = smoothstep(1.62, 1.70, p.z)
        wd = {n: x*(1-hw) for n, x in wd.items()}; wd["head"] = hw
    W.append(wd)
_i = min(range(len(body.data.vertices)), key=lambda i: (body.data.vertices[i].co - V((0.12, 0, 0.7))).length)
print("DBG pre-smooth", body.data.vertices[_i].co, {k: round(x, 2) for k, x in W[_i].items()})
bmn = bmesh.new(); bmn.from_mesh(body.data); bmn.verts.ensure_lookup_table()
nbr = [[e.other_vert(v).index for e in v.link_edges] for v in bmn.verts]; bmn.free()
for it in range(6):
    W2 = []
    for i, wd in enumerate(W):
        acc = {k: x*0.5 for k, x in wd.items()}
        if nbr[i]:
            f = 0.5/len(nbr[i])
            for j in nbr[i]:
                for k, x in W[j].items(): acc[k] = acc.get(k, 0) + x*f
        W2.append(acc)
    W = W2
print('DBG post-smooth', {k: round(x, 2) for k, x in W[_i].items()})
for v in body.data.vertices: set_w(v, W[v.index])
print('DBG after set', get_w(body.data.vertices[_i]))
rigd.bones["jaw"].use_deform = True
cnt = {}
for v in body.data.vertices:
    for g in v.groups:
        if g.weight > 0.1: cnt[body.vertex_groups[g.group].name] = cnt.get(body.vertex_groups[g.group].name, 0) + 1
print("bones without weights (before hands):", [b.name for b in rigd.bones if b.use_deform and cnt.get(b.name, 0) == 0 and b.name != "jaw"])
# hand region: explicit distance-based finger weights, blended into the forearm automatic weights
for sg, sf in ((1, ".L"), (-1, ".R")):
    hb = ["hand" + sf] + ["%s.%02d%s" % (f, k, sf) for f in ("index", "middle", "ring", "pinky", "thumb") for k in (1, 2, 3)]
    for v in body.data.vertices:
        p = v.co
        if p.x*sg < 0.40 or p.z > 0.99: continue
        ds = {}
        for bn in hb:
            hh = BONES[bn][0]; tt_ = BONES[bn][1]
            ds[bn] = seg_dist(p, hh, tt_)
        dmin = min(ds.values())
        wd = {k: math.exp(-(d-dmin)/0.0045) for k, d in ds.items()}
        s_ = sum(wd.values()); wd = {k: x/s_ for k, x in wd.items()}
        tb = smoothstep(0.90, 0.975, p.z)      # 0 = hand weights, 1 = existing (forearm) weights
        old = get_w(v); new = {}
        for k, x in wd.items(): new[k] = new.get(k, 0) + x*(1-tb)
        for k, x in old.items(): new[k] = new.get(k, 0) + x*tb
        set_w(v, new)
# head: no jaw skin weights (jaw opening is carried by shape key jaw_open; the bone drives teeth/tongue)
# ---------------------------------------------------------------- 4. costume skinning (transfer from body)
bm_b = bmesh.new(); bm_b.from_mesh(body.data); bm_b.faces.ensure_lookup_table(); bm_b.verts.ensure_lookup_table()
tree = BVHTree.FromBMesh(bm_b)
bw = [get_w(v) for v in body.data.vertices]
def transfer(o, rigid=False):
    me = o.data; acc = {}
    per = []
    for v in me.vertices:
        loc, n, fi, d = tree.find_nearest(v.co)
        f = bm_b.faces[fi]; ws = {}; tw = 0.0
        for fv in f.verts:
            iw = 1.0/((fv.co - loc).length + 1e-4)
            tw += iw
            for k, x in bw[fv.index].items(): ws[k] = ws.get(k, 0) + x*iw
        ws = {k: x/tw for k, x in ws.items()}; per.append(ws)
        for k, x in ws.items(): acc[k] = acc.get(k, 0) + x
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    if rigid:
        accr = {kk: x for kk, x in acc.items() if (not re.match(r"^GEO_captain_america_(pec|abs|flank|spine)", o.name) and not re.match(r"^(pec|abs\d|flank|spine\d)", o.name)) or kk.startswith(("spine", "hips", "neck"))}
        k = max(accr or acc, key=(accr or acc).get)
        o.vertex_groups.new(name=k).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
        return k
    for i, ws in enumerate(per):
        top = sorted(ws.items(), key=lambda kv: -kv[1])[:4]; tt = sum(x for _, x in top) or 1.0
        for k, x in top:
            if x/tt > 0.01: (o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([i], x/tt, 'REPLACE')
    return None
RIGID_KEYS = ("pouch", "buckle", "emblem", "earpiece", "boom")
import re
PLATE_RE = re.compile(r"^(pec|clav|abs\d|flank|scap|lame\d|brace\d|shin\d|knee|spine\d)_?[LR]?$")
report = []
skip_names = ("eye_", "cornea", "teeth", "tongue", "shield", "stitch_unused")
for o in [m for m in CH.all_objects if m.type == 'MESH' and m != body]:
    if any(s in o.name for s in skip_names): continue
    rigid = (bool(PLATE_RE.match(o.name)) and not re.match(r"^(flank|scap|clav|lame\d|knee)", o.name)) or any(k in o.name for k in RIGID_KEYS)
    k = transfer(o, rigid)
    if rigid: report.append((o.name, k))
    o.parent = rig; o.matrix_parent_inverse = Matrix.Identity(4)
    md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig
print("rigid plate bones:", report[:50])
# the body: armature modifier already added by parent_set
# ---------------------------------------------------------------- 5. rigid attachments (bone parenting)
def bone_parent(o, bname):
    mw = o.matrix_world.copy(); basis = o.matrix_basis.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bname; o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    P = o.matrix_world @ basis.inverted()
    o.matrix_parent_inverse = P.inverted() @ mw @ basis.inverted()
    bpy.context.view_layer.update()
for n, bn in (("eye_L", "eye.L"), ("eye_R", "eye.R"), ("hair", "head"), ("brows", "head"), ("stubble", "head"),
              ("teeth_upper", "head"), ("teeth_lower", "jaw"), ("tongue", "jaw"), ("shield", "prop.L")):
    o = bpy.data.objects["GEO_captain_america_" + n]
    bone_parent(o, bn)
# cornea stays parented to its eye object
# ---------------------------------------------------------------- 6. face shape keys on the body
body.shape_key_add(name="Basis")
Le = V((0.0366, -0.1255, 1.752)); Re = V((-0.0366, -0.1255, 1.752)); mz = 1.6765
hinge = V((0, -0.015, 1.705))
def key(name, fn):
    k = body.shape_key_add(name=name, from_mix=False)
    for i, v in enumerate(body.data.vertices):
        d = fn(v.co.copy())
        if d: k.data[i].co = v.co + d
    k.value = 0.0
    return k
def ss(a, b, x): return smoothstep(a, b, x)
def blink(c):
    def f(p):
        dx, dz = p.x - c.x, p.z - c.z; r = math.hypot(dx, dz)
        if p.y > -0.10 or r > 0.034: return None
        w = ss(0.034, 0.012, r)
        if dz > -0.001: return V((0, -0.0015*w, -0.0118*w*(1 if dz < 0.02 else 0.6)))
        return V((0, 0, 0.0035*w))
    return f
key("blink_L", blink(Le)); key("blink_R", blink(Re))
def brow(sign):
    def f(p):
        if p.y > -0.09: return None
        ax = abs(p.x)
        dz = p.z - 1.752
        w = ss(0.008, 0.018, dz) * ss(0.060, 0.046, dz) * ss(0.012, 0.022, ax) * ss(0.085, 0.07, ax)
        return V((0, -0.002*w*sign, -0.0075*w*sign*1.0)) if w > 0 else None
    return f
key("brow_down", brow(1)); key("brow_up", brow(-1))
def jaw_open(p):
    w = ss(1.715, 1.665, p.z) * ss(-0.02, -0.07, p.y) * ss(1.53, 1.575, p.z)
    if w <= 0: return None
    a = 0.30*w; q = p - hinge
    y2 = q.y*math.cos(a) - q.z*math.sin(a); z2 = q.y*math.sin(a) + q.z*math.cos(a)
    return V((0, y2 - q.y, z2 - q.z))
key("jaw_open", jaw_open)
def smile(p):
    out = V((0, 0, 0)); ok = False
    for sx in (1, -1):
        c = V((0.027*sx, -0.147, mz)); d = (p - c).length
        if d < 0.032 and p.y < -0.10:
            w = ss(0.032, 0.006, d); out += V((0.005*sx*w, -0.001*w, 0.0065*w)); ok = True
        c2 = V((0.06*sx, -0.13, mz + 0.02)); d2 = (p - c2).length
        if d2 < 0.035 and p.y < -0.09:
            w = ss(0.035, 0.01, d2); out += V((0.002*sx*w, -0.002*w, 0.004*w)); ok = True
    return out if ok else None
key("smile", smile)
def grit(p):
    c = V((0, -0.150, mz)); d = (p - c).length
    if d > 0.05 or p.y > -0.10: return None
    w = ss(0.05, 0.012, d); s = 1 if p.z > mz else -1
    return V((0.0045*(1 if p.x > 0 else -1)*w*ss(0.0, 0.03, abs(p.x)), -0.0015*w, 0.0042*w*s))
key("grit_teeth", grit)
body.data.shape_keys.name = "CAP_face_keys"
# jaw bone driven by shape key jaw_open (teeth/tongue follow)
pbj = rig.pose.bones["jaw"]; pbj.rotation_mode = 'XYZ'
fc = pbj.driver_add("rotation_euler", 0); d = fc.driver; d.type = 'SCRIPTED'
vr = d.variables.new(); vr.name = "v"; vr.type = 'SINGLE_PROP'; vr.targets[0].id_type = 'KEY'; vr.targets[0].id = body.data.shape_keys
vr.targets[0].data_path = 'key_blocks["jaw_open"].value'; d.expression = "0.30*v"

# ---------------------------------------------------------------- 7. IK controls (FK/IK switch via custom props on root)
root = rig.pose.bones["root"]
for n in ("ik_arm_L", "ik_arm_R", "ik_leg_L", "ik_leg_R"):
    root[n] = 0.0
def drive(con, prop):
    fc = con.driver_add("influence"); d = fc.driver; d.type = 'AVERAGE'
    vr = d.variables.new(); vr.name = "v"; vr.type = 'SINGLE_PROP'; vr.targets[0].id = rig; vr.targets[0].data_path = 'pose.bones["root"]["%s"]' % prop
IKINFO = {}
for sf in (".L", ".R"):
    tag = sf[1]
    for chain, ctrl, pole, last, prop in (("forearm", "hand_ik", "elbow_pole", "hand", "ik_arm_"), ("shin", "foot_ik", "knee_pole", "foot", "ik_leg_")):
        pb = rig.pose.bones[chain + sf]
        c = pb.constraints.new('IK'); c.name = "IK"; c.target = rig; c.subtarget = ctrl + sf; c.pole_target = rig; c.pole_subtarget = pole + sf
        c.chain_count = 2; c.pole_angle = 0.0; c.use_tail = True; drive(c, prop + tag)
        IKINFO[(chain, sf)] = c
        lb = rig.pose.bones[last + sf]
        cr = lb.constraints.new('COPY_ROTATION'); cr.name = "IK_rot"; cr.target = rig; cr.subtarget = ctrl + sf; drive(cr, prop + tag)
    rig.pose.bones["hand_ik" + sf].lock_scale = (True, True, True)
# calibrate pole angles: pull the end target toward the body, choose the angle that bends the middle joint toward the pole
def calibrate(chain, sf, ctrl, pole, prop, delta):
    c = IKINFO[(chain, sf)]; root[prop + sf[1]] = 1.0; pc = rig.pose.bones[ctrl + sf]
    m = pc.matrix.copy(); m.translation += delta; pc.matrix = m
    tgt = rig.pose.bones[pole + sf].head.copy(); best = None; dg = bpy.context.evaluated_depsgraph_get()
    for ang in (0, 90, -90, 180):
        c.pole_angle = math.radians(ang); bpy.context.view_layer.update()
        ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mid = ev.pose.bones[chain + sf].head.copy(); dist = (mid - tgt).length
        if best is None or dist < best[0]: best = (dist, ang)
    c.pole_angle = math.radians(best[1]); pc.location = (0, 0, 0); root[prop + sf[1]] = 0.0; bpy.context.view_layer.update()
    print("pole angle", chain, sf, best)
for sf in (".L", ".R"):
    calibrate("forearm", sf, "hand_ik", "elbow_pole", "ik_arm_", V((0.0, -0.10, 0.28)))
    calibrate("shin", sf, "foot_ik", "knee_pole", "ik_leg_", V((0.0, -0.10, 0.25)))
# ---------------------------------------------------------------- 8. limit weights, finish, report
for o in [body] + [m for m in CH.all_objects if m.type == 'MESH' and m.parent == rig and m.parent_type == 'OBJECT']:
    pass
rig.data.display_type = 'OCTAHEDRAL'
tot = tri_count([o for o in CH.all_objects if o.type == 'MESH'])
print("TOTAL TRIS", tot, "BONES", len(rigd.bones), "elapsed", round(time.time()-T0, 1))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v06.blend")
