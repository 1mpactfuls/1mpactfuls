"""Workbench close-up previews. blender -b f.blend --python pv.py -- OUTPREFIX shot,shot,... [W H]"""
import bpy, sys, os, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--")+1:]; pref = a[0]; shots = a[1].split(","); W = int(a[2]) if len(a) > 2 else 480; H = int(a[3]) if len(a) > 3 else 300
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'; sc.display.shading.show_cavity = True
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("W"); w.color = (0.4, 0.42, 0.45); sc.world = w
COL = {"suit": (0.07, 0.11, 0.24, 1), "armor": (0.42, 0.44, 0.48, 1), "leather": (0.30, 0.15, 0.06, 1), "blue": (0.3, 0.5, 1, 1), "steel": (0.7, 0.7, 0.75, 1)}
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES'):
        r = o.get("cap_role"); n = o.name
        if n.endswith("_body"): o.color = (0.75, 0.52, 0.4, 1)
        elif "gloves" in n or "boots" in n or "knuckle" in n or "boot_" in n[:20]: o.color = (0.16, 0.11, 0.08, 1)
        elif r in COL: o.color = COL[r]
        elif any(k in n for k in ("hair", "brows", "stubble")): o.color = (0.12, 0.08, 0.05, 1)
        elif "iris" in n: o.color = (0.22, 0.48, 0.7, 1)
        elif "pupil" in n: o.color = (0.01, 0.01, 0.01, 1)
        elif "cornea" in n: o.hide_viewport = True; o.hide_render = True
        elif "mouth_cavity" in n: o.color = (0.12, 0.02, 0.03, 1)
        elif "teeth" in n: o.color = (0.9, 0.88, 0.8, 1)
        elif "tongue" in n: o.color = (0.55, 0.2, 0.22, 1)
        elif "eye" in n: o.color = (0.9, 0.9, 0.95, 1)
        else: o.color = (0.5, 0.25, 0.25, 1)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
S = {"bootS": ((1.15, -0.03, 0.2), (0.2, -0.03, 0.17), 60), "bootQ": ((1.0, -0.85, 0.35), (0.22, -0.02, 0.12), 60), "bootF": ((0.5, -1.1, 0.35), (0.2, 0, 0.15), 60), "bootT": ((0.2, -0.05, 1.1), (0.2, -0.02, 0.0), 85),
     "bootB": ((0.0, 1.0, 0.3), (0.2, 0, 0.15), 60), "bootU": ((0.2, -0.3, -0.9), (0.2, -0.02, 0.0), 60), "handF": ((-0.5, -0.65, 0.92), (-0.47, -0.1, 0.9), 70), "handS": ((-1.0, -0.1, 0.9), (-0.47, -0.1, 0.9), 70), "handB": ((-0.45, 0.5, 0.9), (-0.47, -0.1, 0.9), 70), "handP": ((-0.05, -0.45, 1.0), (-0.47, -0.1, 0.9), 70),
     "fist": ((-0.78, -0.48, 0.56), (-0.47, -0.14, 0.84), 85), "face": ((0, -1.1, 1.72), (0, 0, 1.72), 85), "faceS": ((1.0, -0.6, 1.72), (0, 0, 1.72), 85), "faceU": ((0.55, -0.7, 1.42), (0, -0.1, 1.64), 85), "faceP": ((1.1, -0.1, 1.66), (0, -0.1, 1.66), 85)}
import os
for kv in filter(None, os.environ.get('KEYS', '').split(',')):
    k, v = kv.split('='); bpy.data.objects['GEO_captain_america_body'].data.shape_keys.key_blocks[k].value = float(v)
if os.environ.get("POSE") == "fist":
    from mathutils import Matrix
    rig_ = bpy.data.objects["RIG_captain_america"]
    def _upd(): bpy.context.view_layer.update()
    def _rotw(name, axis, deg):
        pb = rig_.pose.bones[name]; _upd(); head = pb.head.copy()
        R_ = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head); pb.matrix = R_ @ pb.matrix; _upd()
    for sg, sf in ((1, ".L"), (-1, ".R")):
        for f in ("index", "middle", "ring", "pinky"):
            for k, a_ in ((1, 80), (2, 95), (3, 70)): _rotw("%s.%02d%s" % (f, k, sf), 'Y', sg*a_)
        for k, a_ in ((1, 40), (2, 45), (3, 30)): _rotw("thumb.%02d%s" % (k, sf), 'Y', sg*a_)
for s in shots:
    l, t, f = S[s]; cam.location = l; cam.data.lens = f; cam.rotation_euler = (V(t) - V(l)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{pref}_{s}.png"; bpy.ops.render.render(write_still=True)
