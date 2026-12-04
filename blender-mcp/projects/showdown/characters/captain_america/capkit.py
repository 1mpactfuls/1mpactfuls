"""Shared helpers for the Captain America build (run inside Blender 5.3)."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
OUT = "/tmp/blender-projects/showdown/characters/captain_america"
HB = "/tmp/blender-projects/showdown/assets/hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
HDRI = "/tmp/blender-projects/showdown/assets/hdri/the_sky_is_on_fire_2k.hdr"
SH_LIB = "/home/user/1mpactfuls/blender-mcp/projects/showdown"
sys.path.insert(0, SH_LIB)

def args():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []

def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def move_to(o, c):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    c.objects.link(o)

def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        n += sum(len(p.vertices)-2 for p in me.polygons); e.to_mesh_clear()
    return n

def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o

def apply_mods(o, skip_types=()):
    activate(o)
    for m in list(o.modifiers):
        if m.type in skip_types: continue
        try: bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as ex: print("apply fail", m.name, ex)
