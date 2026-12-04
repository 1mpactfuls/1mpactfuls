"""Render review viewpoints of an env .blend (Eevee), without saving the file.

Usage (must hold the render lock):
  flock /tmp/blender-projects/showdown/locks/render.lock xvfb-run -a -s "-nolisten tcp" \
    blender -b FILE.blend --gpu-backend opengl -t 3 --python env/render_views.py -- \
    --out DIR --prefix v1 [--views street_s,corner,...] [--res 640x360] [--samples 16] [--keep-settings]

Viewpoints are defined in VIEWS below (world coords, arena centre = origin). Existing review cameras
named REV_<view> in the file are used if present. Prints per-view render seconds and writes timings.json.
"""
import bpy, sys, os, time, json, math
from mathutils import Vector

VIEWS = {
    # name: (location, look-at, focal mm)
    "street_s":   ((2.5, -34.0, 1.7), (-1.0, 20.0, 4.0), 28),    # pedestrian eye, looking north up the avenue
    "corner":     ((11.0, -11.0, 1.65), (-8.0, 14.0, 5.0), 24),  # SE corner looking across the intersection
    "puddle_low": ((-2.0, -6.0, 0.35), (1.0, 40.0, 3.0), 24),    # ground-level, wet reflections
    "aerial":     ((48.0, -58.0, 46.0), (0.0, 4.0, 0.0), 28),    # 3/4 aerial over the arena
    "drone":      ((0.0, -75.0, 22.0), (0.0, 20.0, 6.0), 24),    # shot 1 style glide down the avenue
    "storefront": ((-3.0, 6.0, 1.6), (12.5, 22.0, 3.0), 30),     # east sidewalk storefronts
    "rooftop":    ((-14.0, 30.0, 26.0), (6.0, -6.0, 2.0), 35),   # shot 3 style, from a ledge down to arena
}


def arg(name, default=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if name in a:
        return a[a.index(name) + 1]
    return default


out = arg("--out", "/tmp/blender-projects/showdown/env/renders")
prefix = arg("--prefix", "view")
views = arg("--views", ",".join(VIEWS)).split(",")
rx, ry = map(int, arg("--res", "640x360").split("x"))
samples = int(arg("--samples", "16"))
keep = "--keep-settings" in sys.argv
os.makedirs(out, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = rx, ry
sc.render.resolution_percentage = 100
if not keep:
    sc.eevee.taa_render_samples = samples
sc.render.image_settings.file_format = "PNG"
sc.render.use_compositing = True


def look_at(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


times = {}
for v in views:
    cam = bpy.data.objects.get("REV_" + v)
    if cam is None:
        loc, tgt, f = VIEWS[v]
        cd = bpy.data.cameras.new("REVtmp_" + v); cd.lens = f; cd.clip_start = .1; cd.clip_end = 1500
        cam = bpy.data.objects.new("REVtmp_" + v, cd); sc.collection.objects.link(cam)
        cam.location = loc; look_at(cam, tgt)
    sc.camera = cam
    sc.render.filepath = os.path.join(out, f"{prefix}_{v}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    times[v] = round(time.time() - t, 1)
    print(f"RENDER {v}: {times[v]} s -> {sc.render.filepath}", flush=True)

meta = {"file": bpy.data.filepath, "res": [rx, ry], "samples": sc.eevee.taa_render_samples, "times_s": times}
p = os.path.join(out, f"{prefix}_timings.json")
json.dump(meta, open(p, "w"), indent=1)
print("TIMINGS", json.dumps(meta))
