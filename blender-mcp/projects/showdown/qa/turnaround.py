"""Character approval turnaround (A4 QA). Read-only: never saves the character file.

  flock /tmp/blender-projects/showdown/locks/render.lock xvfb-run -a -s "-nolisten tcp" \
    blender -b /tmp/blender-projects/showdown/characters/<slug>/<slug>.blend --factory-startup --gpu-backend opengl -t 3 \
    --python qa/turnaround.py -- <slug> [--quick] [--views front,q34,side,back,action] [--sets studio,hdri,sil]

Renders (QUALITY_BAR.md section 2): front, 3/4, side, back + action pose, Eevee 1280x720, in a grey studio and
under the city HDRI, plus black-on-white Workbench silhouettes (640x360). Then calls qa/contact_sheet.py (PIL)
to build a labelled contact sheet and the silhouette IoU report against every other checked character.
Output: /tmp/blender-projects/showdown/qa/<slug>/turnaround/*.png, contact_sheet.png, silhouette.json
"""
import bpy, bmesh, sys, os, math, json, time, subprocess, argparse
from mathutils import Vector, Matrix

QA = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(QA)
sys.path.insert(0, REPO)
import lib  # read-only shared helpers (pbr loader)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--quick", action="store_true", help="640x360, 8 samples, RT off (tool testing)")
ap.add_argument("--views", default="front,q34,side,back,action")
ap.add_argument("--sets", default="studio,hdri,sil")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--out", default=None)
ap.add_argument("--hdri", default="/tmp/blender-projects/showdown/assets/hdri/the_sky_is_on_fire_2k.hdr")
args = ap.parse_args(argv)
SLUG = args.slug
OUT = args.out or f"/tmp/blender-projects/showdown/qa/{SLUG}/turnaround"
os.makedirs(OUT, exist_ok=True)
VIEWS = [v for v in args.views.split(",") if v]
SETS = [s for s in args.sets.split(",") if s]
W, H_ = (640, 360) if args.quick else (1280, 720)
sc = bpy.context.scene
t0 = time.time()

# ---------------------------------------------------------------- isolate the character
col = bpy.data.collections.get(f"CH_{SLUG}")
char_objs = set(col.all_objects) if col else {o for o in sc.objects if o.type in {"MESH", "ARMATURE", "CURVES"}}
for o in sc.objects:
    if o not in char_objs:
        o.hide_render = True
rig = bpy.data.objects.get(f"RIG_{SLUG}") or next((o for o in char_objs if o.type == "ARMATURE"), None)
meshes = [o for o in char_objs if o.type in {"MESH", "CURVES"} and not o.hide_render]


def bbox():
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in meshes:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            p = ev.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


# ---------------------------------------------------------------- action pose
def aim(pb, d):
    """Rotate pose bone about its head (armature space) so it points along direction d."""
    m = pb.matrix.copy()
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    hd = m.translation.copy()
    pb.matrix = Matrix.Translation(hd) @ q.to_matrix().to_4x4() @ Matrix.Translation(-hd) @ m
    bpy.context.view_layer.update()


STANCE = [  # fighting stance, character faces -Y, left = +X (armature space directions)
    ("chest", (0.05, -0.12, 1.0)), ("head", (-0.05, -0.08, 1.0)),
    ("upperarm.L", (0.35, -0.45, -0.82)), ("forearm.L", (-0.3, -0.6, 0.75)),
    ("upperarm.R", (-0.3, -0.65, -0.7)), ("forearm.R", (0.35, -0.75, 0.55)),
    ("thigh.L", (0.18, -0.5, -0.85)), ("shin.L", (0.05, 0.12, -1.0)), ("foot.L", (0.05, -1.0, -0.2)),
    ("thigh.R", (-0.15, 0.42, -0.9)), ("shin.R", (-0.05, 0.5, -0.86)), ("foot.R", (-0.05, -0.6, -0.8)),
]
pose_src = "none"


def action_pose():
    global pose_src
    if rig is None:
        return
    acts = [a for a in bpy.data.actions if a.name.startswith(f"A_{SLUG}_")] or [a for a in bpy.data.actions if a.name.startswith("A_")]
    if acts:
        rig.animation_data_create(); rig.animation_data.action = acts[0]
        f0, f1 = map(int, acts[0].frame_range)
        best, bf = -1, f0
        for f in range(f0, f1 + 1, 2):
            sc.frame_set(f)
            lo, hi = bbox()
            ext = (hi.x - lo.x) * (hi.z - lo.z) + (hi.y - lo.y) * (hi.z - lo.z)
            if ext > best:
                best, bf = ext, f
        sc.frame_set(bf)
        pose_src = f"{acts[0].name} frame {bf}"
        return
    pbs = rig.pose.bones
    done = []
    for name, d in STANCE:
        if name in pbs:
            aim(pbs[name], d); done.append(name)
    pose_src = f"scripted stance ({len(done)} bones)" if done else "none (no standard bones)"
    lo, hi = bbox()
    if "root" in pbs or rig:
        rig.location.z -= lo.z  # keep the lowest point on the floor
        bpy.context.view_layer.update()


def rest_pose():
    if rig is None:
        return
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    rig.location.z = rig_z0
    bpy.context.view_layer.update()


rig_z0 = rig.location.z if rig else 0
rest_pose()
lo, hi = bbox()
height = hi.z - lo.z
ctr = (lo + hi) / 2

# ---------------------------------------------------------------- stage: floor, studio lights, worlds
stage = bpy.data.collections.new("QA_STAGE"); sc.collection.children.link(stage)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=max(8.0, height * 5))
fme = bpy.data.meshes.new("QA_floor"); bm.to_mesh(fme); bm.free()
floor = bpy.data.objects.new("QA_floor", fme); stage.objects.link(floor); floor.location = (ctr.x, ctr.y, lo.z)
m_grey = bpy.data.materials.new("QA_floor_grey"); m_grey.use_nodes = True
b = m_grey.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.18, .18, .18, 1); b.inputs["Roughness"].default_value = .6
m_wet = lib.pbr("QA_floor_wet", "asphalt_02", 1.0, wet=.6, tint=(.8, .8, .82), coords="BOX")
floor.data.materials.append(m_grey)

lights = []
def area(name, energy, loc, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy * (height / 1.8) ** 2; ld.size = size * height / 1.8; ld.color = color
    o = bpy.data.objects.new(name, ld); stage.objects.link(o)
    o.location = ctr + Vector(loc) * (height / 1.8)
    d = (ctr + Vector((0, 0, height * .1)) - o.location)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    lights.append(o); return o
area("QA_key", 1000, (2.2, -2.6, 1.6), 2.0, (1, .97, .93))      # key: front-left of character (+X)
area("QA_fill", 300, (-3.0, -1.8, .6), 3.0, (.93, .96, 1))       # fill: front-right
area("QA_rim", 800, (-.8, 3.0, 2.2), 1.0)                        # rim: behind

w_studio = bpy.data.worlds.new("QA_studio"); w_studio.use_nodes = True
w_studio.node_tree.nodes["Background"].inputs[0].default_value = (.18, .18, .18, 1)
w_hdri = bpy.data.worlds.new("QA_hdri"); w_hdri.use_nodes = True
nt = w_hdri.node_tree; bg = nt.nodes["Background"]
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(args.hdri, check_existing=True)
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
w_sil = bpy.data.worlds.new("QA_sil"); w_sil.color = (1, 1, 1)

# ---------------------------------------------------------------- cameras
cd = bpy.data.cameras.new("QA_cam"); cd.lens = 85; cd.sensor_fit = "AUTO"
cam = bpy.data.objects.new("QA_cam", cd); stage.objects.link(cam); sc.camera = cam
vfov = 2 * math.atan((36 * 9 / 16) / 2 / 85)
ANG = {"front": 0, "q34": 45, "side": 90, "back": 180, "action": 35}


def place(view, lo_, hi_):
    c = (lo_ + hi_) / 2
    h = hi_.z - lo_.z
    w = max(hi_.x - lo_.x, hi_.y - lo_.y)
    frame_h = max(h / 0.85, w / 0.85 * 9 / 16)
    dist = frame_h / 2 / math.tan(vfov / 2)
    a = math.radians(ANG[view])
    # angle 0 = camera on -Y (front); positive angles swing toward +X (character's left)
    eye = Vector((c.x + dist * math.sin(a), c.y - dist * math.cos(a), lo_.z + 0.55 * h))
    cam.location = eye
    cam.rotation_euler = (Vector((c.x, c.y, lo_.z + h / 2)) - eye).to_track_quat("-Z", "Y").to_euler()
    cd.clip_start = 0.05; cd.clip_end = dist * 4


# ---------------------------------------------------------------- render settings per set
def setup(set_):
    if set_ == "sil":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "FLAT"; sh.color_type = "SINGLE"; sh.single_color = (0, 0, 0)
        sh.show_shadows = False; sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = False
        sh.background_type = "WORLD" if hasattr(sh, "background_type") else None
        sc.world = w_sil
        sc.display.render_aa = "8"
        sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
        sc.render.resolution_x, sc.render.resolution_y = 640, 360
        floor.hide_render = True
        for l in lights: l.hide_render = True
        return
    sc.render.engine = "BLENDER_EEVEE"
    e = sc.eevee
    e.taa_render_samples = 8 if args.quick else args.samples
    e.use_raytracing = not args.quick
    e.ray_tracing_options.resolution_scale = "2"
    e.use_shadows = True; e.shadow_ray_count = 1; e.shadow_step_count = 6
    e.use_fast_gi = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"; sc.view_settings.exposure = 0
    sc.render.resolution_x, sc.render.resolution_y = W, H_
    floor.hide_render = False
    studio = set_ == "studio"
    sc.world = w_studio if studio else w_hdri
    floor.data.materials[0] = m_grey if studio else m_wet
    for l in lights:
        l.hide_render = not studio


sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.render.film_transparent = False
sc.render.resolution_percentage = 100
sc.render.use_compositing = False
timings = {}
posed = False
rest_box = (lo, hi)
for set_ in SETS:
    setup(set_)
    for v in VIEWS:
        if v == "action" and not posed:
            action_pose(); posed = True
        elif v != "action" and posed:
            rest_pose(); posed = False
        box = bbox() if v == "action" else rest_box
        place(v, *box)
        sc.render.filepath = os.path.join(OUT, f"{set_}_{v}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        timings[f"{set_}_{v}"] = round(time.time() - t, 1)
        print(f"TURN {set_}_{v} {timings[f'{set_}_{v}']}s", flush=True)
    if posed:
        rest_pose(); posed = False

tris = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in meshes:
    if o.type == "MESH":
        me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles); o.evaluated_get(dg).to_mesh_clear()
meta = dict(slug=SLUG, blend=bpy.data.filepath, file_mtime=time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(bpy.data.filepath))) if bpy.data.filepath else "",
            rendered=time.strftime("%Y-%m-%d %H:%M"), height_m=round(height, 3), tris_viewport=tris, pose=pose_src,
            res=[W, H_], samples=8 if args.quick else args.samples, timings=timings, total_s=round(time.time() - t0, 1),
            views=VIEWS, sets=SETS)
json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
print("TURN done", meta["total_s"], "s")
r = subprocess.run(["python3", os.path.join(QA, "contact_sheet.py"), SLUG, OUT], capture_output=True, text=True)
print(r.stdout, r.stderr)
