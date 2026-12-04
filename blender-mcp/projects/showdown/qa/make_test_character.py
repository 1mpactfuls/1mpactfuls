"""Build a QA placeholder character so the QA tools can be tested before A1's files exist.

  blender -b --factory-startup -t 1 --python qa/make_test_character.py -- [--bad]

Good:  /tmp/blender-projects/showdown/qa/test_char/qa_dummy/qa_dummy.blend       (slug qa_dummy)
Bad:   /tmp/blender-projects/showdown/qa/test_char/qa_dummy_bad/qa_dummy_bad.blend (slug qa_dummy_bad, seeded defects)

Human Base Mesh (realistic male, CC0) + a standard-skeleton armature (STANDARDS.md names) with automatic weights.
This is a test fixture, not a roster character.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BAD = "--bad" in argv
SLUG = "qa_dummy_bad" if BAD else "qa_dummy"
OUT = f"/tmp/blender-projects/showdown/qa/test_char/{SLUG}/{SLUG}.blend"
HB = "/tmp/blender-projects/showdown/assets/hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
TEX = "/tmp/blender-projects/showdown/assets/tex/"

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
col = bpy.data.collections.new(f"CH_{SLUG}"); sc.collection.children.link(col)

with bpy.data.libraries.load(HB) as (src, dst):
    dst.objects = ["GEO-body_male_realistic", "GEO-body_male_realistic.eye.L", "GEO-body_male_realistic.eye.R"]
body, eyeL, eyeR = dst.objects
off = Vector(body.location)
for o, nm in ((body, "body"), (eyeL, "eye.L"), (eyeR, "eye.R")):
    col.objects.link(o)
    o.location = o.location - off
    o.name = f"GEO_{SLUG}_{nm}"
for m in body.modifiers:
    if m.type == "MULTIRES":
        m.levels = 0; m.render_levels = 1  # ~85k tris at render level 1

# ---------------- skeleton (approximate joints for the 1.69 m A-pose base mesh) ----------------
me = body.data
H = max(v.co.z for v in me.vertices)
tip = max(me.vertices, key=lambda v: v.co.x).co.copy()  # left fingertip (+X)
sh = Vector((0.17, 0.0, 0.81 * H))
def along(f, side):
    p = sh.lerp(tip, f); return Vector((p.x * side, p.y, p.z))

arm = bpy.data.armatures.new(f"RIG_{SLUG}")
rig = bpy.data.objects.new(f"RIG_{SLUG}", arm); col.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones
def B(name, h, t, parent=None, deform=True, connect=False):
    b = eb.new(name); b.head = Vector(h); b.tail = Vector(t); b.use_deform = deform
    if parent:
        b.parent = eb[parent]; b.use_connect = connect
    return b
B("root", (0, 0, 0), (0, 0.25, 0), deform=False)
B("hips", (0, 0.01, 0.56 * H), (0, 0.01, 0.61 * H), "root")
B("spine", (0, 0.01, 0.61 * H), (0, 0.01, 0.67 * H), "hips", connect=True)
B("spine1", (0, 0.01, 0.67 * H), (0, 0.0, 0.74 * H), "spine", connect=True)
B("chest", (0, 0.0, 0.74 * H), (0, 0.0, 0.84 * H), "spine1", connect=True)
B("neck", (0, 0.0, 0.84 * H), (0, -0.01, 0.89 * H), "chest", connect=True)
B("head", (0, -0.01, 0.89 * H), (0, -0.01, 1.0 * H), "neck", connect=True)
B("jaw", (0, -0.02, 0.9 * H), (0, -0.09, 0.88 * H), "head")
for e, nm in ((eyeL, "eye.L"), (eyeR, "eye.R")):
    c = e.location + Vector((0, 0, 0)) if e.data.vertices else e.location
    cen = sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices) + e.location
    B(nm, cen, cen + Vector((0, -0.03, 0)), "head")
for s, side in (("L", 1), ("R", -1)):
    B(f"shoulder.{s}", (0.02 * side, -0.01, 0.82 * H), (sh.x * side, 0, sh.z), "chest")
    B(f"upperarm.{s}", (sh.x * side, 0, sh.z), along(0.40, side), f"shoulder.{s}", connect=True)
    B(f"forearm.{s}", along(0.40, side), along(0.74, side), f"upperarm.{s}", connect=True)
    B(f"hand.{s}", along(0.74, side), along(0.84, side), f"forearm.{s}", connect=True)
    for f, dy in (("thumb", -0.035), ("index", -0.02), ("middle", 0.0), ("ring", 0.015), ("pinky", 0.03)):
        start = 0.80 if f == "thumb" else 0.84
        end = 0.93 if f == "thumb" else (0.97 if f == "pinky" else 1.0)
        pts = [along(start + (end - start) * k / 3, side) + Vector((0, dy, -0.005)) for k in range(4)]
        for i in range(3):
            B(f"{f}{i + 1}.{s}", pts[i], pts[i + 1], f"hand.{s}" if i == 0 else f"{f}{i}.{s}", connect=i > 0)
    x = 0.09 * side
    B(f"thigh.{s}", (x, 0.0, 0.53 * H), (x * 1.05, -0.005, 0.285 * H), "hips")
    B(f"shin.{s}", (x * 1.05, -0.005, 0.285 * H), (x * 1.1, 0.02, 0.05 * H), f"thigh.{s}", connect=True)
    B(f"foot.{s}", (x * 1.1, 0.02, 0.05 * H), (x * 1.15, -0.09, 0.012 * H), f"shin.{s}", connect=True)
    B(f"toe.{s}", (x * 1.15, -0.09, 0.012 * H), (x * 1.15, -0.15, 0.01 * H), f"foot.{s}", connect=True)
if BAD:
    eb["forearm.L"].name = "lowerarm.L"  # seeded naming defect
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------- skin with automatic weights ----------------
for o in bpy.context.view_layer.objects:
    o.select_set(False)
body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for e, nm in ((eyeL, "eye.L"), (eyeR, "eye.R")):
    e.parent = rig; e.parent_type = "BONE"; e.parent_bone = nm
    e.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones[nm].matrix @ __import__("mathutils").Matrix.Translation((0, rig.data.bones[nm].length, 0))).inverted()

# ---------------- materials ----------------
def principled(name, color, rough=0.5, metal=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.1); b.inputs["Subsurface Scale"].default_value = 0.01
    return m, b

skin, _ = principled(f"M_{SLUG}_skin", (0.55, 0.36, 0.28), 0.45, sss=0.2)
suit, sb = principled(f"M_{SLUG}_armour", (0.6, 0.62, 0.66), 0.35, metal=1.0)
nt = suit.node_tree
for sfx, sock, cs in (("Rough", "Roughness", "Non-Color"), ("nor_gl", None, "Non-Color"), ("Diffuse", None, "sRGB")):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(TEX + f"metal_plate_{sfx}.jpg", check_existing=True)
    t.image.colorspace_settings.name = cs
    if sock:
        nt.links.new(t.outputs[0], sb.inputs[sock])
    elif sfx == "nor_gl":
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], sb.inputs["Normal"])
    else:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (0.75, 0.78, 0.85, 1)
        nt.links.new(mix.outputs[2], sb.inputs["Base Color"])
eye_m, _ = principled(f"M_{SLUG}_eye", (0.7, 0.7, 0.68), 0.1)
body.data.materials.clear(); body.data.materials.append(skin); body.data.materials.append(suit)
for p in body.data.polygons:  # armour on legs / pelvis / forearms
    c = p.center
    if c.z < 0.56 * H or abs(c.x) > 0.27:
        p.material_index = 1
for e in (eyeL, eyeR):
    e.data.materials.clear(); e.data.materials.append(eye_m)

# ---------------- seeded defects ----------------
if BAD:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.3)
    for f in bm.faces: f.normal_flip()
    m = bpy.data.meshes.new("shield"); bm.to_mesh(m); bm.free()
    sh_o = bpy.data.objects.new(f"GEO_{SLUG}_shield", m); col.objects.link(sh_o); sh_o.location = (0.5, -0.2, 1.0)
    sh_o.scale = (1.5, 0.2, 1.5)  # unapplied scale
    white, _ = principled("shield_white", (1.0, 1.0, 1.0), 0.4)  # bad name + pure white
    m.materials.append(white)
    ghost_m = bpy.data.meshes.new("stray"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.2); bm.to_mesh(ghost_m); bm.free()
    stray = bpy.data.objects.new("Cube", ghost_m); sc.collection.objects.link(stray)  # outside collection, bad name
    flat_metal, fb = principled(f"M_{SLUG}_flatmetal", (0.2, 0.2, 0.2), 0.3, metal=1.0)  # flat rough + dark metal
    t = flat_metal.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.new("missing_tex", 8, 8); t.image.source = "FILE"; t.image.filepath = "//textures/does_not_exist.png"
    flat_metal.node_tree.links.new(t.outputs[0], fb.inputs["Base Color"])
    ghost_m.materials.append(flat_metal)
    skin.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.0
    skin.name = f"M_{SLUG}_skin"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "bones", len(arm.bones))
