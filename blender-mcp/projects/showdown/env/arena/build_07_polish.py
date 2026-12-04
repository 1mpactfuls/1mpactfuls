"""Stage 7 (arena_v07 -> arena_v08): thinner cool-grey haze, HQ hero cars, clear aerial camera (ray-cast verified), wet-road reflections,
warm lamp glow, extra props near the action. DEST_* preserved. blender -b --factory-startup -t 3 --python build_07_polish.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_props import *
from arena_cars import *
from arena_cars2 import *
from mathutils import Vector as V
import layout
open_checkpoint("arena_v07.blend")
C = tree(); pc = C["props"]; cc = C["cars"]; dc = C["destructible"]; R = random.Random(81)
sc = bpy.context.scene
# ---------------- 1. haze: thinner, cool grey-blue; warm only near lamps ----------------
def set_vol(name, density_mul, color):
    o = bpy.data.objects.get(name)
    if not o: return
    for ms in o.material_slots:
        nt = ms.material.node_tree
        for n in nt.nodes:
            if n.type == 'PRINCIPLED_VOLUME':
                n.inputs['Color'].default_value = (*color, 1)
                if n.inputs['Density'].is_linked:
                    for l in nt.links:
                        if l.to_node == n and l.to_socket.name == 'Density':
                            mr = l.from_node
                            if mr.type == 'MAP_RANGE': mr.inputs[4].default_value *= density_mul
                else: n.inputs['Density'].default_value *= density_mul
set_vol("VOL_depth_haze", 0.30, (0.55, 0.62, 0.72)); set_vol("VOL_mist_hero", 0.30, (0.62, 0.7, 0.8)); set_vol("VOL_steam_0", 0.45, (0.82, 0.85, 0.9)); set_vol("VOL_steam_1", 0.45, (0.82, 0.85, 0.9))
for nm in ("VOL_avenue_rays", "VOL_ground_mist"): set_vol(nm, 0.3, (0.6, 0.68, 0.78))
# warm glow volumes local to the key lamps (tiny)
def vol_glow(name, cx, cy, cz, r):
    m = bpy.data.materials.new("glow_" + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (1.0, .66, .38, 1); pv.inputs["Density"].default_value = 0.035; pv.inputs["Anisotropy"].default_value = .5
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    bm = bmesh.new(); bm_box(bm, cx - r, cx + r, cy - r, cy + r, max(0, cz - r), cz + r, 0); me = bm_to_mesh(bm, name + "_mesh"); me.materials.append(m)
    o = obj(name, me, pc); o.display_type = 'WIRE'; o.visible_shadow = False; o.visible_glossy = False; return o
lamps = [o for o in bpy.data.objects if o.name.startswith("LAMP_pt_")]
lamps.sort(key=lambda o: (o.location.xy - V((0, -6))).length)
for i, lo in enumerate(lamps[:4]): vol_glow("VOL_lampglow_%d" % i, lo.location.x, lo.location.y, lo.location.z - 1.5, 2.6)
# ---------------- 2. HQ hero cars ----------------
for nm in ("car_hero_wreck", "car_hero_suv", "taxi_hero", "van_hero"):
    o = bpy.data.objects.get(nm)
    if not o: continue
    for ch in list(o.children_recursive): bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(o, do_unlink=True)
cm = CarMats(); M = HQMats(cm)
def hq(kind, nm, x, y, h, rgb, **kw):
    return make_car_hq(kind, nm, cc, M, paint_hq("hq_" + nm, (*rgb, 1)), (x, y, 0.0), h, **kw)[0]
hq("sedan", "car_hero_wreck", -6.2, 2.0, 0.95, (.04, .2, .22), dent=0.95, dent_zone="front", seed=4)
hq("suv", "car_hero_suv", 3.4, 3.6, 3.45, (.55, .05, .06))
tx = hq("sedan", "taxi_hero", 5.9, -12.5, 0.0, (.9, .62, .03), brake=True)
bm = bmesh.new(); bm_box(bm, -.3, .3, -.12, .12, 1.45, 1.62, 0); me = bm_to_mesh(bm, "taxi_sign2"); me.materials.append(cm.sign)
t = obj("taxi_hero_roofsign", me, cc, (0, 0, 0)); t.parent = tx
hq("van", "van_hero", -11.0, -2.3, -1.57, (.8, .8, .78))
# ---------------- 3. wet asphalt / road roughness ----------------
for mn in ("arena_road", "arena_pavement", "arena_kerb"):
    m = bpy.data.materials.get(mn)
    if not m or not m.use_nodes: continue
    nt = m.node_tree; pr = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    k = {"arena_road": 0.5, "arena_pavement": 0.65, "arena_kerb": 0.8}[mn]
    lk = [l for l in nt.links if l.to_socket == pr.inputs['Roughness']]
    if lk:
        src = lk[0].from_socket; nt.links.remove(lk[0])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = k; mu.use_clamp = True
        nt.links.new(src, mu.inputs[0]); mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.1
        nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], pr.inputs['Roughness'])
    else: pr.inputs['Roughness'].default_value = max(0.1, pr.inputs['Roughness'].default_value * k)
# ---------------- 4. warm lamp heads + glows ----------------
lm = bpy.data.materials.get("p_lamp")
if lm:
    for n in lm.node_tree.nodes:
        if n.type == 'EMISSION': n.inputs['Color'].default_value = (1.0, .72, .42, 1); n.inputs['Strength'].default_value = 60.0
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Color'].default_value = (1.0, .72, .42, 1); n.inputs['Emission Strength'].default_value = 60.0
for lo in lamps: lo.data.color = (1.0, .72, .44)
# ---------------- 5. more props near the action ----------------
def mk(name, bm, mat, loc, rot=(0, 0, 0)):
    me = bm_to_mesh(bm, name + "_mesh"); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); return obj(name, me, pc, loc, rot)
steel = simple_mat("prop_steel", (.45, .46, .5), rough=.35, metal=.9); yellow = simple_mat("prop_yellow", (.8, .6, .03), rough=.45)
refl = simple_mat("prop_reflective", (.9, .9, .8), rough=.2, emit=(.9, .85, .6), emit_str=.6); hyd = simple_mat("prop_hydrant", (.5, .04, .03), rough=.35)
orange = simple_mat("prop_cone", (1, .25, .02), rough=.5); white = simple_mat("prop_white", (.85, .85, .85), rough=.5); signb = simple_mat("prop_sign_blue", (.02, .12, .4), rough=.4, emit=(.05, .2, .6), emit_str=1.2)
def cylz(bm, cx, cy, z0, z1, r, seg=16, mat=0, r2=None):
    bot = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
    rt = r if r2 is None else r2
    top = [bm.verts.new((cx + rt * math.cos(2 * math.pi * i / seg), cy + rt * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg; f = bm.faces.new((bot[i], bot[j], top[j], top[i])); f.material_index = mat
    bm.faces.new(top[::-1]); bm.faces.new(bot)
for i, (bx, by) in enumerate(((-3.0, -8.0), (-2.2, -8.0), (-1.4, -8.0), (7.6, -3.0), (7.6, -1.8), (7.6, -0.6), (-7.4, 3.6), (-7.4, 4.8))):
    bm = bmesh.new(); cylz(bm, 0, 0, 0, .85, .075, 14); cylz(bm, 0, 0, .85, .9, .08, 14); cylz(bm, 0, 0, .6, .68, .077, 14)
    mk("PROP_bollard_%d" % i, bm, steel, (bx, by, CURB_H if abs(bx) > 7 else 0.0))
for i, (hx, hy) in enumerate(((7.0, -6.8), (-7.1, -0.9))):
    bm = bmesh.new(); cylz(bm, 0, 0, 0, .55, .1, 14); cylz(bm, 0, 0, .55, .62, .12, 14); cylz(bm, 0, 0, .62, .72, .09, 12, 0, r2=.02)
    for sx in (-1, 1): bm_box(bm, sx * .16 - .04, sx * .16 + .04, -.04, .04, .36, .44, 0)
    bm_box(bm, -.04, .04, -.15, -.07, .36, .44, 0)
    mk("PROP_hydrant_%d" % i, bm, hyd, (hx, hy, CURB_H))
for i in range(9):
    bm = bmesh.new(); cylz(bm, 0, 0, 0, .03, .22, 4); cylz(bm, 0, 0, .03, .68, .13, 14, 0, r2=.025); cylz(bm, 0, 0, .3, .44, .095, 14, 0, r2=.07)
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if (.3 < c.z < .44 and len(f.verts) == 4) else 0
    me = bm_to_mesh(bm, "cone_m%d" % i); me.materials.append(orange); me.materials.append(white); me.shade_smooth()
    ang = R.uniform(0, 6.28); cx, cy = 1.0 + 2.2 * math.cos(ang) + R.uniform(-2, 2), -4.5 + 2.4 * math.sin(ang) + R.uniform(-1.5, 1.5)
    obj("PROP_cone_%d" % i, me, pc, (cx, cy, 0.0), (R.uniform(-.05, .05), R.uniform(-.05, .05), R.uniform(0, 6.28)))
for i, (sx_, sy_, rz) in enumerate(((6.9, 2.2, 3.14), (-7.5, -6.5, 0.2), (7.2, -9.5, 3.0))):
    bm = bmesh.new(); cylz(bm, 0, 0, 0, 2.4, .035, 8)
    bm_box(bm, -.38, .38, -.02, .02, 2.0, 2.6, 1)
    me = bm_to_mesh(bm, "signpost_%d" % i); me.materials.append(steel); me.materials.append(signb); me.shade_smooth()
    for f in me.polygons:
        if f.center.z > 2.0 and abs(f.normal.y) > .9: f.material_index = 1
    obj("PROP_sign_%d" % i, me, pc, (sx_, sy_, CURB_H), (0, 0, rz))
for i in range(40):   # extra litter near the action
    cx, cy = R.uniform(-8, 8), R.uniform(-12, 6); bm = bmesh.new(); w, h = R.uniform(.06, .2), R.uniform(.08, .25)
    bm_box(bm, -w / 2, w / 2, -h / 2, h / 2, 0, .002, 0); me = bm_to_mesh(bm, "paper2_%d" % i); me.materials.append(paper_mat())
    obj("LITTER_b_%02d" % i, me, pc, (cx, cy, 0.0035), (R.uniform(-.08, .08), R.uniform(-.08, .08), R.uniform(0, 6.28)))
# ---------------- 6. CAM_aerial: ray-cast verified establishing shot ----------------
dg = bpy.context.evaluated_depsgraph_get(); ca = bpy.data.objects["CAM_aerial"]; ca.data.lens = 28
ground = {o.name for o in bpy.data.collections["ARENA_ground"].all_objects} | {"far_ground"}
def probe(loc, tgt, lens=28):
    q = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y'); worst = 1e9; hits = []
    th = (36 / 2) / lens
    for u in (-1, -.5, 0, .5, 1):
        for v in (-1, -.5, 0, .5, 1):
            d = (q @ V((u * th, v * th * 9 / 16, -1))).normalized()
            ok, hl, hn, hi, ho, hm = sc.ray_cast(dg, V(loc), d, distance=900)
            if ok and ho.name not in ground and ho.type == 'MESH' and not ho.name.startswith('VOL_'): worst = min(worst, (hl - V(loc)).length); hits.append((ho.name, round((hl - V(loc)).length, 1)))
    return worst, hits
best = None
for x in (-10, -4, 0, 4, 10):
    for y in (-110, -95, -80, -66):
        for z in (30, 38, 46, 56):
            w_, h_ = probe((x, y, z), (0, -2, 3))
            sc_ = min(w_, 120) - 0.15 * abs(x) - 0.1 * abs(y + 85) + 0.25 * min(z, 40)
            if best is None or sc_ > best[0]: best = (sc_, (x, y, z), w_, h_)
print("AERIAL best", best[1], "min nonground hit", round(best[2], 1), best[3][:4])
ca.location = best[1]; ca.rotation_euler = (V((0, -2, 3)) - V(best[1])).to_track_quat('-Z', 'Y').to_euler()
print("objects", len(bpy.data.objects))
save_checkpoint("arena_v08.blend")
