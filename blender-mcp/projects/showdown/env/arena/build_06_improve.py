"""Stage 6 (arena_v05 -> arena_v07): fix the dark road rectangle (= the empty DEST_slab hole, now filled with Voronoi chunks),
re-place CAM_aerial, local haze volumes, hero cars (+1 damaged), debris/litter/puddles, destructible set pieces.
blender -b --factory-startup -t 3 --python build_06_improve.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_props import *
from arena_cars import *
from mathutils import Vector as V
import layout
open_checkpoint("arena_v05.blend")
C = tree(); pc = C["props"]; cc = C["cars"]; dc = C["destructible"]
R = random.Random(61)
def mat_get(n): return bpy.data.materials.get(n)

# ------------------------------------------------------------------ 1. DEST_slab: Voronoi chunks filling the road hole (intact + visible)
road_m = mat_get("arena_road")
x0, x1, y0, y1 = layout.DEST_SLAB
seeds = []
n = 5
for i in range(n):
    for j in range(n):
        seeds.append(V((x0 + (i + .5 + R.uniform(-.38, .38)) * (x1 - x0) / n, y0 + (j + .5 + R.uniform(-.38, .38)) * (y1 - y0) / n, -.25)))
cells = voronoi_cells((x0, x1, y0, y1, -.5, 0.0), seeds, margin=0.0015)
slab_root = bpy.data.objects.new("DEST_slab", None); dc.objects.link(slab_root)
slab_root["destructible"] = "pre-fractured road slab; chunks are rigid-body ready (origin at centroid); intact by default"
for i, (c, vs) in enumerate(cells):
    me = hull_mesh("slab_chunk_%02d" % i, vs)
    me.materials.append(road_m)
    planar_uv(me, 1.0, "XY")
    o = obj("DEST_slab_%02d" % i, me, dc, tuple(c)); o.parent = slab_root
    o["chunk"] = i
print("slab chunks", len(cells))

# ------------------------------------------------------------------ 2. cameras: aerial establishing shot over the intersection
ca = bpy.data.objects["CAM_aerial"]
ca.location = (6.0, -88.0, 41.0); ca.data.lens = 30
tgt = V((0.0, -2.0, 4.0)); ca.rotation_euler = (tgt - V(ca.location)).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ 3. haze volumes (local, budget-friendly)
def vol_mat(name, density, color, aniso=0.4, noise=None, height=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Anisotropy"].default_value = aniso
    d = density
    if noise:
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = noise; nz.inputs["Detail"].default_value = 3
        mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[1].default_value = 0.35; mp.inputs[2].default_value = 0.75; mp.inputs[4].default_value = density
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], mp.inputs[0]); nt.links.new(mp.outputs[0], pv.inputs["Density"])
    else:
        pv.inputs["Density"].default_value = d
    nt.links.new(pv.outputs[0], out.inputs["Volume"]); return m
def vol_box(name, x0, x1, y0, y1, z0, z1, m):
    bm = bmesh.new(); bm_box(bm, x0, x1, y0, y1, z0, z1, 0); me = bm_to_mesh(bm, name + "_mesh"); me.materials.append(m)
    o = obj(name, me, pc); o.display_type = 'WIRE'; o.visible_shadow = False; o.visible_glossy = False; return o
vol_box("VOL_depth_haze", -26, 26, -210, 40, 0.0, 30, vol_mat("haze_depth", 0.0026, (1.0, .72, .55), .5, noise=0.05))
vol_box("VOL_mist_hero", -14, 14, -16, 10, 0.0, 1.8, vol_mat("haze_mist_hero", 0.022, (.75, .82, 1.0), .3, noise=0.45))
for i, (mx, my) in enumerate(((5.8, 3.5), (-1.5, -8.5))):
    vol_box("VOL_steam_%d" % i, mx - 1.4, mx + 1.4, my - 1.4, my + 1.4, 0.0, 3.8, vol_mat("haze_steam_%d" % i, 0.22, (.9, .9, .95), .2, noise=1.8))

# ------------------------------------------------------------------ 4. cars
cm = CarMats()
def add_car(kind, nm, x, y, h, rgb, key, **kw):
    body, wheels = make_car(kind, nm, cc, cm, cm.paint(key, (*rgb, 1)), (x, y, 0.0), h, seed=hash(nm) % 97, **kw)
    return body
add_car("sedan", "car_hero_wreck", -6.2, 2.0, 0.95, (.04, .2, .22), "teal_wreck", dent=0.95, dent_zone="front")
add_car("suv", "car_hero_suv", 3.4, 3.6, 3.45, (.55, .05, .06), "red_suv")
tx = add_car("sedan", "taxi_hero", 5.9, -12.5, 0.0, (.9, .62, .03), "taxi_hero", brake=True)
bm = bmesh.new(); bm_box(bm, -.3, .3, -.1, .1, 1.45, 1.6, 0); me = bm_to_mesh(bm, "taxi_sign2"); me.materials.append(cm.sign)
t = obj("taxi_hero_roofsign", me, cc, (0, 0, 0)); t.parent = tx
add_car("van", "van_hero", -11.0, -2.3, -1.57, (.8, .8, .78), "van_white")
# destructible car (intact + wrecked variant hidden)
dx, dy, dh = layout.DEST_CAR
dcar = add_car("sedan", "DEST_car", dx + 0.0, dy, 0.0, (.1, .25, .5), "dest_blue", separate_wheels=True)
for o in [bpy.data.objects[k] for k in ("DEST_car",)] + [w for w in bpy.data.objects if w.name.startswith("DEST_car_wheel")]:
    for uc in list(o.users_collection): uc.objects.unlink(o)
    dc.objects.link(o)
wreck = add_car("sedan", "DEST_car_wreck", dx, dy, 0.0, (.1, .25, .5), "dest_blue", dent=1.0, dent_zone="front", seed=5) if False else None
wb, ww = make_car("sedan", "DEST_car_wreck", dc, cm, cm.paint("dest_blue", (.1, .25, .5, 1)), (dx, dy, 0.0), 0.0, dent=1.1, dent_zone="rear", seed=9)
wb.hide_render = True; wb.hide_viewport = True
for w in ww: w.hide_render = True; w.hide_viewport = True

# ------------------------------------------------------------------ 5. debris, litter, puddles
def hull_chunk(name, center, size, mat, coll, seed):
    rr = random.Random(seed); pts = []
    for _ in range(12):
        v = V((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))); pts.append(V((v.x * size[0], v.y * size[1], abs(v.z) * size[2])))
    me = hull_mesh(name, pts); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    return obj(name, me, coll, center, (rr.uniform(-.3, .3), rr.uniform(-.3, .3), rr.uniform(0, 6.28)))
rubble_m = simple_mat("arena_rubble", (.22, .22, .23), rough=.92)
asph_m = simple_mat("arena_asphalt_chunk", (.05, .05, .055), rough=.85)
glass_m = simple_mat("arena_glass_shard", (.75, .85, .9), rough=.03, coat=1.0, ior=1.5)
can_m = simple_mat("arena_can", (.7, .12, .1), rough=.3, metal=.9)
can2_m = simple_mat("arena_can2", (.65, .66, .7), rough=.25, metal=.95)
skid_m = simple_mat("arena_skid", (.012, .012, .013), rough=.75)
puddle_m = simple_mat("arena_puddle", (.012, .015, .02), rough=.025, coat=1.0, ior=1.33)
oil_m = simple_mat("arena_oil", (.02, .015, .03), rough=.06, coat=1.0)
wreck_c = V((-6.2, 2.0, 0))
for i in range(26):    # rubble + broken asphalt chunks near the wreck and the slab edge
    a = R.uniform(0, 6.28); r = R.uniform(.8, 4.5); cx, cy = wreck_c.x + math.cos(a) * r, wreck_c.y + math.sin(a) * r
    s = R.uniform(.05, .22)
    hull_chunk("DEBRIS_rubble_%02d" % i, (cx, cy, 0.0), (s, s * R.uniform(.6, 1.2), s * .55), rubble_m if i % 3 else asph_m, pc, 100 + i)
for i in range(7):     # slab edge chunks around the repaired hole
    a = R.uniform(0, 6.28); cx, cy = 4.4 * math.cos(a) * 1.0, 4.4 * math.sin(a)
    hull_chunk("DEBRIS_slab_%02d" % i, (R.uniform(-4.6, 4.6), R.choice((-4.5, 4.5)), 0.0), (R.uniform(.15, .35), R.uniform(.1, .25), .08), asph_m, pc, 300 + i)
for i in range(60):    # glass shards around the wreck
    a = R.uniform(0, 6.28); r = R.uniform(.5, 3.0); cx, cy = wreck_c.x + math.cos(a) * r + 1.0, wreck_c.y + math.sin(a) * r - 0.5
    bm = bmesh.new(); s = R.uniform(.025, .09)
    vs = [bm.verts.new((R.uniform(-s, s), R.uniform(-s, s), 0)) for _ in range(3)]
    try: bm.faces.new(vs)
    except Exception: pass
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.004) if bm.faces else None
    me = bm_to_mesh(bm, "shard_%d" % i); me.materials.append(glass_m)
    obj("DEBRIS_glass_%02d" % i, me, pc, (cx, cy, 0.003), (R.uniform(-.1, .1), R.uniform(-.1, .1), R.uniform(0, 6.28)))
for i in range(34):    # paper litter + cans
    cx, cy = R.uniform(-11, 11), R.uniform(-16, 9)
    if i < 22:
        bm = bmesh.new(); w, h = R.uniform(.1, .26), R.uniform(.12, .3)
        bm_box(bm, -w / 2, w / 2, -h / 2, h / 2, 0, .002, 0); me = bm_to_mesh(bm, "paper_%d" % i); me.materials.append(paper_mat())
        obj("LITTER_sheet_%02d" % i, me, pc, (cx, cy, 0.003), (R.uniform(-.08, .08), R.uniform(-.08, .08), R.uniform(0, 6.28)))
    else:
        bm = bmesh.new(); bm_cyl(bm, 0, 0, 0, .12, .033, 10, 0); me = bm_to_mesh(bm, "can_%d" % i); me.materials.append(can_m if i % 2 else can2_m)
        o = obj("LITTER_can_%02d" % i, me, pc, (cx, cy, .033), (1.5708, 0, R.uniform(0, 6.28)))
def blob(name, cx, cy, rx, ry, z, m, seed, n=28, lump=.28):
    rr = random.Random(seed); bm = bmesh.new()
    ph = [rr.uniform(0, 6.28) for _ in range(3)]
    ring = []
    for k in range(n):
        a = 2 * math.pi * k / n; f = 1 + lump * (math.sin(2 * a + ph[0]) * .5 + math.sin(3 * a + ph[1]) * .35 + math.sin(5 * a + ph[2]) * .15)
        ring.append(bm.verts.new((cx + math.cos(a) * rx * f, cy + math.sin(a) * ry * f, z)))
    f_ = bm.faces.new(ring)
    if f_.normal.z < 0: f_.normal_flip()
    me = bm_to_mesh(bm, name + "_mesh"); me.materials.append(m); return obj(name, me, pc)
pud = [(-1.6, -6.5, 2.6, 1.3), (1.8, -11.0, 1.8, 1.0), (-4.8, -3.8, 1.5, 0.9), (4.0, -1.0, 2.1, 1.1), (-2.0, 5.5, 2.4, 1.2), (6.0, 7.5, 1.4, .8),
       (0.4, -2.2, 1.0, .6), (-7.0, -10.0, 1.8, .9), (2.8, -20.0, 2.6, 1.0), (-1.0, -15.0, 1.4, .7), (5.0, 8.5, 1.0, .5), (-5.5, 0.8, 1.2, .7), (1.8, 2.5, 0.9, .5), (-3.3, -9.0, 1.2, .6)]
for i, (px, py, rx, ry) in enumerate(pud): blob("PUDDLE_%02d" % i, px, py, rx, ry, 0.0045, puddle_m, 500 + i)
blob("OIL_stain_wreck", -4.9, 1.0, 1.1, .7, 0.0042, oil_m, 600, lump=.4)
for i, (sx, sy, sh) in enumerate(((-4.9, -3.2, 1.24), (-4.1, -3.2, 1.24))):   # skid marks leading to the wreck
    bm = bmesh.new(); bm_box(bm, -.1, .1, 0, 5.2, 0, .0015, 0); me = bm_to_mesh(bm, "skid_%d" % i); me.materials.append(skid_m)
    obj("SKID_%d" % i, me, pc, (sx, sy, 0.0035), (0, 0, sh - 0.9))
# street-furniture clutter near the action: boxes, bags, crates, barrel, sign
def src(n): return bpy.data.collections.get("SRC_" + n)
place = [("cardboard_box_01", (-7.2, -2.0), .4, 1.4), ("cardboard_box_01", (-7.6, -2.6), 1.2, 1.2), ("trashbag", (-6.9, -3.2), 2.0, 1.3), ("trashbag", (7.6, -6.0), 0.5, 1.2),
         ("plastic_crate_01", (7.3, -5.4), 0.8, 1.6), ("Barrel_01", (-7.0, 6.5), 0.0, 1.2), ("WetFloorSign_01", (1.2, -6.0), 0.9, 1.7), ("cardboard_box_01", (7.1, 5.2), .2, 1.3),
         ("trashbag", (-4.4, 7.0), 1.1, 1.3), ("cardboard_box_01", (-2.8, -1.8), 2.3, 1.0), ("plastic_crate_01", (3.6, -4.8), 1.9, 1.5)]
for i, (nm, (px, py), rz, sc_) in enumerate(place):
    s = src(nm)
    if s: inst(s, "SCENE_%s_%02d" % (nm, i), pc, (px, py, 0.0 if abs(px) < 8.0 and abs(py) < 8.0 else CURB_H), (0, 0, rz), sc_)

# ------------------------------------------------------------------ 6. destructible set pieces (hidden unless noted)
# DEST_glass: pre-fractured storefront pane (Voronoi shards)
gx, gy0, gy1, gz0, gz1 = 12.55, 14.0, 18.0, 0.35, 3.1
gseeds = [V((gx, gy0 + (i + .5 + R.uniform(-.4, .4)) * (gy1 - gy0) / 6, gz0 + (j + .5 + R.uniform(-.4, .4)) * (gz1 - gz0) / 5)) for i in range(6) for j in range(5)]
gcells = voronoi_cells((gx - .006, gx + .006, gy0, gy1, gz0, gz1), gseeds, margin=0.001)
groot = bpy.data.objects.new("DEST_glass", None); dc.objects.link(groot); groot["destructible"] = "pre-fractured storefront glass (hidden)"
for i, (c, vs) in enumerate(gcells):
    me = hull_mesh("glass_shard_%02d" % i, vs); me.materials.append(mat_get("shelter_glass") or glass_m)
    o = obj("DEST_glass_%02d" % i, me, dc, tuple(c)); o.parent = groot; o.hide_render = True; o.hide_viewport = True
groot.hide_render = True; groot.hide_viewport = True
# DEST_lamp: lamp post with a snap point (intact visible, broken variant hidden)
Mp = dict(pole=mat_get("p_pole"), lamp=mat_get("p_lamp"), housing=mat_get("p_housing"))
sl_mesh, lamp_head = streetlight_mesh(Mp)
lx, ly = DEST_LAMP_XY
lamp = obj("DEST_lamp", sl_mesh, dc, (lx, ly, CURB_H), (0, 0, 0)); lamp["lamp_head"] = lamp_head
snap = bpy.data.objects.new("DEST_lamp_snap", None); snap.location = (lx, ly, CURB_H + 1.2); snap.empty_display_type = 'ARROWS'; dc.objects.link(snap)
top = obj("DEST_lamp_broken_top", sl_mesh, dc, (lx + 2.0, ly - 0.4, CURB_H + 0.4), (0.0, 1.35, 0.3)); top.hide_render = True; top.hide_viewport = True
bm = bmesh.new(); bm_cyl(bm, 0, 0, 0, 1.2, .2, 12, 0); me = bm_to_mesh(bm, "lamp_stump"); me.materials.append(Mp["pole"])
stump = obj("DEST_lamp_stump", me, dc, (lx, ly, CURB_H)); stump.hide_render = True; stump.hide_viewport = True
print("objects", len(bpy.data.objects))
save_checkpoint("arena_v07.blend")
