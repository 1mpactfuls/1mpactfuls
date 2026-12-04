"""Final arena stills (Eevee, final preset + light culling). One camera per call keeps each Blender call < 9 min.
xvfb-run -a -s "-nolisten tcp" blender -b arena_v06.blend --gpu-backend opengl -t 3 --factory-startup --python render_final.py -- --cam hero_low --out /tmp/.../x.png [--res 1280x720] [--samples 32] [--char] [--vol 1]"""
import sys, os, time, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_lib import *
import render_presets as RP
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
sc = bpy.context.scene
cam = bpy.data.objects["CAM_" + arg("--cam")]; sc.camera = cam
RP.final(sc)
w, h = map(int, arg("--res", "1280x720").split("x")); sc.render.resolution_x, sc.render.resolution_y = w, h
sc.eevee.taa_render_samples = int(arg("--samples", "32"))
sc.render.use_motion_blur = False
if "--cheap" in a:
    sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 2
    try: sc.eevee.ray_tracing_options.resolution_scale = "4"
    except Exception as ex: print("rt", ex)
sc.eevee.volumetric_samples = int(arg("--volsamples", "48")); sc.eevee.volumetric_tile_size = arg("--tile", "4")
if arg("--vol", "1") == "0":
    for o in bpy.data.objects:
        if o.name.startswith("VOL_"): o.hide_render = True
for hn in filter(None, arg("--hide", "").split(",")):
    for o in bpy.data.objects:
        if o.name.startswith(hn): o.hide_render = True
# light culling for the CPU budget: far lights lose shadows / render contribution
cp = cam.matrix_world.translation; nshadow = 0; nhid = 0
for o in bpy.data.objects:
    if o.type != 'LIGHT': continue
    d = (o.matrix_world.translation - cp).length
    if d > 140 and o.data.type in ('POINT', 'SPOT'): o.hide_render = True; nhid += 1
    elif d > 45 and o.data.type in ('POINT', 'SPOT', 'AREA') and not o.name.startswith(("SUN", "FILL", "RIM")):
        o.data.use_shadow = False; nshadow += 1
print("lights: shadows off", nshadow, "hidden", nhid, flush=True)
if "--char" in a:
    CAPF = arg("--capfile", "/tmp/blender-projects/showdown/characters/captain_america/cap_v09.blend")
    with bpy.data.libraries.load(CAPF) as (src, dst): dst.collections = ["CH_captain_america"]
    ch = dst.collections[0]; sc.collection.children.link(ch)
    px, py, th = float(arg("--cx", "2.0")), float(arg("--cy", "-4.6")), float(arg("--cyaw", "0.67"))
    rig = [o for o in ch.all_objects if o.type == 'ARMATURE'][0]
    rig.location = (px, py, 0.031); rig.rotation_euler = (0, 0, th)
    # character-only fill so it reads against the dusk street
    ld = bpy.data.lights.new("CH_rim", 'AREA'); ld.energy = 900; ld.size = 3; ld.color = (.75, .85, 1.0); ld.use_shadow = False; ld.volume_factor = 0.0
    lo = bpy.data.objects.new("CH_rim", ld); sc.collection.objects.link(lo); lo.location = (px - 3.0, py + 4.0, 3.2)
    c = lo.constraints.new('TRACK_TO'); c.target = rig; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    ld2 = bpy.data.lights.new("CH_key", 'AREA'); ld2.energy = 700; ld2.size = 2.5; ld2.color = (1.0, .82, .65); ld2.use_shadow = False; ld2.volume_factor = 0.0
    lo2 = bpy.data.objects.new("CH_key", ld2); sc.collection.objects.link(lo2); lo2.location = (px + 3.0, py - 3.5, 2.6)
    c2 = lo2.constraints.new('TRACK_TO'); c2.target = rig; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
out = arg("--out"); os.makedirs(os.path.dirname(out), exist_ok=True)
sc.render.filepath = out
t = time.time(); bpy.ops.render.render(write_still=True); dt = round(time.time() - t, 1)
print("RENDERED", arg("--cam"), dt, "s", flush=True)
tf = os.path.dirname(out) + "/arena_timings.json"; d = json.load(open(tf)) if os.path.exists(tf) else {}
d[os.path.basename(out)] = dt; json.dump(d, open(tf, "w"))
