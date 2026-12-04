"""Stage 8 (cap_v07 -> cap_v08): boots had ~50% inverted face normals + 25 spike vertices; rebuild glove/boot materials as explicit dark leather."""
import bpy, bmesh, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from capmat import G, M, lin
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v07.blend")
body = bpy.data.objects["GEO_captain_america_body"]
bb = bmesh.new(); bb.from_mesh(body.data); tree = BVHTree.FromBMesh(bb)
boots = bpy.data.objects["GEO_captain_america_boots"]
bm = bmesh.new(); bm.from_mesh(boots.data)
far = [v for v in bm.verts if (tree.find_nearest(v.co)[3] or 0) > 0.05]
bmesh.ops.delete(bm, geom=far, context='VERTS')
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
lv = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=lv, context='VERTS')
bm.to_mesh(boots.data); bm.free(); boots.data.shade_smooth(); boots.data.update()
print("boot spikes removed", len(far))
def leather_dark(name, hexcol, sole=False, rough=0.5):
    g = M(name); p, o = g.princ(); rp = g.rp()
    vo = g.n('ShaderNodeTexVoronoi', inputs={'Scale': 650, 'Randomness': 1.0}); g.L(rp, vo.inputs['Vector'])
    grain = g.maprange(vo.outputs['Distance'], 0.15, 0.55, 1, 0)
    bign = g.noise(rp, 12, 4, 0.55).outputs['Fac']
    col = g.mix(lin(hexcol), lin("#241811") if not sole else lin("#2a1c13"), g.maprange(bign, 0.35, 0.7, 0, 1))
    if sole:
        sz = g.sep(rp).outputs['Z']; col = g.mix(col, lin("#070707"), g.maprange(sz, 0.036, 0.028, 0, 1))
    g.L(col, p.inputs['Base Color'])
    g.L(g.math('ADD', g.maprange(bign, 0.3, 0.7, rough - 0.08, rough + 0.1), 0.0), p.inputs['Roughness'])
    g.L(g.bump(g.math('ADD', g.math('MULTIPLY', grain, 0.8), g.math('MULTIPLY', bign, 0.2)), 0.3, 0.0012), p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.12; p.inputs['Specular IOR Level'].default_value = 0.5
    return g.m
mg = leather_dark("CAP_glove", "#0e0b09", rough=0.46); mb = leather_dark("CAP_boot", "#1a110b", sole=True, rough=0.5)
for nm, m in (("gloves", mg), ("boots", mb)):
    o = bpy.data.objects["GEO_captain_america_" + nm]; o.data.materials.clear(); o.data.materials.append(m)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v08.blend")
print("saved v08")
