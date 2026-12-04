"""Render-strategy benchmark (A4). Opens an ENV blend read-only, adds a benchmark camera and
4 placeholder humans (Human Base Mesh, multires render level 2 ~ 340k tris each), applies each test
config and records render time per frame. Never saves the .blend.

Run (holds the shared render lock):
  flock /tmp/blender-projects/showdown/locks/render.lock xvfb-run -a -s "-nolisten tcp" \
    blender -b /tmp/blender-projects/showdown/env/city_v0.blend --factory-startup --gpu-backend opengl -t 3 \
    --python qa/bench_render.py -- --tests e32_base,e16_base --tag v0

Results: /tmp/blender-projects/showdown/qa/bench/results.jsonl (+ one PNG per test).
"""
import bpy, sys, os, time, json, math, argparse
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/cinema")
import render_presets as rp

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--tests", required=True)
ap.add_argument("--tag", default="v0")
ap.add_argument("--out", default="/tmp/blender-projects/showdown/qa/bench")
ap.add_argument("--humans", type=int, default=4)
ap.add_argument("--frame", type=int, default=10)
ap.add_argument("--nowarm", action="store_true")
ap.add_argument("--frames", type=int, default=2, help="frames per test; 'seconds' = last (steady-state) frame")
args = ap.parse_args(argv)
os.makedirs(args.out, exist_ok=True)
sc = bpy.context.scene
HB = "/tmp/blender-projects/showdown/assets/hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"


# ---------------- benchmark scene additions (in memory only) ----------------
def add_humans(n):
    with bpy.data.libraries.load(HB) as (src, dst):
        dst.objects = ["GEO-body_male_realistic"]
    body = dst.objects[0]
    skin = bpy.data.materials.new("BENCH_skin"); skin.use_nodes = True
    b = skin.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (.55, .38, .3, 1); b.inputs["Roughness"].default_value = .45
    b.inputs["Subsurface Weight"].default_value = .25
    armour = bpy.data.materials.new("BENCH_armour"); armour.use_nodes = True
    b2 = armour.node_tree.nodes.get("Principled BSDF")
    b2.inputs["Base Color"].default_value = (.25, .27, .3, 1); b2.inputs["Metallic"].default_value = 1; b2.inputs["Roughness"].default_value = .3
    c = bpy.data.collections.new("BENCH"); sc.collection.children.link(c)
    spots = [(-2.5, 1.0, 0.4), (2.5, 1.5, -0.4), (-1.0, 5.0, 0.2), (1.2, 6.0, -0.1)]
    for i in range(n):
        o = body.copy(); o.data = body.data  # linked mesh
        o.name = f"BENCH_human{i}"
        c.objects.link(o)
        x, y, rz = spots[i % 4]
        o.location = (x, y, 0); o.rotation_euler = (0, 0, math.pi + rz)
        for m in o.modifiers:
            if m.type == "MULTIRES":
                m.render_levels = 2; m.levels = 1
        o.data.materials.clear(); o.data.materials.append(skin if i % 2 == 0 else armour)
    return c


def add_camera():
    cd = bpy.data.cameras.new("BENCH_cam"); cd.lens = 28
    cam = bpy.data.objects.new("BENCH_cam", cd); sc.collection.objects.link(cam)
    # standoff-style view: from south down the avenue toward the intersection
    cam.location = (1.5, -16.0, 1.7)
    cam.rotation_euler = (math.radians(86), 0, math.radians(4))
    # small dolly so motion blur has something to blur (0.25 m/frame + slight pan)
    cam.keyframe_insert("location", frame=1)
    cam.keyframe_insert("rotation_euler", frame=1)
    cam.location.y += 0.25 * 19
    cam.rotation_euler.z += math.radians(6)
    cam.keyframe_insert("location", frame=20)
    cam.keyframe_insert("rotation_euler", frame=20)
    sc.camera = cam
    return cam


add_humans(args.humans)
add_camera()
sc.frame_set(args.frame)
sc.render.use_overwrite = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"

# file defaults (city_v0 / build_lights.py): eevee 32 samples, RT on scale 2, world volume tile 8 / 48 samples
BASE_E = dict(samples=32, rt=True, rt_scale="2", shadow_rays=1, shadow_steps=6, vol_tile="8", vol_samples=48)


def E(**kw):
    d = dict(BASE_E); d.update(kw); return d


# test name -> (engine, res, settings, world_volume, mist)
TESTS = {
    # sample count (everything else = file defaults, world volume ON)
    "e16_base": ("E", (1280, 720), E(samples=16), True, False),
    "e32_base": ("E", (1280, 720), E(samples=32), True, False),
    "e64_base": ("E", (1280, 720), E(samples=64), True, False),
    # world volume removed / volume settings
    "e32_novol": ("E", (1280, 720), E(samples=32), False, False),
    "e16_novol": ("E", (1280, 720), E(samples=16), False, False),
    "e16_vol_t16_s16": ("E", (1280, 720), E(samples=16, vol_tile="16", vol_samples=16), True, False),
    "e16_vol_t4_s64": ("E", (1280, 720), E(samples=16, vol_tile="4", vol_samples=64), True, False),
    "e16_novol_mist": ("E", (1280, 720), E(samples=16), False, True),
    # raytracing
    "e16_novol_rtoff": ("E", (1280, 720), E(samples=16, rt=False), False, False),
    "e16_novol_rt1": ("E", (1280, 720), E(samples=16, rt_scale="1"), False, False),
    "e16_novol_rt4": ("E", (1280, 720), E(samples=16, rt_scale="4"), False, False),
    # shadows
    "e16_novol_rt4_sh2": ("E", (1280, 720), E(samples=16, rt_scale="4", shadow_steps=2), False, False),
    "e16_novol_rt4_shres05": ("E", (1280, 720), E(samples=16, rt_scale="4", shadow_res=0.5), False, False),
    "e16_novol_rt4_shoff": ("E", (1280, 720), E(samples=16, rt_scale="4", shadows=False), False, False),
    "e16_novol_rtoff_sh2": ("E", (1280, 720), E(samples=16, rt=False, shadow_steps=2), False, False),
    # GI
    "e16_novol_rtoff_ao": ("E", (1280, 720), E(samples=16, rt=False, fast_gi_method="AMBIENT_OCCLUSION_ONLY"), False, False),
    # motion blur
    "e16_novol_rtoff_mb1": ("E", (1280, 720), E(samples=16, rt=False, motion_blur=True, mb_steps=1), False, False),
    "e16_novol_rtoff_mb2": ("E", (1280, 720), E(samples=16, rt=False, motion_blur=True, mb_steps=2), False, False),
    "e16_novol_rt4_mb1": ("E", (1280, 720), E(samples=16, rt_scale="4", motion_blur=True, mb_steps=1), False, False),
    # shadow pool (city_v0 overflows the 512 MB default: "Shadow buffer full")
    "e16_base_pool": ("E", (1280, 720), E(samples=16, shadow_pool=1024), True, False),
    "e16_novol_pool": ("E", (1280, 720), E(samples=16, shadow_pool=1024), False, False),
    "e16_novol_rtoff_pool": ("E", (1280, 720), E(samples=16, rt=False, shadow_pool=1024), False, False),
    "e16_novol_rtoff_pool_540": ("E", (960, 540), E(samples=16, rt=False, shadow_pool=1024), False, False),
    "e8_novol_rtoff_pool": ("E", (1280, 720), E(samples=8, rt=False, shadow_pool=1024), False, False),
    # candidate final presets
    "cand_anim_a": ("E", (1280, 720), E(samples=16, rt=False, shadow_steps=4, motion_blur=True), False, True),
    "cand_anim_b": ("E", (1280, 720), E(samples=16, rt=True, rt_scale="4", shadow_steps=4, motion_blur=True), False, True),
    "cand_anim_c": ("E", (1280, 720), E(samples=24, rt=True, rt_scale="2", shadow_steps=4, motion_blur=True), False, True),
    "cand_preview": ("E", (640, 360), E(samples=8, rt=False, shadow_steps=2, fast_gi_method="AMBIENT_OCCLUSION_ONLY"), False, True),
    "e8_novol_rtoff": ("E", (1280, 720), E(samples=8, rt=False), False, True),
    # Cycles
    "c540_64_ad05": ("C", (960, 540), dict(samples=64, threshold=0.05), True, False),
    "c720_64_ad05": ("C", (1280, 720), dict(samples=64, threshold=0.05), True, False),
    "c540_64_notree": ("C", (960, 540), dict(samples=64, threshold=0.05, light_tree=False), True, False),
    "c540_64_guiding": ("C", (960, 540), dict(samples=64, threshold=0.05, guiding=True), True, False),
    "c540_64_novol": ("C", (960, 540), dict(samples=64, threshold=0.05), False, False),
    "c540_128_ad02": ("C", (960, 540), dict(samples=128, threshold=0.02), True, False),
    "c720_32_ad1_novol": ("C", (1280, 720), dict(samples=32, threshold=0.1), False, True),
}


def configure(name):
    eng, res, kw, vol, mist = TESTS[name]
    rp.set_resolution(sc, *res)
    rp.set_colour(sc)
    if eng == "E":
        rp.set_eevee(sc, **kw)
    else:
        rp.set_cycles(sc, **kw)
    rp.world_volume(sc, vol)
    if mist:
        rp.mist_compositor(sc)
    else:
        rp.no_compositor(sc)


_stamps = []
def _pre(scene, *a):
    _stamps.append(("pre", scene.frame_current, time.time()))
def _post(scene, *a):
    _stamps.append(("post", scene.frame_current, time.time()))
bpy.app.handlers.render_pre.append(_pre)
bpy.app.handlers.render_post.append(_post)


def render(path, frames=1):
    """Render `frames` consecutive frames as one animation job (keeps the render depsgraph and
    compiled shaders between frames, like the real batch). Returns (total_s, [per-frame s])."""
    _stamps.clear()
    sc.frame_start, sc.frame_end = args.frame, args.frame + frames - 1
    sc.render.filepath = path + "_"
    t = time.time()
    bpy.ops.render.render(animation=True)
    total = time.time() - t
    pres = [s[2] for s in _stamps if s[0] == "pre"]
    posts = [s[2] for s in _stamps if s[0] == "post"]
    per = [round(b - a, 2) for a, b in zip(pres, posts)]
    # first frame cost also includes job start (sync) - measure from job start
    if per:
        per[0] = round(posts[0] - t, 2)
    return total, per


tests = [t.strip() for t in args.tests.split(",") if t.strip()]
# warm-up: compile Eevee shaders once at tiny size so the measured frames are steady-state
if not args.nowarm and any(TESTS[t][0] == "E" for t in tests):
    configure(next(t for t in tests if TESTS[t][0] == "E"))
    rp.set_resolution(sc, 160, 90)
    sc.eevee.taa_render_samples = 1
    tw, _ = render(os.path.join(args.out, "_warmup"))
    print(f"BENCH warmup {tw:.1f}s")

for t in tests:
    configure(t)
    total, per = render(os.path.join(args.out, f"{args.tag}_{t}"), args.frames)
    sec = per[-1] if per else total
    rec = dict(test=t, tag=args.tag, seconds=round(sec, 2), first=per[0] if per else None, per_frame=per,
               total=round(total, 2), engine=TESTS[t][0], res=TESTS[t][1],
               settings=TESTS[t][2], world_volume=TESTS[t][3], mist=TESTS[t][4],
               blend=bpy.data.filepath, load=os.getloadavg(), humans=args.humans, frame=args.frame, when=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(os.path.join(args.out, "results.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"BENCH {t} steady {sec:.1f}s first {per[0] if per else -1}s total {total:.1f}s")
