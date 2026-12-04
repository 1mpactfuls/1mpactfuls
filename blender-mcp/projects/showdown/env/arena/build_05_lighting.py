"""Step 5: dusk colour script. World sky (HDRI above the horizon, warm procedural glow below, NO world volume), sun, cool rims,
practical lights (limited shadow casters), local volumes (god-rays + ground mist), review cameras. -> arena.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_props import *
import render_presets as RP

open_checkpoint("arena_v04.blend" if os.path.exists(OUT + "arena_v04.blend") else "arena_v03.blend")
C = tree(); lc = C["lights"]; sc = bpy.context.scene
for o in list(lc.objects): bpy.data.objects.remove(o, do_unlink=True)

# ---------------- world
w = sc.world
nt = w.node_tree; nt.nodes.clear()
N, L = nt.nodes.new, nt.links.new
tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(30))
env = N("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load("/tmp/blender-projects/showdown/assets/hdri/the_sky_is_on_fire_2k.hdr", check_existing=True)
L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0])
sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])
nrm = N("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L(tc.outputs["Generated"], nrm.inputs[0])
sep2 = N("ShaderNodeSeparateXYZ"); L(nrm.outputs[0], sep2.inputs[0])
def M_(op, a, b=None, clamp=False):
    n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L(v, n.inputs[i])
    return n.outputs[0]
el = sep2.outputs[2]
mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L(el, mr.inputs[0]); mr.inputs[1].default_value = .05; mr.inputs[2].default_value = .30
# azimuth glow toward +Y
g = M_("POWER", M_("MAXIMUM", sep2.outputs[1], 0.0), 3.0)
gm = N("ShaderNodeMix"); gm.data_type = "RGBA"; L(g, gm.inputs[0]); gm.inputs[6].default_value = (.34, .27, .42, 1); gm.inputs[7].default_value = (1.7, .62, .24, 1)
# glow fades as we climb from the horizon
hz = M_("SUBTRACT", 1.0, M_("MULTIPLY", el, 2.2, clamp=False), clamp=True)
hm = N("ShaderNodeMix"); hm.data_type = "RGBA"; L(hz, hm.inputs[0]); hm.inputs[6].default_value = (.22, .22, .38, 1); L(gm.outputs[2], hm.inputs[7])
fm = N("ShaderNodeMix"); fm.data_type = "RGBA"; L(mr.outputs[0], fm.inputs[0]); L(hm.outputs[2], fm.inputs[6]); L(env.outputs[0], fm.inputs[7])
bg = N("ShaderNodeBackground"); bg.inputs["Strength"].default_value = .62
wo = N("ShaderNodeOutputWorld"); L(fm.outputs[2], bg.inputs[0]); L(bg.outputs[0], wo.inputs[0])
w.mist_settings.start = 12; w.mist_settings.depth = 520; w.mist_settings.falloff = "QUADRATIC"

# ---------------- helpers
def mk(kind, name, loc, energy, color, size=None, rot=None, shadow=False, spot=None, blend=.5, radius=.1, target=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color; ld.use_shadow = shadow
    if kind == "SPOT": ld.spot_size = math.radians(spot or 120); ld.spot_blend = blend
    if kind == "AREA": ld.shape = "RECTANGLE"; ld.size, ld.size_y = size
    if kind in ("POINT", "SPOT"): ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); lc.objects.link(o); o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if rot is not None: o.rotation_euler = rot
    return o

# ---------------- sun: low, warm, down the avenue from +Y
sd = Vector((.16, .98, .11)).normalized()
sun = bpy.data.lights.new("SUN_dusk", "SUN"); sun.energy = 3.2; sun.color = (1.0, .52, .22); sun.angle = math.radians(2.0); sun.use_shadow = True
so = bpy.data.objects.new("SUN_dusk", sun); lc.objects.link(so); so.location = (0, 400, 60); so.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
# cool fills / rims (shadow casters only here, around the action area)
mk("AREA", "RIM_cool_L", (-20, -16, 13), 2600, (.4, .6, 1.0), (7, 7), shadow=True, target=(0, 0, 1.5))
mk("AREA", "RIM_cool_R", (24, 10, 15), 2200, (.35, .55, 1.0), (7, 7), shadow=False, target=(0, 0, 1.5))
mk("AREA", "FILL_sky", (0, -30, 25), 1800, (.5, .62, .95), (30, 14), shadow=False, target=(0, 0, 0))

# ---------------- streetlights: spots (3 nearest cast shadows, rest don't)
lamps = lamp_positions(); lamps_sorted = sorted(range(len(lamps)), key=lambda i: lamps[i][0] ** 2 + lamps[i][1] ** 2)
nshadow = 0; nreal = 0
for rank, i in enumerate(lamps_sorted):
    x, y, ax, ay = lamps[i]; d = (x * x + y * y) ** .5
    hx, hy = x + ax * 2.6, y + ay * 2.6
    pos = (hx, hy, CURB_H + 9.0)
    if d < 70:
        sh = rank < 3
        mk("SPOT", f"LAMP_spot_{i:02d}", pos, 3600 if sh else 2600, (1.0, .66, .36), spot=135, blend=.6, radius=.25, shadow=sh, target=(hx, hy, 0))
    elif d < 190:
        mk("POINT", f"LAMP_pt_{i:02d}", pos, 3200, (1.0, .66, .36), radius=.5, shadow=False)
# ---------------- storefront spill (warm area lights, no shadows)
for i, (x, y, tx) in enumerate([(12.2, 16, -1), (12.2, 28, -1), (12.2, -18, -1), (12.2, -30, -1), (-12.2, 16, 1), (-12.2, 28, 1), (-12.2, -18, 1), (-12.2, -30, 1)]):
    mk("AREA", f"STORE_spill_{i}", (x + tx * .6, y, 2.6), 520, (1.0, .72, .42), (6, 2.6), rot=(math.pi / 2, 0, math.pi / 2 * (1 if tx < 0 else -1) * -1 + (math.pi if tx < 0 else 0) * 0))
for i, (x, y, ty) in enumerate([(16, 12.2, -1), (30, 12.2, -1), (-16, 12.2, -1), (-30, 12.2, -1), (16, -12.2, 1), (-18, -12.2, 1)]):
    mk("AREA", f"STORE_spill_c{i}", (x, y + ty * .6, 2.6), 480, (1.0, .74, .45), (6, 2.6), target=(x, y + ty * 8, .3))
# fix orientation of the avenue-facing spill lights: aim at the road
for o in lc.objects:
    if o.name.startswith("STORE_spill_") and not o.name.startswith("STORE_spill_c"):
        o.rotation_euler = (Vector((-math.copysign(1, o.location.x) * 8, 0, -2.3))).to_track_quat("-Z", "Y").to_euler()
# ---------------- traffic signal glow (red on the avenue, green on the cross street), car lights
for i, (px, py) in enumerate(SIGNAL_POSTS):
    red = i in (0, 3)
    mk("POINT", f"SIG_glow_{i}", (px - (px / abs(px)) * 2.0, py, 5.3), 120, (1, .05, .03) if red else (.15, 1, .4), radius=.15)
for nm, loc, tgt in [("HEAD_S1", (-1.5, 15.2, .65), (-1.5, 6, 0)), ("HEAD_S1b", (-2.7, 15.2, .65), (-2.7, 6, 0)), ("HEAD_N1", (1.7, -14.7, .65), (1.7, -4, 0)), ("HEAD_N1b", (2.7, -14.7, .65), (2.7, -4, 0))]:
    mk("SPOT", "CAR_" + nm, loc, 450, (1, .95, .82), spot=50, blend=.5, radius=.1, target=tgt)
# ---------------- local volumes: god-ray box down the avenue, low ground mist; world stays volume-free
def vol_box(name, c, size, density, aniso, color, noise_scale=0.0):
    bm = bmesh.new(); bm_box(bm, -size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2, 0, size[2])
    me = bm_to_mesh(bm, name); m, nb, out = new_mat(name + "_mat")
    pv = nb.n("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Anisotropy"].default_value = aniso
    if noise_scale:
        n, _ = nb.noise(nb.pos(), scale=noise_scale, detail=2.0)
        pv.inputs["Density"].default_value = density
        d = nb.lerp(n, .5, 1.5) * density; nb.put(pv.inputs["Density"], d)
    else:
        pv.inputs["Density"].default_value = density
    nb.L(pv.outputs[0], out.inputs["Volume"])
    me.materials.append(m)
    o = obj(name, me, lc, c); o.display_type = "BOUNDS"; o.visible_shadow = False
    return o
vol_box("VOL_avenue_rays", (0, 40, 0), (30, 220, 30), .0075, .6, (1.0, .85, .7), .08)
vol_box("VOL_ground_mist", (0, 0, 0), (70, 100, 2.8), .035, .3, (.8, .85, 1.0), .15)

# ---------------- review cams + scene defaults
ensure_cams(C)
e = sc.eevee
e.shadow_pool_size = "1024"; e.use_volume_custom_range = True; e.volumetric_start = .1; e.volumetric_end = 260
sc.view_settings.exposure = -.3
RP.preview(sc)
sc.camera = bpy.data.objects["CAM_avenue"]
save_checkpoint("arena_v05.blend")
save_checkpoint("arena.blend")
