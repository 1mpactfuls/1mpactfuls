"""Render the 4 review cameras of a .blend and build a contact sheet.
flock /tmp/blender-projects/showdown/locks/render.lock xvfb-run -a -s "-nolisten tcp" blender -b FILE --gpu-backend opengl -t 3 \
  --python render_review.py -- --prefix v01 [--preset dev|preview|final|hero] [--cams a,b] [--res 640x360] [--samples 16]"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_lib import *
import render_presets as RP
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
prefix = arg("--prefix", "v"); preset = arg("--preset", "dev")
outdir = arg("--out", OUT + "renders/")
os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
ensure_cams()
cams = arg("--cams", ",".join(CAMS)).split(",")
if preset == "dev": RP.preview(sc); sc.eevee.taa_render_samples = int(arg("--samples", "16"))
elif preset == "preview": RP.preview(sc)
elif preset == "final": RP.final(sc)
elif preset == "hero": RP.cycles_hero(sc)
if arg("--res"):
    sc.render.resolution_x, sc.render.resolution_y = map(int, arg("--res").split("x")); sc.render.resolution_percentage = 100
times = {}
for c in cams:
    sc.camera = bpy.data.objects["CAM_" + c]
    sc.render.filepath = f"{outdir}{prefix}_{c}.png"
    t = time.time(); bpy.ops.render.render(write_still=True); times[c] = round(time.time() - t, 1)
    print("RENDER", c, times[c], "s", flush=True)
json.dump({"preset": preset, "res": [sc.render.resolution_x, sc.render.resolution_y], "times_s": times}, open(f"{outdir}{prefix}_timings.json", "w"))
