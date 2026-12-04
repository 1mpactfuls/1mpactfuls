"""Build RIG_ref: the A3 reference rig on the CC0 male base mesh (STANDARDS skeleton names).

Run:  blender -b --factory-startup -t 1 --python anim/build_rig_ref.py
Out:  /tmp/blender-projects/showdown/anim/rig_ref.blend  (collection CH_ref: RIG_ref, GEO_ref_body, GEO_ref_eye.L/R, GEO_ref_cape)

Conventions (documented in anim/RIG_REF.md):
  * metres, Z up, character faces -Y, A-pose rest straight from the base mesh (1.69 m).
  * Every deform bone has a known roll so bone-local rotations mean the same thing on every rig:
      spine/neck/head/arms/legs: local Z = forward (-Y world)  -> +X rot = flex forward
      hands/fingers/thumb:       local Z = palm normal (towards body) -> +X rot = curl
      feet/toes:                 local Z = up                    -> +X rot = toes up
      root: head (0,0,0) tail (0,0.3,0), roll 0 -> local axes == world axes (root motion in world units)
  * Non-deform controls for authoring only (never stored in shipped actions): ctl_foot.L/R (IK targets,
    head = ankle, orientation = foot), ctl_knee.L/R (IK poles).
  * x_cape1..3: optional extra chain used to demo procedural follow-through (cape mesh GEO_ref_cape).
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix

BUNDLE = "/tmp/blender-projects/showdown/assets/hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
OUT = "/tmp/blender-projects/showdown/anim/rig_ref.blend"

# ---------------------------------------------------------------- joint table (left side, +X)
FWD, UP, IN_L = (0, -1, 0), (0, 0, 1), (-1, 0, 0)
CENTER = [  # name, head, tail, parent, roll-vector (local Z), connected
    ("root",   (0, 0, 0),          (0, 0.30, 0),        None,    None, False),
    ("hips",   (0, 0.015, 0.930),  (0, 0.015, 1.030),   "root",  FWD, False),
    ("spine",  (0, 0.015, 1.030),  (0, 0.020, 1.130),   "hips",  FWD, True),
    ("spine1", (0, 0.020, 1.130),  (0, 0.025, 1.240),   "spine", FWD, True),
    ("chest",  (0, 0.025, 1.240),  (0, 0.020, 1.420),   "spine1", FWD, True),
    ("neck",   (0, 0.020, 1.420),  (0, -0.005, 1.540),  "chest", FWD, True),
    ("head",   (0, -0.005, 1.540), (0, -0.005, 1.740),  "neck",  FWD, True),
    ("jaw",    (0, -0.020, 1.565), (0, -0.100, 1.490),  "head",  (0, 0.68, -0.73), False),
]
SIDE = [  # left side; mirrored to .R
    ("eye",       (0.033, -0.122, 1.574), (0.033, -0.150, 1.574), "head", UP, False),
    ("shoulder",  (0.025, -0.010, 1.415), (0.170, 0.005, 1.370),  "chest", FWD, False),
    ("upperarm",  (0.170, 0.005, 1.370),  (0.283, -0.005, 1.100), "shoulder", FWD, True),
    ("forearm",   (0.283, -0.005, 1.100), (0.372, -0.055, 0.875), "upperarm", FWD, True),
    ("hand",      (0.372, -0.055, 0.875), (0.398, -0.110, 0.792), "forearm", IN_L, True),
    ("thigh",     (0.090, 0.000, 0.905),  (0.120, -0.008, 0.480), "hips", FWD, False),
    ("shin",      (0.120, -0.008, 0.480), (0.152, 0.040, 0.085),  "thigh", FWD, True),
    ("foot",      (0.152, 0.040, 0.085),  (0.212, -0.075, 0.022), "shin", UP, True),
    ("toe",       (0.212, -0.075, 0.022), (0.232, -0.135, 0.015), "foot", UP, True),
]
# fingers: (name, mcp, tip) ; x follows the tilted hand plane
def hx(z, d=0.0):
    return 0.400 + (0.800 - z) * 0.30 + d
FINGERS = {
    "index":  ((hx(0.795, -0.004), -0.133, 0.795), (hx(0.745, -0.004), -0.178, 0.745)),
    "middle": ((hx(0.790), -0.112, 0.790), (hx(0.718), -0.158, 0.718)),
    "ring":   ((hx(0.790, 0.002), -0.092, 0.790), (hx(0.710, 0.002), -0.124, 0.712)),
    "pinky":  ((hx(0.797, 0.004), -0.073, 0.797), (hx(0.727, 0.004), -0.078, 0.727)),
}
THUMB = [(0.378, -0.072, 0.858), (0.386, -0.115, 0.838), (0.390, -0.150, 0.824), (0.392, -0.185, 0.812)]
SPLIT = (0.0, 0.45, 0.77, 1.0)  # phalanx proportions


def mirror(v):
    return (-v[0], v[1], v[2]) if v is not None else None


def build_armature():
    arm = bpy.data.armatures.new("RIG_ref")
    ob = bpy.data.objects.new("RIG_ref", arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones

    def add(name, h, t, parent, rollv, conn):
        b = eb.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        if rollv is not None:
            b.align_roll(Vector(rollv))
        else:
            b.roll = 0
        if parent:
            b.parent = eb[parent]
            b.use_connect = conn
        return b

    for n, h, t, p, r, c in CENTER:
        add(n, h, t, p, r, c)
    for sfx, mir in ((".L", False), (".R", True)):
        M = mirror if mir else (lambda v: v)
        for n, h, t, p, r, c in SIDE:
            par = p if p in ("head", "chest", "hips") else p + sfx
            add(n + sfx, M(h), M(t), par, M(r), c)
        for f, (mcp, tip) in FINGERS.items():
            mcp, tip = Vector(M(mcp)), Vector(M(tip))
            prev = "hand" + sfx
            for i in range(3):
                h = mcp.lerp(tip, SPLIT[i]); t = mcp.lerp(tip, SPLIT[i + 1])
                add(f"{f}{i+1}{sfx}", h, t, prev, M(IN_L), i > 0)
                prev = f"{f}{i+1}{sfx}"
        prev = "hand" + sfx
        for i in range(3):
            add(f"thumb{i+1}{sfx}", M(THUMB[i]), M(THUMB[i + 1]), prev, M(IN_L), i > 0)
            prev = f"thumb{i+1}{sfx}"
        # authoring controls (non-deform)
        fh, ft = M(SIDE[7][1]), M(SIDE[7][2])
        add("ctl_foot" + sfx, fh, ft, "root", M(UP), False)
        kx = M((0.125, -0.55, 0.48))
        add("ctl_knee" + sfx, kx, (kx[0], kx[1], kx[2] + 0.1), "root", None, False)
    # cape chain (extra, x_ prefix) hanging from the upper back
    pts = [(0, 0.11, 1.40), (0, 0.15, 1.15), (0, 0.17, 0.90), (0, 0.19, 0.62)]
    prev = "chest"
    for i in range(3):
        add(f"x_cape{i+1}", pts[i], pts[i + 1], prev, (0, 1, 0), i > 0)
        prev = f"x_cape{i+1}"
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in arm.bones:
        b.use_deform = not (b.name.startswith("ctl_") or b.name == "root")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def setup_ik(ob):
    for s in (".L", ".R"):
        shin = ob.pose.bones["shin" + s]
        c = shin.constraints.new("IK")
        c.name = "IK_leg"
        c.target, c.subtarget = ob, "ctl_foot" + s
        c.pole_target, c.pole_subtarget = ob, "ctl_knee" + s
        c.chain_count = 2
        c.use_tail = True
        foot = ob.pose.bones["foot" + s]
        cr = foot.constraints.new("COPY_ROTATION")
        cr.name = "FootRot"
        cr.target, cr.subtarget = ob, "ctl_foot" + s
        cr.target_space = cr.owner_space = "WORLD"
        # pick the pole angle that reproduces the rest pose
        best = None
        for a in range(-180, 181, 2):
            c.pole_angle = math.radians(a)
            bpy.context.view_layer.update()
            e = 0.0
            for bn in ("thigh" + s, "shin" + s):
                pb = ob.pose.bones[bn]
                e += (pb.matrix.to_3x3() - pb.bone.matrix_local.to_3x3()).to_quaternion().angle if False else \
                    (pb.matrix.to_quaternion().rotation_difference(pb.bone.matrix_local.to_quaternion())).angle
            if best is None or e < best[0]:
                best = (e, a)
        c.pole_angle = math.radians(best[1])
        print("pole", s, best)
    ob["ik_pole_angles_deg"] = [math.degrees(ob.pose.bones["shin.L"].constraints["IK_leg"].pole_angle),
                                math.degrees(ob.pose.bones["shin.R"].constraints["IK_leg"].pole_angle)]


def load_body():
    with bpy.data.libraries.load(BUNDLE, link=False) as (src, dst):
        dst.objects = ["GEO-body_male_realistic", "GEO-body_male_realistic.eye.L", "GEO-body_male_realistic.eye.R"]
    body, eL, eR = dst.objects
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        o.animation_data_clear()
    # bring to origin (eyes are parented to the body)
    off = body.location.copy()
    body.location = (0, 0, 0)
    bpy.context.view_layer.update()
    for e in (eL, eR):
        mw = e.matrix_world.copy()
        e.parent = None
        e.matrix_world = mw
    body.name, eL.name, eR.name = "GEO_ref_body", "GEO_ref_eye.L", "GEO_ref_eye.R"
    return body, eL, eR


def mat_clay(name, col, rough=0.55, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.6, 0.3, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.01
    return m


def make_cape(ob):
    """Simple cape strip weighted to x_cape1..3 (demo of follow-through only)."""
    import bmesh
    bm = bmesh.new()
    rows, cols = 12, 6
    verts = []
    for r in range(rows + 1):
        z = 1.40 - r * (0.78 / rows)
        yb = 0.11 + (1.40 - z) * 0.105
        w = 0.17 + r * 0.012
        row = []
        for c in range(cols + 1):
            x = -w + 2 * w * c / cols
            y = yb + 0.03 * (1 - (x / w) ** 2) * (r / rows)
            row.append(bm.verts.new((x, y + 0.02 * (1 - (x / w) ** 2), z)))
        verts.append(row)
    for r in range(rows):
        for c in range(cols):
            bm.faces.new((verts[r][c], verts[r][c + 1], verts[r + 1][c + 1], verts[r + 1][c]))
    me = bpy.data.meshes.new("GEO_ref_cape")
    bm.to_mesh(me); bm.free()
    co = bpy.data.objects.new("GEO_ref_cape", me)
    bpy.context.scene.collection.objects.link(co)
    groups = {n: co.vertex_groups.new(name=n) for n in ("chest", "x_cape1", "x_cape2", "x_cape3")}
    for v in me.vertices:
        z = v.co.z
        # piecewise linear blend along the chain
        segs = [(1.40, "chest"), (1.30, "x_cape1"), (1.05, "x_cape2"), (0.78, "x_cape3"), (0.0, "x_cape3")]
        for (z0, g0), (z1, g1) in zip(segs, segs[1:]):
            if z1 <= z <= z0:
                t = (z0 - z) / max(1e-6, z0 - z1)
                groups[g0].add([v.index], 1 - t, "ADD")
                groups[g1].add([v.index], t, "ADD")
                break
    mod = co.modifiers.new("Armature", "ARMATURE"); mod.object = ob
    co.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.01
    sd = co.modifiers.new("Subsurf", "SUBSURF"); sd.levels = 1; sd.render_levels = 1
    me.shade_smooth()
    co.data.materials.append(mat_clay("M_ref_cape", (0.35, 0.08, 0.07), 0.7))
    return co


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.fps = 24
    ob = build_armature()
    setup_ik(ob)
    body, eL, eR = load_body()
    # skinning: heat weights from deform bones (eyes excluded, they are rigid)
    for e in ("eye.L", "eye.R"):
        ob.data.bones[e].use_deform = False
    for b in ob.data.bones:
        if b.name.startswith("x_"):
            b.use_deform = False
    mr = body.modifiers.get("Multires")
    if mr:
        mr.levels, mr.sculpt_levels, mr.render_levels = 0, 0, 2
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True); ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for e in ("eye.L", "eye.R"):
        ob.data.bones[e].use_deform = True
    for b in ob.data.bones:
        if b.name.startswith("x_"):
            b.use_deform = True
    am = body.modifiers.get("Armature")
    # keep deformation cheap: armature first, multires after (subdivides the deformed base)
    if mr and am:
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.modifier_move_to_index(modifier=am.name, index=0)
        mr.levels = 1
    for e, bn in ((eL, "eye.L"), (eR, "eye.R")):
        vg = e.vertex_groups.new(name=bn)
        vg.add([v.index for v in e.data.vertices], 1.0, "REPLACE")
        e.parent = ob
        m = e.modifiers.new("Armature", "ARMATURE"); m.object = ob
    nz = [g.name for g in body.vertex_groups]
    print("vertex groups:", len(nz))
    body.data.materials.clear()
    body.data.materials.append(mat_clay("M_ref_skin", (0.62, 0.56, 0.52), 0.5, sss=0.15))
    for e in (eL, eR):
        e.data.materials.clear(); e.data.materials.append(mat_clay("M_ref_eye", (0.85, 0.85, 0.82), 0.2))
    cape = make_cape(ob)
    cape.parent = ob
    # collection
    col = bpy.data.collections.new("CH_ref")
    scn.collection.children.link(col)
    for o in (ob, body, eL, eR, cape):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    ob.data.display_type = "STICK"
    ob.show_in_front = True
    ob["height_m"] = 1.69
    ob["rig_ref_version"] = 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    # report bones without weights
    weighted = set()
    for v in body.data.vertices:
        for g in v.groups:
            if g.weight > 0.01:
                weighted.add(body.vertex_groups[g.group].name)
    deform = [b.name for b in ob.data.bones if b.use_deform]
    print("deform bones:", len(deform), "unweighted:", [d for d in deform if d not in weighted])
    print("saved", OUT)


main()
