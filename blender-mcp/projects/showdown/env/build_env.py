"""ENV: downtown intersection at dusk after rain. Re-runnable: rebuilds the ENV collection."""
import bpy, bmesh, math, sys, os
from mathutils import Vector
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown")
import importlib, lib; importlib.reload(lib)
from lib import *

ROAD_W, WALK_W, CURB_H = 8.0, 4.5, 0.15   # half road width, sidewalk width
Y0, Y1, X0 = -110.0, 170.0, 120.0           # avenue extents, cross-street half length
R = rng(7)

root = coll("ENV", clear=True)
cG = coll("ENV_ground", root); cB = coll("ENV_buildings", root); cP = coll("ENV_props", root); cC = coll("ENV_cars", root)


# ---------------- facade shader ----------------
def facade_mat(name, wall_prefix, wall_scale, wall_tint, bay, floor, glass=(0.05, 0.07, 0.09), win_w=.78, win_h=.62,
               lit=.35, curtain=False, ground_store=True):
    m, nt, out = lib._new_mat(name)
    L = nt.links.new
    N = lambda t, **k: nt.nodes.new(t)
    def math_(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        (L(a, n.inputs[0]) if not isinstance(a, (int, float)) else n.inputs[0].__setattr__("default_value", a))
        if b is not None:
            (L(b, n.inputs[1]) if not isinstance(b, (int, float)) else n.inputs[1].__setattr__("default_value", b))
        return n.outputs[0]
    geo = N("ShaderNodeNewGeometry"); tc = N("ShaderNodeTexCoord"); oi = N("ShaderNodeObjectInfo")
    sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    sepn = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sepn.inputs[0])
    vert = math_("LESS_THAN", math_("ABSOLUTE", sepn.outputs[2]), .5)
    # world-space horizontal coord along the face (works for X- and Y-facing faces of axis-aligned boxes)
    sepw = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sepw.inputs[0])
    u = math_("ADD", sepw.outputs[0], sepw.outputs[1])
    z = sep.outputs[2]
    fu = math_("FRACT", math_("DIVIDE", u, bay)); fz = math_("FRACT", math_("DIVIDE", z, floor))
    inu = math_("MULTIPLY", math_("GREATER_THAN", fu, (1 - win_w) / 2), math_("LESS_THAN", fu, 1 - (1 - win_w) / 2))
    inz = math_("MULTIPLY", math_("GREATER_THAN", fz, .12), math_("LESS_THAN", fz, .12 + win_h))
    above = math_("GREATER_THAN", z, 5.2 if ground_store else 0.0)
    win = math_("MULTIPLY", math_("MULTIPLY", inu, inz), math_("MULTIPLY", vert, above))
    store = math_("MULTIPLY", math_("MULTIPLY", math_("LESS_THAN", z, 4.4), math_("GREATER_THAN", z, .5)),
                  math_("MULTIPLY", vert, math_("GREATER_THAN", math_("FRACT", math_("DIVIDE", u, 6.0)), .06))) if ground_store else None
    # per-window random: cell id → white noise
    cid = N("ShaderNodeCombineXYZ")
    L(math_("FLOOR", math_("DIVIDE", u, bay)), cid.inputs[0]); L(math_("FLOOR", math_("DIVIDE", z, floor)), cid.inputs[1])
    L(oi.outputs["Random"], cid.inputs[2])
    wn = N("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L(cid.outputs[0], wn.inputs[0])
    lit_m = math_("LESS_THAN", wn.outputs["Value"], lit)
    # wall
    wb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tcw = N("ShaderNodeTexCoord"); mpw = N("ShaderNodeMapping"); mpw.inputs["Scale"].default_value = (wall_scale,) * 3
    L(tcw.outputs["Object"], mpw.inputs[0])
    def W(sfx, cs="Non-Color"):
        p = lib.TEX + wall_prefix + "_" + sfx + ".jpg"
        t = lib.img(nt, p, cs); t.projection = "BOX"; t.projection_blend = .2; L(mpw.outputs[0], t.inputs[0]); return t
    wd = W("Diffuse", "sRGB"); wr = W("Rough"); wn_ = W("nor_gl")
    tm = N("ShaderNodeMix"); tm.data_type = "RGBA"; tm.blend_type = "MULTIPLY"; tm.inputs[0].default_value = 1
    L(wd.outputs[0], tm.inputs[6]); tm.inputs[7].default_value = (*wall_tint, 1)
    # rain streak darkening on walls
    ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 3.0; L(tcw.outputs["Object"], ns.inputs[0])
    st = N("ShaderNodeMapping"); st.inputs["Scale"].default_value = (6, 6, .15); L(tcw.outputs["Object"], st.inputs[0]); L(st.outputs[0], ns.inputs[0])
    dm = N("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"; L(math_("MULTIPLY", ns.outputs[0], .5), dm.inputs[0])
    L(tm.outputs[2], dm.inputs[6]); dm.inputs[7].default_value = (.55, .55, .58, 1)
    L(dm.outputs[2], wb.inputs["Base Color"]); L(wr.outputs[0], wb.inputs["Roughness"])
    nmw = N("ShaderNodeNormalMap"); L(wn_.outputs[0], nmw.inputs[1]); L(nmw.outputs[0], wb.inputs["Normal"])
    # glass + interior
    gb = N("ShaderNodeBsdfPrincipled"); gb.inputs["Base Color"].default_value = (*glass, 1); gb.inputs["Metallic"].default_value = .85
    gb.inputs["Roughness"].default_value = .04 if curtain else .08
    # interior light colour varies per window: warm / cool / dim
    ramp = N("ShaderNodeValToRGB"); L(math_("FRACT", math_("MULTIPLY", wn.outputs["Value"], 7.13)), ramp.inputs[0])
    cr = ramp.color_ramp; cr.elements[0].color = (1.0, .62, .32, 1); cr.elements[1].color = (.75, .85, 1.0, 1)
    e = cr.elements.new(.6); e.color = (1.0, .85, .6, 1)
    strength = math_("MULTIPLY", lit_m, math_("ADD", .6, math_("MULTIPLY", wn.outputs["Value"], 4.0)))
    gb.inputs["Emission Strength"].default_value = 1
    em = N("ShaderNodeMix"); em.data_type = "RGBA"; L(math_("MINIMUM", strength, 1.0), em.inputs[0]); em.inputs[6].default_value = (0, 0, 0, 1)
    L(ramp.outputs[0], em.inputs[7])
    sc = N("ShaderNodeVectorMath"); sc.operation = "SCALE"; L(em.outputs[2], sc.inputs[0]); L(math_("MULTIPLY", strength, 1.6), sc.inputs["Scale"])
    L(sc.outputs[0], gb.inputs["Emission Color"])
    # storefront glass: bright interior
    mixws = N("ShaderNodeMixShader"); L(win, mixws.inputs[0]); L(wb.outputs[0], mixws.inputs[1]); L(gb.outputs[0], mixws.inputs[2])
    final = mixws.outputs[0]
    if ground_store:
        sb = N("ShaderNodeBsdfPrincipled"); sb.inputs["Base Color"].default_value = (.02, .02, .025, 1); sb.inputs["Roughness"].default_value = .05
        sb.inputs["Metallic"].default_value = .6
        r2 = N("ShaderNodeValToRGB"); L(oi.outputs["Random"], r2.inputs[0])
        c2 = r2.color_ramp; c2.elements[0].color = (1.0, .75, .45, 1); c2.elements[1].color = (.55, .8, 1.0, 1)
        sb.inputs["Emission Strength"].default_value = 2.2; L(r2.outputs[0], sb.inputs["Emission Color"])
        mx2 = N("ShaderNodeMixShader"); L(store, mx2.inputs[0]); L(final, mx2.inputs[1]); L(sb.outputs[0], mx2.inputs[2]); final = mx2.outputs[0]
    L(final, out.inputs[0])
    return m


FAC = [
    facade_mat("facade_concrete", "concrete_floor_worn_001", .35, (.78, .76, .72), 2.6, 3.6),
    facade_mat("facade_brick", "brick_wall_001", .5, (.85, .7, .62), 2.2, 3.3, lit=.45),
    facade_mat("facade_glass", "metal_plate", .5, (.25, .27, .3), 1.6, 3.9, glass=(.04, .07, .1), win_w=.94, win_h=.86,
               lit=.2, curtain=True),
    facade_mat("facade_dark", "concrete_pavement", .4, (.35, .35, .37), 3.0, 4.0, win_w=.6, win_h=.55, lit=.3),
]
ROOF = lib.pbr("roof_concrete", "concrete_floor_worn_001", .2, 0, (.55, .55, .55), coords="BOX")


# ---------------- ground ----------------
def plane_mesh(name, x0, x1, y0, y1, z=0.0, uv_scale=1.0, cuts=0):
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)), bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for l in f.loops:
        l[uv].uv = (l.vert.co.x * uv_scale, l.vert.co.y * uv_scale)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    return bm_to_mesh(bm, name)


road_m = lib.pbr("road_asphalt", "asphalt_02", 1.0, wet=.85, tint=(.8, .8, .82), bump=.8)
roadd_m = lib.pbr("road_damaged", "road_damaged", 1.0, wet=.85, tint=(.8, .8, .82), bump=.9)
walk_m = lib.pbr("sidewalk", "concrete_pavement", 1.0, wet=.55, tint=(.85, .85, .85))
curb_m = lib.pbr("curb", "concrete_floor_worn_001", 1.0, wet=.3, tint=(.7, .7, .7), coords="BOX")
paint_m = mat("road_paint", (.85, .83, .75), rough=.35)
paint_y = mat("road_paint_yellow", (.85, .6, .12), rough=.35)

obj("road_avenue", plane_mesh("road_avenue", -ROAD_W, ROAD_W, Y0, Y1, 0, .25), cG).data.materials.append(road_m)
obj("road_cross_L", plane_mesh("road_cross_L", -X0, -ROAD_W, -ROAD_W, ROAD_W, 0, .25), cG).data.materials.append(roadd_m)
obj("road_cross_R", plane_mesh("road_cross_R", ROAD_W, X0, -ROAD_W, ROAD_W, 0, .25), cG).data.materials.append(roadd_m)
# sidewalks + curbs as 4 corner blocks
for sx in (-1, 1):
    for sy in (-1, 1):
        ya, yb = (ROAD_W, Y1) if sy > 0 else (Y0, -ROAD_W)
        xa, xb = (ROAD_W, X0) if sx > 0 else (-X0, -ROAD_W)
        nm = f"sidewalk_{'R' if sx > 0 else 'L'}{'N' if sy > 0 else 'S'}"
        o = obj(nm, plane_mesh(nm, xa, xb, ya, yb, CURB_H, .5), cG); o.data.materials.append(walk_m)
        # curb strip along avenue and along cross street
        cx = ROAD_W * sx
        c1 = obj(nm + "_curbA", box_mesh(nm + "_curbA", .3, abs(yb - ya), CURB_H), cG, (cx + .15 * sx, (ya + yb) / 2, 0)); c1.data.materials.append(curb_m)
        cy = ROAD_W * sy
        c2 = obj(nm + "_curbB", box_mesh(nm + "_curbB", abs(xb - xa), .3, CURB_H), cG, ((xa + xb) / 2, cy + .15 * sy, 0)); c2.data.materials.append(curb_m)
        bevel(c1, .04, 2); bevel(c2, .04, 2)

# lane markings: dashed centre + lane lines, stop lines, zebra crossings
def stripe(name, x, y, w, l, m, rot=0):
    o = obj(name, plane_mesh(name, -w / 2, w / 2, -l / 2, l / 2, .006), cG, (x, y, 0), (0, 0, rot)); o.data.materials.append(m); return o
marks = []
for y in range(int(Y0), int(Y1), 9):
    if -16 < y < 16: continue
    marks.append(stripe(f"lane_c_{y}", -.12, y, .14, 3.5, paint_y)); marks.append(stripe(f"lane_c2_{y}", .12, y, .14, 3.5, paint_y))
    for lx in (-4.0, 4.0): marks.append(stripe(f"lane_{lx}_{y}", lx, y, .14, 3.0, paint_m))
for sy in (-1, 1):
    marks.append(stripe(f"stop_{sy}", -sy * ROAD_W / 2, sy * 13.2, ROAD_W, .45, paint_m))
    for i in range(14):
        marks.append(stripe(f"zebra_{sy}_{i}", -ROAD_W + .6 + i * 1.15, sy * 10.4, .6, 3.4, paint_m))
    for i in range(14):
        marks.append(stripe(f"zebraX_{sy}_{i}", sy * 10.4, -ROAD_W + .6 + i * 1.15, 3.4, .6, paint_m))
# join markings into one object (fast viewport/render)
if marks:
    with bpy.context.temp_override(active_object=marks[0], selected_editable_objects=marks, object=marks[0]):
        bpy.ops.object.join()
    marks[0].name = "road_markings"


# ---------------- buildings ----------------
def tower(name, x, y, w, d, h, fac, seed):
    rr = rng(seed)
    parts = []
    me = box_mesh(name, w, d, h); o = obj(name, me, cB, (x, y, 0)); o.data.materials.append(fac); o.data.materials.append(ROOF)
    # roof faces get material 1
    for p in o.data.polygons:
        if p.normal.z > .5: p.material_index = 1
    bevel(o, .05, 1, 60); parts.append(o)
    # setbacks on tall towers
    hh, ww, dd = h, w, d
    for k in range(rr.randint(0, 2) if h > 40 else 0):
        ww *= rr.uniform(.6, .85); dd *= rr.uniform(.6, .85); h2 = hh * rr.uniform(.18, .35)
        s = obj(f"{name}_set{k}", box_mesh(f"{name}_set{k}", ww, dd, h2), cB, (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), hh))
        s.data.materials.append(fac); s.data.materials.append(ROOF)
        for p in s.data.polygons:
            if p.normal.z > .5: p.material_index = 1
        hh += h2; parts.append(s)
    # parapet + rooftop units
    for k in range(rr.randint(2, 5)):
        u = obj(f"{name}_ac{k}", box_mesh(f"{name}_ac{k}", rr.uniform(1.5, 4), rr.uniform(1.5, 4), rr.uniform(1, 2.6)), cB,
                (x + rr.uniform(-ww / 3, ww / 3), y + rr.uniform(-dd / 3, dd / 3), hh)); u.data.materials.append(ROOF)
    # floor ledge bands for concrete/brick facades
    return parts


def fill_block(side, ya, yb, seed):
    rr = rng(seed); y = ya
    xin = (ROAD_W + WALK_W) * side
    i = 0
    while y < yb - 6:
        w = rr.uniform(14, 26); dep = rr.uniform(18, 30); y2 = min(y + w, yb); w = y2 - y
        near = abs((y + y2) / 2) < 60
        h = rr.choice([rr.uniform(18, 36), rr.uniform(40, 90), rr.uniform(90, 150)]) if not near else rr.uniform(22, 70)
        fac = FAC[rr.randrange(len(FAC))]
        tower(f"bld_{'R' if side > 0 else 'L'}{seed}_{i}", xin + side * (dep / 2 + .2), (y + y2) / 2, dep, w - .4, h, fac, seed * 100 + i)
        y = y2; i += 1


def fill_cross(sy, xa, xb, seed):
    rr = rng(seed); x = xa; i = 0
    while x < xb - 6:
        w = rr.uniform(14, 24); x2 = min(x + w, xb); dep = rr.uniform(18, 26)
        h = rr.uniform(20, 80); fac = FAC[rr.randrange(len(FAC))]
        tower(f"bldX_{sy}{seed}_{i}", (x + x2) / 2, sy * (ROAD_W + WALK_W + dep / 2 + .2), x2 - x - .4, dep, h, fac, seed * 100 + i)
        x = x2; i += 1


edge = ROAD_W + WALK_W
for side in (-1, 1):
    fill_block(side, edge, Y1, 11 if side > 0 else 12)
    fill_block(side, Y0, -edge, 13 if side > 0 else 14)
for sy in (-1, 1):
    fill_cross(sy, edge + 28, X0, 21 if sy > 0 else 22)
    fill_cross(sy, -X0, -edge - 28, 23 if sy > 0 else 24)
# far skyline ring to fill the horizon
for k in range(26):
    a = k / 26 * math.tau; rr = rng(500 + k); dist = rr.uniform(190, 260)
    tower(f"sky_{k}", math.cos(a) * dist, math.sin(a) * dist + 30, rr.uniform(20, 40), rr.uniform(20, 40), rr.uniform(60, 190),
          FAC[k % len(FAC)], 900 + k)


# ---------------- props ----------------
pole_m = mat("pole_metal", (.08, .085, .09), metal=.9, rough=.38)
lamp_m = emissive("lamp_sodium", (1.0, .72, .42), 25.0)
sig_r = emissive("signal_red", (1.0, .05, .02), 30.0); sig_g = emissive("signal_green", (.1, 1.0, .5), 30.0)
sig_box = mat("signal_housing", (.02, .02, .02), rough=.5)


def streetlight(name, x, y, facing):
    p = obj(name, cyl_mesh(name, .09, 8.5, 12, .065), cP, (x, y, CURB_H)); p.data.materials.append(pole_m)
    arm = obj(name + "_arm", box_mesh(name + "_arm", 2.4, .1, .1), cP, (x - facing * 1.2, y, 8.3 + CURB_H)); arm.data.materials.append(pole_m)
    head = obj(name + "_head", box_mesh(name + "_head", .8, .35, .12), cP, (x - facing * 2.3, y, 8.2 + CURB_H)); head.data.materials.append(pole_m)
    lens = obj(name + "_lens", box_mesh(name + "_lens", .7, .28, .02, False), cP, (x - facing * 2.3, y, 8.19 + CURB_H)); lens.data.materials.append(lamp_m)
    ld = bpy.data.lights.new(name + "_L", "SPOT"); ld.energy = 1800; ld.color = (1.0, .72, .45); ld.spot_size = math.radians(120); ld.spot_blend = .6
    ld.shadow_soft_size = .3
    lo = bpy.data.objects.new(name + "_L", ld); cP.objects.link(lo); lo.location = (x - facing * 2.3, y, 8.1 + CURB_H)


for y in range(-70, 130, 22):
    for side in (-1, 1):
        streetlight(f"lamp_{'R' if side > 0 else 'L'}{y}", side * (ROAD_W + .7), y + (11 if side > 0 else 0), side)


def signal(name, x, y, rotz):
    p = obj(name, cyl_mesh(name, .12, 6.2, 12), cP, (x, y, CURB_H)); p.data.materials.append(pole_m)
    arm = obj(name + "_arm", cyl_mesh(name + "_arm", .07, 7.0, 10), cP, (x, y, 6.0 + CURB_H), (0, math.pi / 2, rotz)); arm.data.materials.append(pole_m)
    d = Vector((math.cos(rotz), math.sin(rotz), 0))
    for k, off in enumerate((3.5, 6.2)):
        c = Vector((x, y, 5.2 + CURB_H)) + d * off
        h = obj(f"{name}_h{k}", box_mesh(f"{name}_h{k}", .35, .3, 1.0), cP, c, (0, 0, rotz)); h.data.materials.append(sig_box)
        lamp = obj(f"{name}_r{k}", sphere_mesh(f"{name}_r{k}", .1, 12, 6), cP, c + Vector((0, 0, .75)) + Vector((-d.y, d.x, 0)) * .16)
        lamp.data.materials.append(sig_r if k % 2 == 0 else sig_g)


signal("signal_NE", ROAD_W + 1, ROAD_W + 1, math.pi)
signal("signal_SW", -ROAD_W - 1, -ROAD_W - 1, 0)
signal("signal_NW", -ROAD_W - 1, ROAD_W + 1, -math.pi / 2)
signal("signal_SE", ROAD_W + 1, -ROAD_W - 1, math.pi / 2)


# ---------------- cars ----------------
def car(name, x, y, rotz, color, seed, coll_=cC):
    """Sedan from a side profile extruded across the width, bevelled, plus glass cabin and wheels."""
    prof = [(-2.35, .32), (-2.4, .7), (-2.2, .86), (-1.15, .95), (-.55, 1.42), (.75, 1.45), (1.45, .98), (2.25, .86),
            (2.38, .6), (2.3, .32)]
    bm = bmesh.new()
    vs0 = [bm.verts.new((px, -.88, pz)) for px, pz in prof]
    f0 = bm.faces.new(vs0)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f0])
    bmesh.ops.translate(bm, vec=(0, 1.76, 0), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bm_to_mesh(bm, name)
    root = bpy.data.objects.new(name, None); coll_.objects.link(root); root.location = (x, y, 0); root.rotation_euler = (0, 0, rotz)
    body = obj(name + "_body", me, coll_); body.parent = root
    paint = mat(f"carpaint_{name}", color, metal=.65, rough=.28, coat=1.0)
    glass = bpy.data.materials.get("car_glass") or mat("car_glass", (.02, .025, .03), metal=.2, rough=.03, coat=1)
    body.data.materials.append(paint); body.data.materials.append(glass)
    for p in body.data.polygons:
        c = p.center
        if c.z > 1.0 and abs(p.normal.y) > .7 and -0.6 < c.x < 1.35: p.material_index = 1   # side windows
        if p.normal.z > .3 and (-1.15 < c.x < -.5 or .8 < c.x < 1.45): p.material_index = 1  # windshields
    bevel(body, .06, 3, 30)
    sub = body.modifiers.new("Sub", "SUBSURF"); sub.levels = sub.render_levels = 1
    body.data.shade_smooth()
    tire = bpy.data.materials.get("tire") or mat("tire", (.02, .02, .02), rough=.75)
    rim = bpy.data.materials.get("rim") or mat("rim", (.6, .6, .62), metal=1, rough=.22)
    for i, (wx, wy) in enumerate(((-1.45, -.82), (-1.45, .82), (1.5, -.82), (1.5, .82))):
        w = obj(f"{name}_wheel{i}", cyl_mesh(f"{name}_wheel{i}", .34, .24, 24, origin_bottom=False), coll_, (wx, wy, .34), (math.pi / 2, 0, 0))
        w.parent = root; w.data.materials.append(tire); bevel(w, .05, 2); w.data.shade_smooth()
        r_ = obj(f"{name}_rim{i}", cyl_mesh(f"{name}_rim{i}", .22, .26, 16, origin_bottom=False), coll_, (wx, wy, .34), (math.pi / 2, 0, 0))
        r_.parent = root; r_.data.materials.append(rim)
    hl = bpy.data.materials.get("headlight") or emissive("headlight", (1, .95, .85), 8)
    tl = bpy.data.materials.get("taillight") or emissive("taillight", (1, .03, .02), 6)
    for sy_ in (-1, 1):
        h = obj(f"{name}_hl{sy_}", box_mesh(f"{name}_hl{sy_}", .06, .38, .1), coll_, (2.36, sy_ * .58, .72)); h.parent = root; h.data.materials.append(hl)
        t = obj(f"{name}_tl{sy_}", box_mesh(f"{name}_tl{sy_}", .06, .4, .1), coll_, (-2.39, sy_ * .6, .76)); t.parent = root; t.data.materials.append(tl)
    return root


CARS = [((-4.2, 26, math.pi / 2, (.55, .02, .03)), "car_red"), ((4.1, -24, -math.pi / 2, (.02, .03, .05)), "car_black"),
        ((5.0, 9.5, -math.pi / 2 + .5, (.7, .7, .72)), "car_silver"), ((-3.6, -12, math.pi / 2 - .3, (.05, .12, .3)), "car_blue"),
        ((-11.5, 40, math.pi / 2, (.9, .9, .88)), "car_white_parked"), ((11.6, 52, -math.pi / 2, (.08, .08, .08)), "car_parked2"),
        ((3.8, 60, -math.pi / 2, (.6, .45, .1)), "car_taxi"), ((-4.0, -48, math.pi / 2, (.25, .27, .25)), "car_grey")]
for i, ((x, y, rz, c), nm) in enumerate(CARS):
    car(nm, x, y, rz, c, i)

# ---------------- street furniture ----------------
bin_m = mat("bin_green", (.04, .12, .07), metal=.6, rough=.45)
for k, (x, y) in enumerate(((10.2, 18), (-10.2, -20), (10.2, -36), (-10.2, 33))):
    b = obj(f"bin_{k}", cyl_mesh(f"bin_{k}", .32, .95, 16), cP, (x, y, CURB_H)); b.data.materials.append(bin_m); bevel(b, .02, 2)
hyd = mat("hydrant", (.6, .05, .03), metal=.3, rough=.4)
for k, (x, y) in enumerate(((9.0, 22), (-9.0, -16))):
    h = obj(f"hydrant_{k}", cyl_mesh(f"hydrant_{k}", .16, .75, 16, .12), cP, (x, y, CURB_H)); h.data.materials.append(hyd)
# bus shelter
glass_sh = mat("shelter_glass", (.7, .8, .85), rough=.05, trans=.9)
sh_root = obj("bus_shelter", box_mesh("bus_shelter_roof", 1.8, 5.0, .12), cP, (11.0, 30, 2.6 + CURB_H)); sh_root.data.materials.append(pole_m)
for k, yy in enumerate((-2.4, 2.4)):
    p = obj(f"shelter_post{k}", box_mesh(f"shelter_post{k}", .08, .08, 2.6), cP, (11.8, 30 + yy, CURB_H)); p.data.materials.append(pole_m)
bk = obj("shelter_back", box_mesh("shelter_back", .03, 4.8, 2.2), cP, (11.85, 30, .2 + CURB_H)); bk.data.materials.append(glass_sh)
ad = obj("shelter_ad", box_mesh("shelter_ad", .05, 1.3, 1.8), cP, (11.8, 32.6, .3 + CURB_H)); ad.data.materials.append(emissive("ad_panel", (.95, .7, .5), 4))
# trees in sidewalk pits
bark = mat("bark", (.08, .06, .045), rough=.9); leaf = mat("leaves", (.06, .1, .04), rough=.7, sss=.1)
for k, y in enumerate(range(-90, 150, 16)):
    for side in (-1, 1):
        if abs(y) < 20: continue
        rr = rng(k * 2 + side)
        x = side * (ROAD_W + 3.2); tr = obj(f"tree_{k}_{side}", cyl_mesh(f"tree_{k}_{side}", .14, 3.4, 8, .09), cP, (x, y + 5, CURB_H)); tr.data.materials.append(bark)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            v.co *= 1 + rr.uniform(-.25, .25)
        bmesh.ops.scale(bm, vec=(1.6, 1.6, 1.3), verts=bm.verts)
        cn = obj(f"crown_{k}_{side}", bm_to_mesh(bm, f"crown_{k}_{side}"), cP, (x, y + 5, 4.6 + CURB_H)); cn.data.materials.append(leaf)
        d = cn.modifiers.new("Disp", "DISPLACE"); tx = bpy.data.textures.get("leafclump") or bpy.data.textures.new("leafclump", "VORONOI")
        tx.noise_scale = .35; d.texture = tx; d.strength = .5; cn.data.shade_smooth()

result = {"objects": len(root.all_objects), "buildings": len(cB.objects), "props": len(cP.objects), "cars": len(cC.objects)}
print(result)
