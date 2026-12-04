"""Step 1: fresh scene, world (HDRI, no world volume), ground: road, sidewalks, kerbs, manholes, drains. -> arena_v01.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_mats import *

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
C = tree()
Y0, Y1, X1 = -220.0, 420.0, 260.0

# ---- world: HDRI dusk, rotated so the warm horizon sits down the +Y avenue. NO volume on the world.
w = bpy.data.worlds.new("ARENA_world"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(30))
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load("/tmp/blender-projects/showdown/assets/hdri/the_sky_is_on_fire_2k.hdr")
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.0
wo = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], wo.inputs[0])

# ---- materials
road = road_mat("arena_road")
pave = pave_mat("arena_pavement")
kerb = box_pbr_mat("arena_kerb", "concrete_floor_worn_001", 3.0, (.75, .75, .76), damp=.6)
under = simple_mat("arena_dark_subgrade", (.012, .012, .014), rough=.9)
gc = C["ground"]

# ---- road: one big subdivided-free plane (shader does the detail); centre hole left for DEST_slab
def road_plane():
    bm = bmesh.new()
    xs = [-X1, -4.0, 4.0, X1]; ys = [Y0, -4.0, 4.0, Y1]
    vs = [[bm.verts.new((x, y, 0)) for x in xs] for y in ys]
    for j in range(3):
        for i in range(3):
            if i == 1 and j == 1:
                continue   # slab hole
            bm.faces.new((vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]))
    me = bm_to_mesh(bm, "road_mesh"); me.materials.append(road)
    planar_uv(me, 1.0, "XY")
    return me
obj("ROAD", road_plane(), gc)
# subgrade under slab hole (visible once the slab breaks)
sg = bmesh.new(); bm_box(sg, -4.0, 4.0, -4.0, 4.0, -.6, -.5)
me = bm_to_mesh(sg, "subgrade"); me.materials.append(under); obj("ROAD_subgrade", me, gc)

# ---- sidewalks (4 L-shaped corners) with rounded kerb corners; z = .15
def side_poly(sx, sy):
    pts = [(8, Y1 if sy > 0 else 0)]
    return None
sidewalk_mesh = {}
for sx in (1, -1):
    for sy in (1, -1):
        L = lambda p: (p[0] * sx, p[1] * sy)
        arc = smoothstep_arc(12, 12, CORNER_R, math.pi, 1.5 * math.pi, 10)   # (8,12) -> (12,8) bulging toward origin
        pts = [(8, Y1), (8, 12)] + arc[1:-1] + [(12, 8), (X1, 8), (X1, WALK), (WALK, WALK), (WALK, Y1)]
        pts = [L(p) for p in pts]
        if sx * sy < 0:
            pts = pts[::-1]
        # clamp the far extent for the Y<0 side
        pts = [(x, max(y, Y0)) for x, y in pts]
        me = poly_prism(f"sw_{sx}{sy}", pts, -.05, CURB_H, 0, 1, 1.0)
        me.materials.append(pave); me.materials.append(kerb)
        o = obj(f"SIDEWALK_{'E' if sx>0 else 'W'}{'N' if sy>0 else 'S'}", me, gc)
# kerb face bevel: tiny chamfer so the edge catches light
for o in gc.objects:
    if o.name.startswith("SIDEWALK"):
        b = o.modifiers.new("bevel", "BEVEL"); b.width = .02; b.segments = 2; b.limit_method = "ANGLE"
        o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))
# block interiors (alleys): ground at sidewalk level so no void shows between buildings
for sx in (1, -1):
    for sy in (1, -1):
        pts = [(WALK * sx, WALK * sy), (X1 * sx, WALK * sy), (X1 * sx, (Y1 if sy > 0 else Y0)), (WALK * sx, (Y1 if sy > 0 else Y0))]
        if sx * sy < 0: pts = pts[::-1]
        me = poly_prism(f"blk_{sx}{sy}", pts, -.05, CURB_H - .01, 0, 0, 1.0); me.materials.append(pave)
        obj(f"BLOCK_GROUND_{sx}{sy}", me, gc)

# ---- manholes & drains (real geometry, linked duplicates)
mh = None
try:
    objs = E.append_model("water_manhole_cover")
    for o in objs.values():
        if o.type == "MESH": mh = o
except Exception as e:
    print("manhole asset failed", e)
if mh is not None:
    bb = [mh.matrix_world @ Vector(c) for c in mh.bound_box]
    size = max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb))
    sc_ = 0.75 / max(size, 1e-3)
    mh.users_collection[0].objects.unlink(mh) if mh.users_collection else None
    gc.objects.link(mh); mh.name = "MANHOLE_src"; mh.location = (2.2, 9.5, 0.004); mh.scale = (sc_, sc_, sc_)
    spots = [(2.2, 9.5), (-5.5, -14.0), (5.8, 3.5), (-3.0, 14.5), (9.8, -6.0), (-1.5, -8.5)]
    for i, (x, y) in enumerate(spots[1:], 1):
        E.instance(mh, f"MANHOLE_{i}", gc, (x, y, 0.004), (0, 0, i * 1.1), (sc_, sc_, sc_))
    mh.hide_render = False
# storm drains along the kerb (grate = dark box + slits via dark material)
grate_m = simple_mat("drain_grate", (.03, .03, .035), rough=.35, metal=.9)
gm = bmesh.new()
bm_box(gm, -.45, .45, -.18, .18, -.01, .012)
for k in range(-4, 5):
    bm_box(gm, k * .1 - .02, k * .1 + .02, -.2, .2, -.04, .02)
me = bm_to_mesh(gm, "drain_grate"); me.materials.append(grate_m)
drain_src = obj("DRAIN_src", me, gc, (7.55, -10.0, 0.0), (0, 0, math.pi / 2))
for i, (x, y, r) in enumerate([(7.6, 15.0, 90), (-7.6, 16.0, 90), (-7.6, -12.0, 90), (7.6, -25.0, 90), (12.0, 7.6, 0), (-13.0, -7.6, 0), (14.0, 7.6, 0)]):
    E.instance(drain_src, f"DRAIN_{i}", gc, (x, y, 0.0), (0, 0, math.radians(r)))

# ---- global render defaults (presets overwrite)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.unit_settings.system = "METRIC"
save_checkpoint("arena_v01.blend")
