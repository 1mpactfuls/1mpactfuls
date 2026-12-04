"""Procedural vehicles: lofted body (Catmull-Rom between stations), wheels, lights, bumpers, mirrors. Forward = +Y, origin at the ground below the centre."""
from arena_mats import *
import random as _r

# (y, top(hood/trunk/belt), roof, half_width, bottom)
KINDS = {
    "sedan": dict(L=4.6, st=[(-2.30, .66, .66, .74, .36), (-2.20, .84, .84, .86, .26), (-1.9, .98, .98, .90, .24), (-1.45, 1.0, 1.0, .91, .50), (-1.2, 1.02, 1.12, .90, .52), (-.85, 1.02, 1.42, .86, .24),
                         (.35, 1.0, 1.46, .86, .24), (.9, .98, 1.18, .90, .30), (1.15, .97, .97, .91, .52), (1.45, .94, .94, .91, .52), (1.8, .88, .88, .90, .24), (2.2, .76, .76, .88, .26), (2.30, .56, .56, .78, .32)],
                  wheel_y=(-1.42, 1.38), track=.78, wr=.33),
    "suv": dict(L=4.85, st=[(-2.42, .70, .70, .84, .40), (-2.32, 1.05, 1.15, .92, .30), (-2.0, 1.12, 1.72, .94, .30), (-1.4, 1.12, 1.78, .94, .52), (-1.1, 1.10, 1.80, .94, .54), (-.2, 1.08, 1.80, .94, .28),
                        (.8, 1.06, 1.76, .94, .30), (1.15, 1.04, 1.36, .94, .52), (1.35, 1.0, 1.0, .94, .54), (1.9, .96, .96, .93, .30), (2.3, .84, .84, .90, .32), (2.42, .62, .62, .80, .36)],
                 wheel_y=(-1.45, 1.45), track=.82, wr=.37),
    "van": dict(L=5.6, st=[(-2.8, .9, .9, .85, .42), (-2.7, 1.35, 1.9, .92, .34), (-2.0, 1.5, 2.1, .95, .34), (-1.6, 1.5, 2.15, .95, .56), (-.6, 1.5, 2.15, .95, .32), (1.2, 1.5, 2.12, .95, .36),
                        (1.6, 1.3, 1.9, .95, .56), (2.1, 1.12, 1.55, .93, .56), (2.5, .95, .95, .9, .38), (2.8, .72, .72, .82, .42)],
                wheel_y=(-1.7, 1.75), track=.82, wr=.36),
    "bus": dict(L=11.0, st=[(-5.5, 1.0, 1.0, 1.2, .55), (-5.4, 2.0, 3.3, 1.28, .38), (-4.5, 2.2, 3.35, 1.28, .38), (-1.0, 2.2, 3.35, 1.28, .38), (3.8, 2.2, 3.35, 1.28, .38), (5.2, 2.0, 3.2, 1.27, .38), (5.5, 1.5, 2.3, 1.25, .5)],
                wheel_y=(-3.8, 3.9), track=1.05, wr=.5),
}


def _cr(p0, p1, p2, p3, t):
    return tuple(.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in range(len(p1)))


def stations(kind, sub=4):
    st = KINDS[kind]["st"]; out = []
    P = [st[0]] + st + [st[-1]]
    for i in range(1, len(P) - 2):
        for s_ in range(sub):
            out.append(_cr(P[i - 1], P[i], P[i + 1], P[i + 2], s_ / sub))
    out.append(st[-1])
    return out


def ring(sta, bus=False):
    y, top, roof, w, bot = sta
    roof = max(roof, top)
    r = [(0, bot), (w * .86, bot), (w, bot + .16), (w, top - .14), (w * .94, top), (w * .82, max(roof - .08, top)), (w * .62, roof), (0, roof)]
    if bus:
        r = [(0, bot), (w * .95, bot), (w, bot + .1), (w, top), (w * .98, top + .02), (w * .96, roof - .1), (w * .8, roof), (0, roof)]
    return y, r


def build_body(bm, kind, mats, dent=0.0, seed=1, sub=4):
    """mats: dict paint,glass,trim -> slot index. Returns dict with wheel positions and key y values."""
    K = KINDS[kind]; sta = stations(kind, sub); bus = kind == "bus"
    rings = []; cab = []
    for s in sta:
        y, r = ring(s, bus); roof, top = s[2], s[1]
        cab.append(roof - top > .06)
        pts = [(x, y, z) for x, z in r] + [(-x, y, z) for x, z in r[1:-1][::-1]]
        rings.append([bm.verts.new(p) for p in pts])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        slope = abs(sta[i + 1][2] - sta[i][2]) / max(abs(sta[i + 1][0] - sta[i][0]), 1e-4)
        for j in range(n):
            k = (j + 1) % n
            f = bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]))
            seg = min(j, n - 1 - j) if j < n // 2 else n - 1 - j    # 0..7 index from the right half; mirrored on left
            # right half segs j: 0-1 bottom,1-2 sill,2-3 side,3-4 shoulder,4-5 glass,5-6 roof-corner,6-7 roof ; left mirrored
            jj = j if j < 7 else (n - 1 - j) if j >= 8 else 7
            m = mats["paint"]
            both_cab = cab[i] and cab[i + 1]
            if (j in (4, n - 5)) and both_cab: m = mats["glass"]          # side glass band
            if j in (5, 6, 7, n - 6, n - 7) and slope > .5 and cab[i] != cab[i + 1] or (j in (5, 6, 7, n - 6, n - 7) and slope > .45): m = mats["glass"]   # windshield / backlight
            if j == 0 or j == n - 1: m = mats["trim"]
            if bus and j in (4, 5, n - 5, n - 6): m = mats["glass"]
            f.material_index = m
    for end, flip in ((0, True), (-1, False)):
        f = bm.faces.new(rings[end][::-1] if flip else rings[end]); f.material_index = mats["paint"]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return K


def add_box(bm, cx, cy, cz, sx, sy, sz, mat):
    vs = bm_box(bm, cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2, mat)
    return vs


def lights_and_trim(bm, kind, mats, brake=False):
    K = KINDS[kind]; st = K["st"]; yF, yR = st[-1][0], st[0][0]
    zf = {"sedan": .62, "suv": .78, "van": .78, "bus": 1.0}[kind]
    w = st[-1][3]; ww = {"sedan": .62, "suv": .66, "van": .65, "bus": 1.0}[kind]
    for sx in (-1, 1):
        add_box(bm, sx * ww, yF + .01, zf, .36, .08, .1, mats["head"])                     # headlight
        add_box(bm, sx * ww, yR - .0, zf + .06, .36, .08, .09, mats["tail_on"] if brake else mats["tail"])  # tail
        add_box(bm, sx * (st[len(st) // 2][3] + .07), {'sedan': .75, 'suv': .95, 'van': 1.55, 'bus': 5.0}[kind], {'sedan': 1.02, 'suv': 1.12, 'van': 1.5, 'bus': 2.0}[kind], .12, .22, .1, mats["trim"])
    add_box(bm, 0, yF + .02, .4, 1.1, .12, .24, mats["trim"])                              # grille / lower
    add_box(bm, 0, yF + .06, .28, w * 1.7, .16, .16, mats["trim"])                         # front bumper
    add_box(bm, 0, yR - .06, .30, w * 1.7, .16, .18, mats["trim"])                         # rear bumper
    add_box(bm, 0, yF + .09, .36, .5, .02, .12, mats["plate"]); add_box(bm, 0, yR - .1, .46, .5, .02, .12, mats["plate"])
    if kind == "bus":
        add_box(bm, 0, yF + .02, 2.55, 1.6, .06, .35, mats["head"])                         # destination board (abstract, lit)


def build_wheels(bm_t, bm_r, kind, y_off=0.0):
    """tyre + rim geometry for 4 wheels into two bmeshes; returns centres"""
    K = KINDS[kind]; wr = K["wr"]; tw = .24 if kind != "bus" else .3; cs = []
    for y in K["wheel_y"]:
        for sx in (-1, 1):
            x = sx * (K["track"] + .02)
            bm_cyl(bm_t, x, y, wr, wr, wr, 20)   # placeholder (replaced below)
            cs.append((x, y))
    return cs


def wheel_mesh(kind, tyre_m, rim_m):
    """single wheel (axis X, origin at hub) as a mesh with 2 slots"""
    K = KINDS[kind]; r = K["wr"]; tw = .26 if kind != "bus" else .32
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=tw)
    for v in res["verts"]:
        v.co = Vector((v.co.z, v.co.x, v.co.y))             # axis -> X
    for f in bm.faces: f.material_index = 0
    # bevel sidewall look: shrink outer cap ring, add rim disc
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    rim = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * .66, radius2=r * .66, depth=tw * 1.04)
    for v in rim["verts"]:
        v.co = Vector((v.co.z, v.co.x, v.co.y))
    for f in {f for v in rim["verts"] for f in v.link_faces}: f.material_index = 1
    for k in range(5):
        a = k * math.tau / 5
        bx = bm_box(bm, -tw * .55, tw * .55, -.015, .015, 0, r * .6, 1)
        bmesh.ops.rotate(bm, verts=bx, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "X"))
        for v in bx: v.co.x = v.co.x
    me = bm_to_mesh(bm, "wheel_" + kind); me.materials.append(tyre_m); me.materials.append(rim_m)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    return me


def car_paint(name, color, rough=.28, flake=True):
    m, nb, out = new_mat(name)
    x, y, z = nb.sep(nb.ocoord()); nx, ny, nz = nb.sep(nb.to_object(nb.nrm(), "NORMAL"))
    side = nb.gt(abs(nx), .55)
    seam = nb.maxf(nb.band(y, -1.02, -.99), nb.maxf(nb.band(y, .27, .30), nb.band(y, 1.02, 1.05))) * side * nb.band(z, .28, 1.0)
    # wet: water beads
    vr = nb.voronoi(nb.ocoord(), scale=90.0, rand=1.0)
    beads = nb.sstep(.28, .22, vr.outputs["Distance"])
    dn, _ = nb.noise(nb.ocoord(), scale=2.5, detail=3.0)
    dirt = nb.sstep(.55, .85, dn) * (1.0 - nb.sstep(.2, .9, z))
    c = nb.mixc(seam * .85, color, (.01, .01, .012))
    c = nb.mixc(dirt * .5, c, nb.cscale(c, .45))
    bump = nb.bump(beads, strength=.25, dist=.003)
    bs = nb.bsdf(Base_Color=c, Roughness=rough, Metallic=.55, Coat_Weight=1.0, Coat_Roughness=.03, Normal=bump, Specular_IOR_Level=.8)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def car_glass(name):
    m, nb, out = new_mat(name)
    x, y, z = nb.sep(nb.ocoord())
    pil = nb.maxf(nb.band(y, -1.03, -.93), nb.maxf(nb.band(y, .24, .33), nb.band(y, 1.0, 1.1)))
    bs = nb.bsdf(Base_Color=nb.mixc(pil, (.015, .02, .028), (.005, .005, .006)), Roughness=.03, Metallic=.0, Specular_IOR_Level=1.0, IOR=1.5)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


class CarMats:
    def __init__(s):
        s.glass = car_glass("car_glass")
        s.trim = simple_mat("car_trim", (.015, .015, .017), rough=.45, metal=.3)
        s.head = simple_mat("car_head", (1, .95, .85), emit=(1, .93, .8), emit_str=14.0)
        s.tail = simple_mat("car_tail", (.3, 0, 0), emit=(1, .03, .02), emit_str=1.2)
        s.tail_on = simple_mat("car_tail_on", (.3, 0, 0), emit=(1, .03, .02), emit_str=14.0)
        s.plate = simple_mat("car_plate", (.7, .7, .65), rough=.5)
        s.tyre = simple_mat("car_tyre", (.012, .012, .013), rough=.7)
        s.rim = simple_mat("car_rim", (.55, .56, .6), rough=.25, metal=.95)
        s.sign = simple_mat("taxi_sign", (1, .8, .3), emit=(1, .75, .3), emit_str=6.0)
        s.paints = {}

    def paint(s, key, color):
        if key not in s.paints: s.paints[key] = car_paint("car_paint_" + key, color)
        return s.paints[key]


def crumple(me, kind, amount=1.0, seed=3, zone="front"):
    R = _r.Random(seed); K = KINDS[kind]; L = K["L"]
    yF = K["st"][-1][0]
    for v in me.vertices:
        p = v.co
        if zone == "front": t = (p.y - (yF - L * .30)) / (L * .30)
        elif zone == "rear": t = ((K["st"][0][0] + L * .3) - p.y) / (L * .3)
        else: t = (p.z - 1.0) / .6 if p.z > 1.0 else 0
        if t <= 0: continue
        t = min(t, 1.0) ** 1.6
        n = math.sin(p.x * 7.0 + seed) * math.cos(p.z * 9.0 + seed * 2) * .5 + .5
        if zone == "front": v.co.y -= amount * t * (.55 + .5 * n)
        elif zone == "rear": v.co.y += amount * t * (.55 + .5 * n)
        else: v.co.z -= amount * t * (.15 + .1 * n)
        v.co.z += amount * t * (n - .5) * .25 * (1 if zone != "roof" else 0)
        v.co.x += amount * t * (n - .5) * .2 * (1 if p.x > 0 else -1)


def make_car(kind, name, C, mats, paint, loc, heading, brake=False, dent=0.0, dent_zone="front", separate_wheels=False, extras=None, seed=1):
    """Creates car object(s) in collection C. heading: radians, 0 = facing +Y. Returns (body_obj, [wheel objs])."""
    bm = bmesh.new()
    slots = [paint, mats.glass, mats.trim, mats.head, mats.tail, mats.tail_on, mats.plate, mats.rim, mats.tyre]
    idx = dict(paint=0, glass=1, trim=2, head=3, tail=4, tail_on=5, plate=6)
    build_body(bm, kind, idx)
    lights_and_trim(bm, kind, idx, brake)
    if kind == "sedan" and name.startswith("taxi"):
        add_box(bm, 0, -.1, 1.52, .55, .2, .16, 7 if False else 3)
    me = bm_to_mesh(bm, name + "_mesh")
    for s_ in slots[:7]: me.materials.append(s_)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    if dent: crumple(me, kind, dent, seed, dent_zone)
    o = obj(name, me, C, loc, (0, 0, heading))
    wheels = []
    wm = wheel_mesh(kind, mats.tyre, mats.rim); K = KINDS[kind]
    for i, y in enumerate(K["wheel_y"]):
        for sx in (-1, 1):
            w = bpy.data.objects.new(f"{name}_wheel_{i}{'R' if sx > 0 else 'L'}", wm)
            C.objects.link(w)
            w.parent = o; w.location = (sx * K["track"], y, K["wr"])
            if sx > 0: w.rotation_euler = (0, 0, math.pi)
            wheels.append(w)
    return o, wheels
