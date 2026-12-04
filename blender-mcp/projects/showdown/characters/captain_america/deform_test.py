"""Deformation test: poses the RIG and renders front + 3/4 per pose (Workbench, fast). blender -b cap_v06.blend --python deform_test.py -- OUTPREFIX"""
import bpy, math, sys, time
from mathutils import Vector, Matrix
V = Vector
pref = sys.argv[sys.argv.index("--")+1]
sc = bpy.context.scene; rig = bpy.data.objects["RIG_captain_america"]; body = bpy.data.objects["GEO_captain_america_body"]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = 480, 360
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'; sc.display.shading.show_object_outline = True
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("W"); w.color = (0.45, 0.47, 0.5); sc.world = w
COL = {"suit": (0.07, 0.11, 0.24, 1), "armor": (0.42, 0.44, 0.48, 1), "leather": (0.30, 0.15, 0.06, 1), "blue": (0.3, 0.5, 1, 1), "steel": (0.7, 0.7, 0.75, 1), "shield": (0.18, 0.18, 0.2, 1), "thread": (0.6, 0.5, 0.3, 1)}
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES'):
        r = o.get("cap_role")
        if o == body: o.color = (0.75, 0.52, 0.4, 1)
        elif r in COL:
            o.color = COL[r]
            if "gloves" in o.name or "boots" in o.name: o.color = (0.1, 0.07, 0.05, 1)
        elif "hair" in o.name or "brows" in o.name or "stubble" in o.name: o.color = (0.12, 0.08, 0.05, 1)
        elif "eye" in o.name or "cornea" in o.name: o.color = (0.9, 0.9, 0.95, 1)
        elif "teeth" in o.name: o.color = (0.9, 0.88, 0.8, 1)
        else: o.color = (0.5, 0.2, 0.2, 1)
def upd(): bpy.context.view_layer.update()
def rotw(name, axis, deg):
    pb = rig.pose.bones[name]; upd(); head = pb.head.copy()
    R = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head)
    pb.matrix = R @ pb.matrix; upd()
def movew(name, d):
    pb = rig.pose.bones[name]; upd(); m = pb.matrix.copy(); m.translation += V(d); pb.matrix = m; upd()
def reset():
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    for n in ("ik_arm_L", "ik_arm_R", "ik_leg_L", "ik_leg_R"): rig.pose.bones["root"][n] = 0.0
    for k in body.data.shape_keys.key_blocks: k.value = 0.0
    upd()
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
def shoot(tag, loc, tgt, lens=50):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = "%s_%s.png" % (pref, tag); bpy.ops.render.render(write_still=True)
def wide(tag, z=1.0, dist=5.0):
    shoot(tag + "_F", (0, -dist, z), (0, 0, z)); shoot(tag + "_Q", (dist*0.72, -dist*0.69, z+0.1), (0, 0, z))
reset()
# 1 arms overhead
for sg, sf in ((1, ".L"), (-1, ".R")):
    rotw("clavicle" + sf, 'Y', -sg*12); rotw("upperarm" + sf, 'Y', -sg*150); rotw("forearm" + sf, 'Y', -sg*8)
wide("1arms"); reset()
# 2 deep squat (IK legs, planted feet)
for sf in (".L", ".R"): rig.pose.bones["root"]["ik_leg_" + sf[1]] = 1.0
upd(); movew("hips", (0, 0.30, -0.45))
for n in ("spine.01", "spine.02", "spine.03"): rotw(n, 'X', 12)
for sg, sf in ((1, ".L"), (-1, ".R")): rotw("upperarm" + sf, 'X', -70)
wide("2squat", 0.8, 4.6); reset()
# 3 punch (right arm extended, left guard, torso twist)
rotw("spine.02", 'Z', 25); rotw("spine.03", 'Z', 15)
rotw("upperarm.R", 'X', -88); rotw("forearm.R", 'X', -4)
rotw("upperarm.L", 'X', -50); rotw("forearm.L", 'X', -105)
wide("3punch", 1.1); reset()
# 4 shield block: left arm via IK (hand target in front of the chest) + torso lean
rig.pose.bones["root"]["ik_arm_L"] = 1.0; upd(); movew("hand_ik.L", (-0.17, -0.27, 0.50)); rotw("spine.03", 'X', 6)
wide("4block", 1.1); reset()
# 5 clenched fists (both hands), close-up of the right hand from the outside
for sg, sf in ((1, ".L"), (-1, ".R")):
    for f in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 80), (2, 95), (3, 70)): rotw("%s.%02d%s" % (f, k, sf), 'Y', sg*a)
    for k, a in ((1, 40), (2, 45), (3, 30)): rotw("thumb.%02d%s" % (k, sf), 'Y', sg*a)
shoot("5fist_F", (-1.15, -0.55, 0.9), (-0.46, -0.1, 0.86), 85); shoot("5fist_Q", (-0.95, 0.5, 1.0), (-0.46, -0.1, 0.86), 85); reset()
# 6 head turn + jaw_open + brow_down
rotw("neck", 'Z', 15); rotw("head", 'Z', 30); rotw("head", 'X', -6)
body.data.shape_keys.key_blocks["jaw_open"].value = 1.0; body.data.shape_keys.key_blocks["brow_down"].value = 1.0
upd()
shoot("6head_F", (0.0, -1.2, 1.7), (0, 0, 1.7), 85); shoot("6head_Q", (0.9, -1.0, 1.72), (0, 0, 1.7), 85)
