"""Step 3: street furniture, lights poles, signals, cars, shelter, barriers, litter, trees, steam cards. arena_v02 -> arena_v03.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_props import *

open_checkpoint("arena_v02.blend")
C = tree(); pc = C["props"]; cc = C["cars"]
R = random.Random(23)

M = dict(
    pole=simple_mat("p_pole", (.07, .075, .08), rough=.4, metal=.85),
    lamp=simple_mat("p_lamp", (1, .65, .35), emit=(1, .62, .3), emit_str=22.0),
    housing=simple_mat("p_housing", (.03, .03, .03), rough=.4, metal=.5),
    red_off=simple_mat("p_red_off", (.05, 0, 0), rough=.1), amber_off=simple_mat("p_amb_off", (.05, .03, 0), rough=.1), green_off=simple_mat("p_grn_off", (0, .05, .02), rough=.1),
    red_on=simple_mat("p_red_on", (.5, 0, 0), emit=(1, .03, .01), emit_str=30.0), amber_on=simple_mat("p_amb_on", (.5, .3, 0), emit=(1, .55, .05), emit_str=30.0),
    green_on=simple_mat("p_grn_on", (0, .5, .2), emit=(.1, 1, .4), emit_str=22.0),
    cone=simple_mat("p_cone", (.85, .24, .03), rough=.4), cone_base=simple_mat("p_cone_base", (.02, .02, .02), rough=.8),
    bin=simple_mat("p_bin", (.12, .14, .13), rough=.4, metal=.7), trim=simple_mat("p_trim", (.04, .04, .04), rough=.5, metal=.8),
)
cm = CarMats()

# ---------------- arterial streetlights
sl_mesh, lamp_head = streetlight_mesh(M)
for i, (x, y, ax, ay) in enumerate(lamp_positions()):
    rz = math.atan2(ay, ax)
    o = obj(f"STREETLIGHT_{i:02d}", sl_mesh, pc, (x, y, CURB_H), (0, 0, rz))
    o["lamp_head"] = lamp_head

# ---------------- traffic signals (state: 0 red, 2 green) on corner posts with mast arms
for i, (px, py) in enumerate(SIGNAL_POSTS):
    bm = bmesh.new()
    tube(bm, (0, 0, 0), (0, 0, 6.2), .12, 12, 0, r2=.1)
    tube(bm, (0, 0, 5.9), (-px / abs(px) * 5.2, 0, 6.15), .08, 8, 0)
    bm_box(bm, -.2, .2, -.2, .2, 0, .5, 0)
    me = bm_to_mesh(bm, "sigpost"); me.materials.append(M["pole"])
    # post sits at corner; arm points over the avenue (toward -sign(px)); heads hang from the arm
    o = obj(f"SIGNAL_POST_{i}", me, pc, (px, py, CURB_H), (0, 0, 0))
    avenue_red = (i in (0, 3))
    for k, off in enumerate((-2.0, -4.6)):
        state = 0 if avenue_red else 2
        hd = obj(f"SIGNAL_HEAD_{i}_{k}", signal_head_mesh(M, state), pc, (px - (px / abs(px)) * abs(off), py, CURB_H + 4.9), (0, 0, math.pi if py > 0 else 0))
    # pedestrian pole head (small box facing the crossing)
    ph = obj(f"SIGNAL_HEAD_{i}_ped", signal_head_mesh(M, 0 if avenue_red else 2), pc, (px + (px / abs(px)) * .0, py, CURB_H + 2.3), (0, 0, math.pi / 2 * (1 if px > 0 else -1)))
    ph.scale = (.55, .55, .55)

# ---------------- cars
cars = [  # kind, name, x, y, heading, colour key, rgb, extras
    ("sedan", "car_wait_S1", -2.1, 17.5, math.pi, "navy", (.03, .06, .14), 0),
    ("sedan", "taxi_wait_S2", -2.1, 24.5, math.pi, "taxi", (.9, .55, .02), 0),
    ("suv", "car_wait_S3", -6.1, 18.5, math.pi, "silver", (.55, .57, .6), 0),
    ("sedan", "car_wait_N1", 2.2, -17.0, 0.0, "white", (.7, .7, .72), 0),
    ("van", "van_wait_W1", 20.5, 2.2, math.pi / 2, "van", (.5, .52, .5), 0),
    ("suv", "car_wait_E1", -19.0, -6.1, -math.pi / 2, "black", (.02, .02, .025), 0),
    ("sedan", "car_parked_1", 7.0, -42.0, 0.03, "maroon", (.18, .02, .03), 0),
    ("suv", "car_parked_2", 7.0, -34.0, -0.02, "grn", (.04, .12, .08), 0),
    ("sedan", "car_parked_3", -7.0, 33.0, math.pi + .02, "silver", (.55, .57, .6), 0),
    ("sedan", "car_wreck_1", -5.0, 41.0, math.pi + .33, "grn2", (.12, .09, .06), 1.0),
    ("suv", "car_wreck_2", 6.8, 7.2 + 36.0, .12, "navy2", (.02, .04, .1), .8),
    ("sedan", "car_parked_4", -7.0, -58.0, math.pi, "white2", (.7, .7, .72), 0),
    ("suv", "car_far_1", -2.0, 70.0, math.pi, "black2", (.02, .02, .025), 0),
    ("sedan", "car_far_2", 2.2, -70.0, 0, "taxi2", (.9, .55, .02), 0),
    ("sedan", "car_far_3", 6.0, 96.0, 0, "red", (.3, .03, .03), 0),
    ("bus", "bus_1", 6.3, 47.0, 0.0, "bus", (.05, .18, .3), 0),
]
for kind, nm, x, y, h, key, rgb, dent in cars:
    z = 0.0
    body, wheels = make_car(kind, nm, cc, cm, cm.paint(key, (*rgb, 1)), (x, y, z), h, brake=("wait" in nm), dent=dent, seed=hash(nm) % 97)
    if nm.startswith("taxi"):
        bm = bmesh.new(); bm_box(bm, -.3, .3, -.1, .1, 1.45, 1.6, 0); me = bm_to_mesh(bm, "taxi_sign"); me.materials.append(cm.sign)
        t = obj(nm + "_roofsign", me, cc, (0, 0, 0)); t.parent = body

# ---------------- bus shelter (east sidewalk, faces the avenue)
glass = glass_pane_mat(); alu = M["pole"]
sh = bmesh.new(); gl = bmesh.new()
cx, cy = 10.9, 21.0
bm_box(sh, cx - 1.2, cx + 1.2, cy - 1.7, cy + 1.7, CURB_H + 2.55, CURB_H + 2.65)                 # roof
for sy in (-1.6, 1.6):
    for sx in (-1.15, 1.15): bm_box(sh, cx + sx - .04, cx + sx + .04, cy + sy - .04, cy + sy + .04, CURB_H, CURB_H + 2.55)
bm_box(sh, cx + .8, cx + 1.2, cy - 1.3, cy + 1.3, CURB_H + .45, CURB_H + .5)                      # bench
bm_box(gl, cx + 1.12, cx + 1.14, cy - 1.6, cy + 1.6, CURB_H + .1, CURB_H + 2.5)                   # back glass
bm_box(gl, cx - 1.14, cx + 1.14, cy - 1.62, cy - 1.6, CURB_H + .1, CURB_H + 2.5)                  # side glass
bm_box(gl, cx - 1.14, cx + 1.14, cy + 1.6, cy + 1.62, CURB_H + .1, CURB_H + 2.5)
me = bm_to_mesh(sh, "shelter_frame"); me.materials.append(alu); obj("BUS_SHELTER_frame", me, pc)
me = bm_to_mesh(gl, "shelter_glass"); me.materials.append(glass); obj("BUS_SHELTER_glass", me, pc)
ad = bmesh.new(); uvl = ad.loops.layers.uv.new("UVMap"); wrl = ad.faces.layers.float.new("wr")
vs = [ad.verts.new(p) for p in [(cx - 1.1, cy - 1.52, CURB_H + .7), (cx - 1.1, cy - .5, CURB_H + .7), (cx - 1.1, cy - .5, CURB_H + 2.0), (cx - 1.1, cy - 1.52, CURB_H + 2.0)]]
f = ad.faces.new(vs); f[wrl] = .31
for l, uv in zip(f.loops, [(0, 0), (1.2, 0), (1.2, 1), (0, 1)]): l[uvl].uv = uv
sg = bm_to_mesh(ad, "shelter_ad"); sg.materials.append(sign_mat("shelter_ad") if False else bpy.data.materials["arena_sign"]); obj("BUS_SHELTER_ad", sg, pc)

# ---------------- sidewalk furniture (assets via instancing + small procedural)
hyd = asset("fire_hydrant", ["fire_hydrant", "fire_hydrant_cap_01", "fire_hydrant_cap_02", "fire_hydrant_cap_03", "fire_hydrant_chain"])
bench = asset("painted_wooden_bench"); util = asset("utility_box_02"); barr = asset("concrete_road_barrier_02", ["concrete_road_barrier_02_LOD2"])
bags = asset("trashbag"); boxes = asset("cardboard_box_01"); barrel = asset("Barrel_01"); crate = asset("plastic_crate_01"); wet = asset("WetFloorSign_01")
ped = asset("street_lamp_01")
for i, (x, y, r) in enumerate([(8.7, 14.5, 0), (-8.7, -13.5, 3.14), (10.2, -9.9, 0), (-10.3, 10.4, 1)]):
    inst(hyd, f"HYDRANT_{i}", pc, (x, y, CURB_H), (0, 0, r), 1.0)
for i, (x, y, r) in enumerate([(11.9, 31.0, -1.57), (-11.9, -30.0, 1.57), (11.4, -26.0, -1.57)]):
    inst(bench, f"BENCH_{i}", pc, (x, y, CURB_H), (0, 0, r), 1.5)
for i, (x, y, r) in enumerate([(12.0, 12.9 + 6, 3.14), (-12.0, 15.0, 0), (12.0, -17.0, 3.14)]):
    inst(util, f"UTILITY_BOX_{i}", pc, (x, y, CURB_H), (0, 0, r + 1.57), 1.3)
for i, (x, y) in enumerate([(10.4, 5.5 + 3), (-10.4, -4.2 - 3), (12.1, -14.0), (-12.0, 24.0)]):
    inst(ped, f"PED_LAMP_{i}", pc, (x, y, CURB_H), (0, 0, R.uniform(0, 6)), 1.2)
binm = bin_mesh(M)
for i, (x, y) in enumerate([(9.0, 18.5), (-9.0, 14.0), (11.0, -12.4), (-9.2, -24.0), (9.2, 38.0)]):
    obj(f"BIN_{i}", binm, pc, (x, y, CURB_H), (0, 0, R.uniform(0, 6)))
# bollards + parking meters + newspaper boxes (merged)
fm = bmesh.new()
for x in (8.4,):
    for y in (-14.5, -15.0, 11.5, 12.0): bm_cyl(fm, x, y, CURB_H, CURB_H + .9, .06, 8)
for i in range(7):
    y = -46 + i * 4.4; x = 8.45
    bm_cyl(fm, x, y, CURB_H, CURB_H + 1.25, .035, 6); bm_box(fm, x - .1, x + .1, y - .06, y + .06, CURB_H + 1.2, CURB_H + 1.5)
for (x, y, r) in [(12.0, 8.9, 0), (12.0, 9.6, 0), (-12.0, -9.5, 0)]:
    bm_box(fm, x - .4, x - .0, y - .25, y + .25, CURB_H, CURB_H + 1.0)
me = bm_to_mesh(fm, "furniture"); me.materials.append(M["bin"]); obj("STREET_FURNITURE", me, pc)

# ---------------- construction closure + cones + barriers (cross street, east) and avenue far
for i in range(7):
    inst(barr, f"BARRIER_{i}", pc, (34.0 + 0.0, -7.0 + i * 1.56 * 1.0, 0.0), (0, 0, math.pi / 2), 1.0)
for i in range(5):
    inst(barr, f"BARRIER_B{i}", pc, (-6.0 + i * 1.57, 138.0, 0.0), (0, 0, 0 + R.uniform(-.04, .04)), 1.0)
cone = cone_mesh(M)
for i, (x, y) in enumerate([(30.0, -8.0), (30.5, -4), (30.0, 0), (30.5, 4), (30.0, 8), (-14.0, 17.0), (-13.0, 12.5), (4.8, -26.0), (5.5, 34.0)]):
    obj(f"CONE_{i}", cone, pc, (x, y, 0), (0, 0, R.uniform(0, 6)))
inst(wet, "WETFLOOR_SIGN_0", pc, (10.5, 4.0, CURB_H), (0, 0, .4), 1.6)

# ---------------- clutter at building lines: bags, boxes, crates, barrels
for i in range(18):
    side = R.choice([-1, 1]); along = R.uniform(-60, 60)
    if R.random() < .5: x, y = side * R.uniform(11.4, 12.3), along
    else: x, y = along, side * R.uniform(11.4, 12.3)
    if abs(x) < 9 and abs(y) < 9: continue
    src = R.choice([bags, bags, boxes, crate, barrel]); sc_ = {id(bags): 1.2, id(boxes): 1.2, id(crate): 1.4, id(barrel): 1.0}.get(id(src), 1)
    inst(src, f"CLUTTER_{i}", pc, (x, y, CURB_H), (0, 0, R.uniform(0, 6.28)), sc_)

# ---------------- litter: paper sheets, crumpled bits (single merged mesh with per-face random)
lb = bmesh.new(); wrl = lb.faces.layers.float.new("wr")
placed = 0
while placed < 220:
    x, y = R.gauss(0, 18), R.gauss(0, 18)
    if abs(x) > 60 or abs(y) > 60: continue
    on_walk = (abs(x) > 8.2 or abs(y) > 8.2) and (abs(x) < 12.4 or abs(y) < 12.4)
    if (abs(x) > 12.5 and abs(y) > 12.5): continue
    z = (CURB_H if on_walk else 0.0) + .006 + R.random() * .004
    w, d, rz = R.uniform(.12, .3), R.uniform(.1, .22), R.uniform(0, 6.28)
    cr, sr = math.cos(rz), math.sin(rz)
    pts = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    vs = [lb.verts.new((x + px * cr - py * sr, y + px * sr + py * cr, z + (.012 if (px > 0 and R.random() < .4) else 0))) for px, py in pts]
    f = lb.faces.new(vs); f[wrl] = R.random(); placed += 1
me = bm_to_mesh(lb, "litter"); me.materials.append(paper_mat()); obj("LITTER_paper", me, pc)

# ---------------- street trees (dark wet foliage) on sidewalks
leaf = lib.mat("tree_leaf", (.03, .08, .03), rough=.45)
trunk = lib.mat("tree_trunk", (.05, .04, .035), rough=.8)
for i, (x, y) in enumerate([(11.0, 30.0), (-11.0, 22.0), (11.0, -36.0), (-11.0, -44.0), (11.0, 62.0), (-11.0, 70.0)]):
    bt = bmesh.new(); bl = bmesh.new()
    tube(bt, (0, 0, 0), (0, 0, 4.2), .17, 8, 0, r2=.1)
    for k in range(7):
        a = R.uniform(0, 6.28); rr = R.uniform(0, 1.4)
        res = bmesh.ops.create_icosphere(bl, subdivisions=2, radius=R.uniform(1.0, 1.7))
        for v in res["verts"]: v.co += Vector((math.cos(a) * rr, math.sin(a) * rr, 5.4 + R.uniform(-.6, 1.8)))
    for v in bl.verts: v.co += Vector((R.uniform(-.14, .14), R.uniform(-.14, .14), R.uniform(-.14, .14)))
    m1 = bm_to_mesh(bt, f"trunk_{i}"); m1.materials.append(trunk); m2 = bm_to_mesh(bl, f"crown_{i}"); m2.materials.append(leaf)
    m2.shade_smooth()
    t1 = obj(f"TREE_{i}_trunk", m1, pc, (x, y, CURB_H)); t2 = obj(f"TREE_{i}_crown", m2, pc, (x, y, CURB_H))

# ---------------- steam cards (visible in every preset) at two manholes
sm = steam_mat()
for i, (x, y) in enumerate([(5.8, 3.5), (2.2, 9.5)]):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = math.cos(a) * 1.4, math.sin(a) * 1.4
        vs = [bm.verts.new((x - dx, y - dy, 0.05)), bm.verts.new((x + dx, y + dy, 0.05)), bm.verts.new((x + dx * 1.5, y + dy * 1.5, 5.0)), bm.verts.new((x - dx * 1.5, y - dy * 1.5, 5.0))]
        f = bm.faces.new(vs)
        for l, p in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uv].uv = p
    me = bm_to_mesh(bm, f"steam_{i}"); me.materials.append(sm)
    s_ = obj(f"STEAM_cards_{i}", me, pc); s_.visible_shadow = False
print("props:", len(pc.objects), "cars:", len(cc.objects))
save_checkpoint("arena_v03.blend")
