"""Stage 5 (cap_v04 -> cap_v05): repair. Clean stray geometry, material every plate (gunmetal CAP_armor),
rebuild flat conforming harness/thigh straps, rebuild shield with radial hex-tile plating, richer suit seams/piping.
blender -b --factory-startup --python build_05_repair.py"""
import bpy, bmesh, math, random, sys, re
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from capmat import G, M, lin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
V = Vector
random.seed(5)
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v04.blend")
CH = bpy.data.collections["CH_captain_america"]
body = bpy.data.objects["GEO_captain_america_body"]
PLATE_RE = re.compile(r"^(pec|clav|abs\d|flank|scap|lame\d|brace\d|shin\d|knee|spine\d)_?[LR]?$")
plates = [o for o in CH.all_objects if o.type == 'MESH' and PLATE_RE.match(o.name)]
print("plates", len(plates))

# ---------------------------------------------------------------- 1. clean stray geometry
def clean(o):
    bm = bmesh.new(); bm.from_mesh(o.data); n0 = len(bm.faces)
    bad = [v for v in bm.verts if abs(v.co.x) > 0.75 or abs(v.co.y) > 0.5 or v.co.z > 2.0 or v.co.z < -0.05]
    if bad: bmesh.ops.delete(bm, geom=bad, context='VERTS')
    longf = [f for f in bm.faces if max(e.calc_length() for e in f.edges) > 0.10] if o.name.endswith(("_boots","_gloves","_suit")) else []
    if longf: bmesh.ops.delete(bm, geom=longf, context='FACES'); print("longfaces", o.name, len(longf))
    zf = [f for f in bm.faces if f.calc_area() < 1e-10]
    if zf: bmesh.ops.delete(bm, geom=zf, context='FACES')
    le = [e for e in bm.edges if not e.link_faces]
    if le: bmesh.ops.delete(bm, geom=le, context='EDGES')
    lv = [v for v in bm.verts if not v.link_edges]
    if lv: bmesh.ops.delete(bm, geom=lv, context='VERTS')
    n1 = len(bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
    if n1 != n0 or bad: print("clean", o.name, "faces", n0, "->", n1, "badverts", len(bad))
for o in list(CH.all_objects):
    if o.type == 'MESH' and "eye" not in o.name and "cornea" not in o.name and "shield" not in o.name: clean(o)

def kill_islands(o, minv=300):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen = set(); small = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; seen.add(v0.index); comp = []
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                w_ = e.other_vert(x)
                if w_.index not in seen: seen.add(w_.index); st.append(w_)
        if len(comp) < minv: small += comp
    if small: bmesh.ops.delete(bm, geom=small, context='VERTS'); print("islands removed", o.name, len(small))
    bm.to_mesh(o.data); bm.free(); o.data.update()
kill_islands(bpy.data.objects["GEO_captain_america_boots"])
# ---------------------------------------------------------------- 2. materials
def sh(name, f): return f
# ---- armour (gunmetal composite)
g = M("CAP_armor"); p, o_ = g.princ(); rp = g.rp()
v1 = g.noise(rp, 9, 3, 0.5).outputs['Fac']
col = g.mix(lin("#3a3f47"), lin("#59606a"), g.maprange(v1, 0.35, 0.65, 0, 1))
vor = g.n('ShaderNodeTexVoronoi', inputs={'Scale': 140, 'Randomness': 0.9}); vor.feature = 'DISTANCE_TO_EDGE'; g.L(rp, vor.inputs['Vector'])
groove = g.maprange(vor.outputs['Distance'], 0.0, 0.05, 1, 0)           # composite cell grooves
streak = g.vmath('MULTIPLY', rp, (40, 40, 700))
bn1 = g.n('ShaderNodeTexNoise', inputs={'Scale': 1.0, 'Detail': 5, 'Roughness': 0.6}); g.L(streak.outputs[0], bn1.inputs['Vector'])
ao = g.n('ShaderNodeAmbientOcclusion', inside=True, only_local=True, inputs={'Distance': 0.004})
wear = g.math('MULTIPLY', g.maprange(ao.outputs['AO'], 0.85, 0.45, 0, 1), g.maprange(g.noise(rp, 30, 4, 0.6).outputs['Fac'], 0.3, 0.6, 0.35, 1))
col = g.mix(col, lin("#2c3036"), g.math('MULTIPLY', groove, 0.6))
col = g.mix(col, lin("#a3a9b1"), g.math('MULTIPLY', wear, 0.55))
ao2 = g.n('ShaderNodeAmbientOcclusion', inside=True, only_local=True, inputs={'Distance': 0.0022})
pipe = g.maprange(ao2.outputs['AO'], 0.62, 0.4, 0, 1)                    # thin accent piping on convex plate edges
col = g.mix(col, lin("#4f86f0"), g.math('MULTIPLY', pipe, 0.85))
g.L(col, p.inputs['Base Color']); p.inputs['Metallic'].default_value = 0.9
g.L(g.math('ADD', g.maprange(bn1.outputs['Fac'], 0.3, 0.7, 0.30, 0.46), g.math('MULTIPLY', wear, -0.08)), p.inputs['Roughness'])
p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.25
g.L(g.bump(g.math('ADD', g.math('MULTIPLY', bn1.outputs['Fac'], 0.3), g.math('MULTIPLY', groove, -0.7)), 0.25, 0.002), p.inputs['Normal'])
armor = g.m
for o in plates:
    o.data.materials.clear(); o.data.materials.append(armor); o["cap_role"] = "armor"; o.data.shade_smooth()

src = open("/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america/build_04_materials.py").read()
# ---- skin: richer tone, dense-hair scalp darkening
_ha = bpy.data.objects["GEO_captain_america_hair"].data.attributes["position"].data
hz_pts = [V(d_.vector) for d_ in _ha]
print("hair pts", len(hz_pts))
front_z = sorted(p_.z for p_ in hz_pts if p_.y < -0.09)
hairline = front_z[int(len(front_z)*0.03)] if front_z else 1.80
print("hairline z", hairline)
a2 = src.index("# ================= SKIN"); b2 = src.index("# ================= EYE")
sk = src[a2:b2].replace("#c98a6b","#b9805f").replace("#b87358","#a5694d").replace("g.L(base,p.inputs['Base Color'])",
  "sz_=g.sep(rp).outputs['Z']; sy_=g.sep(rp).outputs['Y']\nscalp=g.math('MAXIMUM',g.maprange(sz_,%f,%f,0,1),g.math('MULTIPLY',g.maprange(sz_,1.70,1.73,0,1),g.maprange(sy_,-0.03,0.0,0,1)))\nbase=g.mix(base,lin('#2a1d14'),g.math('MULTIPLY',scalp,0.85))\ng.L(base,p.inputs['Base Color'])" % (hairline-0.002, hairline+0.012))
exec(sk, {"M": M, "lin": lin, "Vector": Vector, "bpy": bpy, "math": math, "G": G, "body": body})
# ---- suit: rebuild with deliberate seams, stitching rows and blue panel piping
src = open("/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america/build_04_materials.py").read()
a = src.index("# ================= SUIT"); b_ = src.index("# ================= STEEL")
seg = src[a:b_]
seg = seg.replace("p.inputs['Sheen Weight'].default_value=0.55","p.inputs['Sheen Weight'].default_value=0.22").replace("lin(\"#2a3a63\"),g.math('MULTIPLY',weave,0.35)","lin(\"#26355a\"),g.math('MULTIPLY',weave,0.10)").replace("'Scale':1400","'Scale':600").replace("noise(rp,2600,1,0.5)","noise(rp,900,1,0.5)").replace("g.bump(height,0.5,0.004)","g.bump(height,0.2,0.004)").replace("g.math('MULTIPLY',weave,0.35),g.math('MULTIPLY',folds,0.9)","g.math('MULTIPLY',weave,0.12),g.math('MULTIPLY',folds,0.9)")
extra = """
sy = g.sep(rp).outputs['Y']; szz = g.sep(rp).outputs['Z']; sxx = g.sep(rp).outputs['X']
# side seam (plane y~0) from hip to shoulder, outer-leg seam, sleeve seam
body_z = g.maprange(szz, 0.18, 0.30, 0, 1)
side_seam = g.math('MULTIPLY', g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', sy, -0.006)), 0.0013, 0.0005, 0, 1), body_z)
seams = g.math('MAXIMUM', seams, side_seam)
# panel borders (blue piping): torso flank panels, outer-leg panels
panelw = 0.046
bord = g.math('MULTIPLY', g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', g.math('ABSOLUTE', g.math('SUBTRACT', sy, -0.006)), panelw)), 0.0011, 0.0004, 0, 1), body_z)
zlim = g.math('MULTIPLY', g.maprange(szz, 1.50, 1.44, 0, 1), g.maprange(szz, 0.22, 0.30, 0, 1))
bord = g.math('MULTIPLY', bord, zlim)
bord = g.math('MULTIPLY', bord, g.maprange(g.math('ABSOLUTE', sxx), 0.05, 0.08, 0, 1))
# stitch dashes either side of the side seam
dash = g.math('GREATER_THAN', g.math('FRACT', g.math('MULTIPLY', szz, 190)), 0.45)
st_line = g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', g.math('ABSOLUTE', g.math('SUBTRACT', sy, -0.006)), 0.0034)), 0.0007, 0.0003, 0, 1)
stitch = g.math('MULTIPLY', g.math('MULTIPLY', st_line, dash), body_z)
panel = g.math('MULTIPLY', g.maprange(g.math('ABSOLUTE', g.math('SUBTRACT', sy, -0.006)), panelw, panelw-0.004, 0, 1), zlim)
"""
seg = seg.replace("g.L(g.bump(height,0.2,0.004),p.inputs['Normal'])", extra + "height=g.math('ADD',height,g.math('MULTIPLY',stitch,0.25))\ng.L(g.bump(height,0.2,0.004),p.inputs['Normal'])")
seg = seg.replace("g.L(col,p.inputs['Base Color'])", "col=g.mix(col,lin('#0d1426'),g.math('MULTIPLY',panel,0.55))\ncol=g.mix(col,lin('#3e5a98'),g.math('MULTIPLY',stitch,0.8))\ncol=g.mix(col,lin('#4f86f0'),g.math('MULTIPLY',bord,0.9))\ng.L(col,p.inputs['Base Color'])\ng.L(g.math('MULTIPLY',bord,0.9),p.inputs['Emission Strength']) if False else None")
ns = {"g": None, "M": M, "lin": lin, "Vector": Vector, "bpy": bpy, "math": math, "G": G}
exec(seg, ns)
print("suit material rebuilt")
suit_mat = bpy.data.materials["CAP_suit"]

# ---------------------------------------------------------------- 3. straps
# remove old harness + old thigh straps
for o in list(CH.all_objects):
    if re.match(r"GEO_captain_america_(strap_(front|back)_[LR]|thigh_strap_[LR]_\d+|boot_strap2?_[LR]|arm_strap_[LR]|elbow_strap_[LR])$", o.name):
        bpy.data.objects.remove(o, do_unlink=True)
suit = bpy.data.objects["GEO_captain_america_suit"]
leather_mat = bpy.data.materials["CAP_leather"]
# conform-BVH: body + suit + plates
bmx = bmesh.new()
for o in [body, suit, bpy.data.objects['GEO_captain_america_boots'], bpy.data.objects['GEO_captain_america_gloves']] + plates:
    bmx.from_mesh(o.data)
bmx.normal_update(); bvh = BVHTree.FromBMesh(bmx)
STRAPS = []
STITCH = []
def snap(p):
    r = bvh.find_nearest(p); return r[0], r[1]
def smooth_pts(pts, closed=False, it=2):
    for _ in range(it):
        n = len(pts)
        pts = [pts[i] if (not closed and i in (0, n-1)) else (pts[i-1] + pts[i]*2 + pts[(i+1) % n]) / 4 for i in range(n)]
    return pts
def densify(g, per=8):
    out = []
    for i in range(len(g)-1):
        for k in range(per): out.append(V(g[i]).lerp(V(g[i+1]), k/per))
    out.append(V(g[-1])); return out
def build_strip(name, centers, width, off, thick, closed=False, ncross=5, side_fn=None, bevel=0.0009):
    """centers: snapped surface points (list of Vector); builds a flat strip conforming across its width"""
    N = len(centers); bm = bmesh.new(); rows = []
    cn = [snap(c) for c in centers]
    for i in range(N):
        q, n = cn[i]
        a_ = cn[(i+1) % N][0] if (closed or i < N-1) else cn[i][0]
        b_ = cn[i-1][0] if (closed or i > 0) else cn[i][0]
        t = (a_ - b_).normalized(); sd = t.cross(n).normalized() if side_fn is None else side_fn(i, q, n, t)
        row = []
        for j in range(ncross):
            u = (j/(ncross-1) - 0.5) * width
            pj, nj = snap(q + sd*u)
            row.append((bm.verts.new(pj + nj*off), pj + nj*off, nj, t))
        rows.append(row)
    rng = range(N) if closed else range(N-1)
    for i in rng:
        j2 = (i+1) % N
        for j in range(ncross-1):
            try: bm.faces.new((rows[i][j][0], rows[j2][j][0], rows[j2][j+1][0], rows[i][j+1][0]))
            except Exception: pass
    bm.normal_update()
    bad = sum(1 for f in bm.faces if f.normal.dot(snap(f.calc_center_median())[1]) < 0)
    if bad > len(bm.faces)/2: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    # stitches along both edges
    for edge in (0, ncross-1):
        acc = 0.0
        for i in range(N-1 if not closed else N):
            p0 = rows[i][edge][1]; p1 = rows[(i+1) % N][edge][1]
            inner0 = rows[i][1 if edge == 0 else ncross-2][1]
            ex = (p0 - inner0); ex = ex.normalized() * -0.0
            seg = (p1 - p0); L = seg.length
            inw = (rows[i][1 if edge == 0 else ncross-2][1] - p0).normalized()
            k = acc
            while k < L:
                c = p0 + seg*(k/max(L, 1e-9)) + inw*0.0042 + rows[i][edge][2]*(thick*0.0 + 0.0007)
                STITCH.append((c, seg.normalized(), inw, rows[i][edge][2])); k += 0.0085
            acc = k - L
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for pg in me.polygons: pg.use_smooth = True
    o = bpy.data.objects.new(name, me); CH.objects.link(o)
    m = o.modifiers.new("Solid", "SOLIDIFY"); m.thickness = thick; m.offset = -1; m.use_even_offset = True
    bv = o.modifiers.new("Bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    apply_mods(o)
    o.data.materials.append(leather_mat); o["cap_role"] = "leather"; o.color = (0.30, 0.15, 0.065, 1.0)
    STRAPS.append(o); return o

def path_from_guides(gd, per=8, it=2):
    pts = densify(gd, per)
    snapped = [snap(p)[0] for p in pts]
    return smooth_pts(snapped, it=it)
for sg, tag in ((1, "L"), (-1, "R")):
    G_ = lambda x, y, z: V((sg*x, y, z))
    guides = [G_(0.10, 0.10, 1.12), G_(0.11, 0.135, 1.30), G_(0.12, 0.16, 1.42), G_(0.125, 0.15, 1.50), G_(0.125, 0.12, 1.58),
              G_(0.13, 0.06, 1.645), G_(0.13, -0.01, 1.645), G_(0.125, -0.07, 1.60), G_(0.125, -0.135, 1.50),
              G_(0.12, -0.185, 1.40), G_(0.115, -0.19, 1.30), G_(0.11, -0.185, 1.20), G_(0.10, -0.18, 1.115)]
    build_strip("GEO_captain_america_harness_shoulder_" + tag, path_from_guides(guides, 6), 0.034, 0.0075, 0.0045)
    # thigh straps (rings) + drop strap on outer thigh
    for z, w in ((0.74, 0.040), (0.60, 0.032)):
        t_ = (0.92 - z) / (0.92 - 0.50)
        cx = 0.105 + (0.148-0.105)*t_; cy = -0.01*t_
        n = 56; ring = []
        for k in range(n):
            ang = 2*math.pi*k/n; d = V((math.cos(ang), math.sin(ang), 0))
            origin = V((sg*cx, cy, z)); hit = bvh.ray_cast(origin, d, 0.35)
            if hit[0] is None: continue
            last = hit[0]; r1 = (last - origin).length
            while True:
                h2 = bvh.ray_cast(last + d*1e-4, d, 0.016)
                if h2[0] is not None and (h2[0] - origin).length - r1 > 0.016: h2 = (None,)
                if h2[0] is None: break
                last = h2[0]
            ring.append(last)
        build_strip("GEO_captain_america_thigh_strap_%s_%d" % (tag, int(z*100)), ring, w, 0.0055, 0.0042, closed=True, ncross=3,
                    side_fn=lambda i, q, n_, t: V((0, 0, 1)))
    dg = [G_(0.26, -0.01, 1.00), G_(0.24, -0.01, 0.90), G_(0.235, -0.01, 0.80), G_(0.225, -0.012, 0.70), G_(0.22, -0.012, 0.60)]
    build_strip("GEO_captain_america_thigh_drop_" + tag, path_from_guides(dg, 6), 0.026, 0.0065, 0.0042)
def ring_axis(c, d, n=56, reach=0.4):
    d = d.normalized(); u = (V((0, -1, 0)) - d*V((0, -1, 0)).dot(d)); u = u.normalized() if u.length > 1e-6 else V((1, 0, 0)); w = d.cross(u); out = []
    for k in range(n):
        ang = 2*math.pi*k/n; dv = u*math.cos(ang) + w*math.sin(ang)
        hit = bvh.ray_cast(c, dv, reach)
        if hit[0] is None: continue
        last = hit[0]; r1 = (last - c).length
        while True:
            h2 = bvh.ray_cast(last + dv*1e-4, dv, 0.016)
            if h2[0] is None or (h2[0] - c).length - r1 > 0.016: break
            last = h2[0]
        out.append(last)
    return out
E_a = V((0.335, -0.005, 1.20)); S_a = V((0.20, 0.0, 1.47)); W_a = V((0.418, -0.095, 0.965))
for sg, tag in ((1, "L"), (-1, "R")):
    mir = lambda v: V((v.x*sg, v.y, v.z))
    ax = mir(E_a) - mir(S_a)
    build_strip("GEO_captain_america_arm_strap_" + tag, ring_axis(mir(S_a) + ax*0.62, ax, reach=0.15), 0.030, 0.008, 0.004, closed=True, ncross=3, side_fn=lambda i, q, n_, t, ax=ax: ax.normalized())
    ax2 = mir(W_a) - mir(E_a)
    build_strip("GEO_captain_america_elbow_strap_" + tag, ring_axis(mir(E_a) + ax2*0.15, ax2, reach=0.15), 0.022, 0.007, 0.004, closed=True, ncross=3, side_fn=lambda i, q, n_, t, ax=ax2: ax.normalized())
    for z, w in ((0.285, 0.030), (0.20, 0.026)):
        build_strip("GEO_captain_america_boot_strap%s_%s" % ("" if z > 0.25 else "2", tag), ring_axis(V((sg*0.155, 0.062, z)), V((0, 0, 1)), reach=0.2), w, 0.007, 0.004, closed=True, ncross=3,
                    side_fn=lambda i, q, n_, t: V((0, 0, 1)))
# belts: rebuilt as closed rings from the torso axis (old ones reached the arms)
def torso_ring_pts(z, cy=-0.025, n=96):
    out = []
    for k in range(n):
        ang = 2*math.pi*k/n; d = V((math.cos(ang), math.sin(ang), 0)); origin = V((0, cy, z))
        hit = bvh.ray_cast(origin, d, 0.4)
        if hit[0] is None: continue
        last = hit[0]; r1 = (last - origin).length
        while True:
            h2 = bvh.ray_cast(last + d*1e-4, d, 0.016)
            if h2[0] is None or (h2[0] - origin).length - r1 > 0.016: break
            last = h2[0]
        out.append(last)
    return out
for nm in ("belt", "belt_lower"):
    ob = bpy.data.objects.get("GEO_captain_america_" + nm)
    if ob: bpy.data.objects.remove(ob, do_unlink=True)
build_strip("GEO_captain_america_belt", torso_ring_pts(1.075), 0.050, 0.012, 0.005, closed=True, ncross=3, side_fn=lambda i, q, n_, t: V((0, 0, 1)))
build_strip("GEO_captain_america_belt_lower", torso_ring_pts(1.025), 0.014, 0.011, 0.004, closed=True, ncross=3, side_fn=lambda i, q, n_, t: V((0, 0, 1)))
# sternum cross strap and back cross strap
for nm, y_, z_, yo in (("chest", -0.21, 1.27, 1), ("back", 0.20, 1.30, -1)):
    gd = [V((x, y_, z_)) for x in (-0.125, -0.07, -0.02, 0.02, 0.07, 0.125)]
    build_strip("GEO_captain_america_harness_%s" % nm, path_from_guides(gd, 6), 0.030, 0.0075, 0.0045)
# stitching: keep old stitches that still sit on surviving leather, add new ones
st_old = bpy.data.objects["GEO_captain_america_stitching"]
keepobjs = [o for o in CH.all_objects if o.type == 'MESH' and o.get("cap_role") == "leather" and o not in STRAPS and "stitching" not in o.name]
bk = bmesh.new()
for o in keepobjs: bk.from_mesh(o.data)
bk.normal_update(); bvk = BVHTree.FromBMesh(bk)
bs = bmesh.new(); bs.from_mesh(st_old.data); dele = []
for f in bs.faces:
    r = bvk.find_nearest(f.calc_center_median())
    if r[0] is None or r[3] is None or (r[0]-f.calc_center_median()).length > 0.012: dele.append(f)
bmesh.ops.delete(bs, geom=dele, context='FACES')
for (c, t, sd, n) in STITCH:
    vs = [bs.verts.new(c + t*0.0026*sx + sd*0.0007*sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    try: bs.faces.new(vs)
    except Exception: pass
bs.to_mesh(st_old.data); bs.free(); print("stitching faces", len(st_old.data.polygons))

# ---------------------------------------------------------------- 4. shield (radial hex-tile plating)
for o in list(CH.all_objects):
    if o.name.startswith("GEO_captain_america_shield"): bpy.data.objects.remove(o, do_unlink=True)
R = 0.38; DEPTH = 0.05
def dome(r): return DEPTH*(1 - (r/R)**2)
alloy = G(bpy.data.materials.new("CAP_shield"))
gA = alloy; p, o_ = gA.princ(); rpA = gA.rp()
tv = gA.n('ShaderNodeAttribute', attribute_name='tilev', attribute_type='GEOMETRY').outputs['Fac']
radial = gA.n('ShaderNodeTexNoise', inputs={'Scale': 1.0, 'Detail': 6, 'Roughness': 0.65})
gA.L(gA.vmath('MULTIPLY', rpA, (500, 500, 40)).outputs[0], radial.inputs['Vector'])
sc = gA.n('ShaderNodeTexVoronoi', inputs={'Scale': 55, 'Randomness': 1.0}); sc.feature = 'DISTANCE_TO_EDGE'; gA.L(rpA, sc.inputs['Vector'])
scratch = gA.math('MULTIPLY', gA.maprange(sc.outputs['Distance'], 0.0, 0.012, 1, 0), gA.maprange(gA.noise(rpA, 30, 4, 0.5).outputs['Fac'], 0.5, 0.62, 0, 1))
aoA = gA.n('ShaderNodeAmbientOcclusion', inside=True, only_local=True, inputs={'Distance': 0.005})
wearA = gA.math('MULTIPLY', gA.maprange(aoA.outputs['AO'], 0.85, 0.45, 0, 1), gA.maprange(gA.noise(rpA, 22, 4, 0.6).outputs['Fac'], 0.3, 0.6, 0.3, 1))
cA = gA.mix(lin("#2e323a"), lin("#454a54"), tv)
cA = gA.mix(cA, lin("#8b919b"), wearA); cA = gA.mix(cA, lin("#6a707a"), gA.math('MULTIPLY', scratch, 0.5))
gA.L(cA, p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
gA.L(gA.math('ADD', gA.maprange(radial.outputs['Fac'], 0.3, 0.7, 0.26, 0.42), gA.math('ADD', gA.math('MULTIPLY', scratch, 0.15), gA.math('MULTIPLY', tv, 0.08))), p.inputs['Roughness'])
p.inputs['Anisotropic'].default_value = 0.5
tg = gA.n('ShaderNodeTangent', direction_type='RADIAL', axis='Z'); gA.L(tg.outputs[0], p.inputs['Tangent'])
gA.L(gA.bump(gA.math('ADD', gA.math('MULTIPLY', radial.outputs['Fac'], 0.3), gA.math('MULTIPLY', scratch, -0.8)), 0.15, 0.002), p.inputs['Normal'])
alloy_mat = alloy.m
blue_mat = bpy.data.materials["CAP_blue"]; steel_mat = bpy.data.materials["CAP_steel"]

def mkobj(name, bm, mat, bevel=0.0, thick=0.0, off=-1):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for pg in me.polygons: pg.use_smooth = True
    o = bpy.data.objects.new(name, me); CH.objects.link(o)
    if thick:
        m = o.modifiers.new("Solid", "SOLIDIFY"); m.thickness = thick; m.offset = off; m.use_even_offset = True
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    if o.modifiers: apply_mods(o)
    o.data.materials.clear(); o.data.materials.append(mat); return o
parts = []
# dish
bm = bmesh.new(); rings = 22; seg_n = 96; vr = []
for i in range(rings+1):
    r = R*i/rings; row = []
    for k in range(seg_n if i > 0 else 1):
        ang = 2*math.pi*k/seg_n; row.append(bm.verts.new((r*math.cos(ang), r*math.sin(ang), dome(r))))
    vr.append(row)
for k in range(seg_n): bm.faces.new((vr[0][0], vr[1][(k+1) % seg_n], vr[1][k]))
for i in range(1, rings):
    for k in range(seg_n): bm.faces.new((vr[i][k], vr[i][(k+1) % seg_n], vr[i+1][(k+1) % seg_n], vr[i+1][k]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
parts.append(mkobj("GEO_captain_america_shield_dish", bm, alloy_mat, bevel=0.002, thick=0.012))
# hex tiles
tb = bmesh.new(); lay = tb.verts.layers.float.new('tilev')
pitch = 0.0585; rc = pitch/math.sqrt(3); ntile = 0
for q in range(-8, 9):
    for r_ in range(-8, 9):
        cx = pitch*(q + r_/2); cy = pitch*r_*math.sqrt(3)/2; rad = math.hypot(cx, cy)
        if rad < 0.099 or rad > 0.333: continue
        ring = max(abs(q), abs(r_), abs(-q-r_)); tvv = random.random()
        h = 0.0058 - 0.00028*ring + random.uniform(-0.0004, 0.0004)
        vb = []; vt = []
        for k in range(6):
            a2 = math.radians(60*k + 30)
            bx, by = cx + (rc-0.0013)*math.cos(a2), cy + (rc-0.0013)*math.sin(a2)
            tx, ty = cx + (rc-0.0045)*math.cos(a2), cy + (rc-0.0045)*math.sin(a2)
            v1_ = tb.verts.new((bx, by, dome(math.hypot(bx, by)) + 0.0008)); v2_ = tb.verts.new((tx, ty, dome(math.hypot(tx, ty)) + h))
            v1_[lay] = tvv; v2_[lay] = tvv; vb.append(v1_); vt.append(v2_)
        tb.faces.new(vt)
        for k in range(6): tb.faces.new((vb[k], vb[(k+1) % 6], vt[(k+1) % 6], vt[k]))
        ntile += 1
print("hex tiles", ntile)
parts.append(mkobj("GEO_captain_america_shield_tiles", tb, alloy_mat, bevel=0.0007))
# rim
bm = bmesh.new(); nseg = 120; ntub = 10; tub = 0.0095; rv = []
for k in range(nseg):
    ang = 2*math.pi*k/nseg; row = []
    for j in range(ntub):
        b2 = 2*math.pi*j/ntub; rr = R - 0.002 + tub*math.cos(b2)
        row.append(bm.verts.new((rr*math.cos(ang), rr*math.sin(ang), dome(R) + tub*math.sin(b2)*1.1 + 0.004)))
    rv.append(row)
for k in range(nseg):
    for j in range(ntub): bm.faces.new((rv[k][j], rv[(k+1) % nseg][j], rv[(k+1) % nseg][(j+1) % ntub], rv[k][(j+1) % ntub]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
parts.append(mkobj("GEO_captain_america_shield_rim", bm, alloy_mat))
# crest: boss hex + blue hex frame + blue chevron (apex toward -Y = up when the arm hangs)
def hexprism(bm, r, z0, z1, cx=0, cy=0):
    b0 = [bm.verts.new((cx + r*math.cos(math.radians(60*k+30)), cy + r*math.sin(math.radians(60*k+30)), z0)) for k in range(6)]
    t0 = [bm.verts.new((cx + r*math.cos(math.radians(60*k+30)), cy + r*math.sin(math.radians(60*k+30)), z1)) for k in range(6)]
    bm.faces.new(t0)
    for k in range(6): bm.faces.new((b0[k], b0[(k+1) % 6], t0[(k+1) % 6], t0[k]))
z0 = dome(0)
bm = bmesh.new(); hexprism(bm, 0.066, z0 - 0.002, z0 + 0.012); parts.append(mkobj("GEO_captain_america_shield_boss", bm, alloy_mat, bevel=0.0025))
bm = bmesh.new()
for k in range(6):
    a1, a2 = math.radians(60*k+30), math.radians(60*(k+1)+30)
    ro, ri = 0.060, 0.053
    vs = [bm.verts.new((ro*math.cos(a1), ro*math.sin(a1), z0+0.0125)), bm.verts.new((ro*math.cos(a2), ro*math.sin(a2), z0+0.0125)),
          bm.verts.new((ri*math.cos(a2), ri*math.sin(a2), z0+0.0125)), bm.verts.new((ri*math.cos(a1), ri*math.sin(a1), z0+0.0125))]
    bm.faces.new(vs)
parts.append(mkobj("GEO_captain_america_shield_crest_hex", bm, blue_mat, thick=0.0022, off=1))
cheb = [(-0.040, 0.020), (0.0, -0.022), (0.040, 0.020), (0.040, 0.034), (0.0, -0.004), (-0.040, 0.034)]   # apex toward -Y
bm = bmesh.new(); cv = [bm.verts.new((x, y, z0 + 0.0125)) for x, y in cheb]
bm.faces.new(cv[::-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
parts.append(mkobj("GEO_captain_america_shield_crest_chevron", bm, blue_mat, thick=0.0022, off=1))
# back: strap loops, grip, mounts
def box(name, size, loc, bevel, mat):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = V((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2])) + V(loc)
    return mkobj(name, bm, mat, bevel=bevel)
for yy in (0.115, -0.06):
    bm = bmesh.new(); rows_ = []
    for i in range(21):
        a3 = math.pi*i/20; x = 0.058*math.cos(a3); z = z0 - 0.012 - 0.075*math.sin(a3)*0.9
        rows_.append((bm.verts.new((x, yy+0.017, z)), bm.verts.new((x, yy-0.017, z))))
    for i in range(20): bm.faces.new((rows_[i][0], rows_[i+1][0], rows_[i+1][1], rows_[i][1]))
    parts.append(mkobj("GEO_captain_america_shield_strap_%d" % int(yy*100), bm, leather_mat, bevel=0.0008, thick=0.005, off=0))
    for sx in (-0.058, 0.058):
        parts.append(box("GEO_captain_america_shield_mount", (0.03, 0.05, 0.006), (sx, yy, z0-0.009), 0.0012, steel_mat))
parts.append(box("GEO_captain_america_shield_grip", (0.13, 0.026, 0.026), (0, -0.22, dome(0.22)-0.045), 0.008, leather_mat))
for sx in (-0.06, 0.06):
    parts.append(box("GEO_captain_america_shield_gripmount", (0.012, 0.04, 0.045), (sx, -0.22, dome(0.22)-0.022), 0.003, steel_mat))
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
shield = bpy.context.view_layer.objects.active; shield.name = "GEO_captain_america_shield"; shield.data.name = shield.name
shield.color = (0.30, 0.15, 0.065, 1.0)
E_ = V((0.33, 0, 1.20)); W_ = V((0.42, -0.015, 1.0))
down = (W_ - E_).normalized(); horiz = V((0.7, 0.7, 0)); horiz = (horiz - down*horiz.dot(down)).normalized()
nrm = horiz.cross(down).normalized()
if nrm.dot(V((0.7, -0.7, 0))) < 0: nrm = -nrm
Yloc = down; Xloc = Yloc.cross(nrm).normalized()
Mrot = Matrix((Xloc, Yloc, nrm)).transposed()
cent = E_.lerp(W_, 0.52) + nrm*0.10
shield.matrix_world = Matrix.Translation(cent + nrm*0.075) @ Mrot.to_4x4()
shield["cap_role"] = "shield"
print("shield dims", [round(x, 3) for x in shield.dimensions])

# ---------------------------------------------------------------- 5. rest-position attribute everywhere, save
for o in CH.all_objects:
    if o.type == 'MESH':
        at = o.data.attributes.get("rp") or o.data.attributes.new("rp", 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set("vector", [c for v in o.data.vertices for c in v.co])
        o.data.shade_smooth()
tot = tri_count([o for o in CH.all_objects if o.type == 'MESH'])
print("TOTAL TRIS", tot)
per = sorted(((tri_count([o]), o.name) for o in CH.all_objects if o.type == 'MESH'), reverse=True)[:12]
print("TOP", per)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v05.blend")
