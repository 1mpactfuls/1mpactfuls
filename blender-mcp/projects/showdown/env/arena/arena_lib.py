"""Arena helpers: re-exports ../envlib (shader-expression builder, interior mapping, fracture) + arena-specific bits.
Run inside Blender 5.3."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ENVDIR = os.path.dirname(HERE)
ROOT = os.path.dirname(ENVDIR)
for p in (HERE, ENVDIR, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)
import envlib as E                      # noqa
from envlib import NB, S, new_mat, pbr_maps, interior, quad, bm_box, bm_cyl, mesh_from_bm, planar_uv, voronoi_cells, hull_mesh  # noqa
import lib                              # noqa
from lib import coll, obj, bm_to_mesh, rng, set_mat  # noqa

OUT = "/tmp/blender-projects/showdown/env/arena/"
ASSET_ARENA = "/tmp/blender-projects/showdown/assets/arena/"
E.TEX_DIRS.append(ASSET_ARENA + "tex/")
E.TEX_SIZE.update({"asphalt_04": 3.0, "brushed_concrete_03": 3.0, "beige_wall_001": 3.0, "brick_wall_006": 2.5, "brick_4": 2.5})

# street layout constants (shared with ../citylayout.py convention)
ROAD_W, WALK, CURB_H, CORNER_R = 8.0, 12.5, 0.15, 4.0
BLINE = WALK + 0.2


def tree():
    """ARENA / ARENA_LIGHTS / ARENA_review_cams / ARENA_destructible collection tree (created once)."""
    sc = bpy.context.scene
    d = {}
    def c(name, parent):
        x = bpy.data.collections.get(name)
        if x is None:
            x = bpy.data.collections.new(name); parent.children.link(x)
        return x
    d["ARENA"] = c("ARENA", sc.collection)
    for k in ("ground", "buildings", "props", "cars", "destructible"):
        d[k] = c("ARENA_" + k, d["ARENA"])
    d["lights"] = c("ARENA_LIGHTS", sc.collection)
    d["cams"] = c("ARENA_review_cams", sc.collection)
    d["dest"] = c("ARENA_destructible", sc.collection)
    d["destructible"] = d["dest"]
    return d


def open_checkpoint(name):
    bpy.ops.wm.open_mainfile(filepath=OUT + name)


def save_checkpoint(name):
    bpy.ops.wm.save_as_mainfile(filepath=OUT + name, compress=True)
    print("SAVED", OUT + name, flush=True)


def smoothstep_arc(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def poly_prism(name, pts, z0, z1, mat_top=0, mat_side=0, uv_scale=1.0):
    """Extrude a CCW 2D polygon from z0 to z1 (flat top). UV = world xy."""
    bm = bmesh.new()
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    ft = bm.faces.new(top)
    if ft.normal.z < 0:
        ft.normal_flip()
    ft.material_index = mat_top
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.material_index = mat_side
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[ft])
    me = bm_to_mesh(bm, name)
    planar_uv(me, uv_scale, "BOX")
    return me
