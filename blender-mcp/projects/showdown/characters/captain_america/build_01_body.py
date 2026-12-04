"""Stage 1: import CC0 realistic male base, bake multires level 1, scale to 1.88 m, V-taper reshape."""
import bpy, bmesh, math, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(HB) as (a, b):
    b.collections = ["Body Male - Realistic"]
src = b.collections[0]
bpy.context.scene.collection.children.link(src)
body = src.objects["GEO-body_male_realistic"]
body.name = "GEO_captain_america_body"
for o in src.all_objects:
    if o.type=='MESH' and 'eye' in o.name: print("eye", o.name, o.location)
for o in list(src.all_objects):
    if 'eye' in o.name: bpy.data.objects.remove(o, do_unlink=True)
body.location = (0,0,0); body.rotation_euler=(0,0,0)
body.parent=None
mr = [m for m in body.modifiers if m.type=='MULTIRES'][0]
mr.levels = 1; mr.sculpt_levels=1; mr.render_levels=1
activate(body)
bpy.ops.object.modifier_apply(modifier=mr.name)
print("verts", len(body.data.vertices), "tris", tri_count([body]))
bb=[body.matrix_world@Vector(c) for c in body.bound_box]
print("bbox", min(v.z for v in bb), max(v.z for v in bb), min(v.x for v in bb), max(v.x for v in bb), min(v.y for v in bb), max(v.y for v in bb))

# ---- scale to 1.88 m, feet on floor
me = body.data
zmin = min(v.co.z for v in me.vertices); zmax = max(v.co.z for v in me.vertices)
k = 1.88/(zmax-zmin)
for v in me.vertices:
    v.co = Vector((v.co.x*k, v.co.y*k, (v.co.z-zmin)*k))
body.location=(0,0,0); body.scale=(1,1,1)
def bump(z, c, w):
    t = (z-c)/w
    return math.exp(-t*t)
# ---- V-taper: broaden delts/lats, cinch waist, thicker neck/traps
for v in me.vertices:
    x,y,z = v.co
    fx = 1 + 0.075*bump(z,1.47,0.17) + 0.03*bump(z,1.33,0.1) - 0.035*bump(z,1.10,0.10)
    fy = 1 + 0.03*bump(z,1.38,0.15) - 0.02*bump(z,1.10,0.1)
    nx, ny, nz = x*fx, y*fy, z
    # traps: lift upper shoulder line toward neck
    if abs(x) < 0.22 and 1.52 < z < 1.66 and y > -0.12:
        tw = bump(abs(x), 0.14, 0.09)*bump(z,1.56,0.05)
        nz += 0.012*tw
    # neck thickness
    if 1.58 < z < 1.69 and abs(x) < 0.1:
        s_ = 1 + 0.09*bump(z,1.63,0.05)
        ny = (y+0.01)*s_-0.01; nx = nx*s_
    v.co = Vector((nx,ny,nz))
me.update(); me.calc_normals_split() if hasattr(me,'calc_normals_split') else None
body.data.shade_smooth()
c = coll("CH_captain_america"); 
for uc in list(body.users_collection): uc.objects.unlink(body)
c.objects.link(body)
for cc in list(bpy.data.collections):
    if cc.name.startswith("Body Male"): bpy.data.collections.remove(cc)
print("final bbox z", min(v.co.z for v in me.vertices), max(v.co.z for v in me.vertices), "w", max(v.co.x for v in me.vertices)-min(v.co.x for v in me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/cap_v01.blend")
