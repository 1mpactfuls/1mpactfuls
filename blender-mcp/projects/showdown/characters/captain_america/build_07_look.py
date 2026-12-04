"""Stage 7 (cap_v06 -> cap_v07): look-dev pass from the first turnaround render: darker navy suit, lighter gunmetal armour, dark leather
gloves/boots (reduced AO wear), deeper brown straps."""
import bpy, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_v06.blend")
def principled(m): return [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
def tint_base(m, rgb):
    p = principled(m); nt = m.node_tree; lk = p.inputs['Base Color'].links[0]
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    mx.inputs[7].default_value = (*rgb, 1.0)
    nt.links.new(lk.from_socket, mx.inputs[6]); nt.links.new(mx.outputs[2], p.inputs['Base Color'])
suit = bpy.data.materials["CAP_suit"]; tint_base(suit, (0.42, 0.42, 0.46))
p = principled(suit); p.inputs['Sheen Weight'].default_value = 0.10; p.inputs['Roughness'].default_value = 0.66
arm = bpy.data.materials["CAP_armor"]; tint_base(arm, (1.9, 1.9, 1.95)); principled(arm).inputs['Metallic'].default_value = 0.62
for m in (bpy.data.materials["CAP_leather"],):
    for n in m.node_tree.nodes:
        if n.type == 'AMBIENT_OCCLUSION': n.inputs['Distance'].default_value = 0.0010
# separate glove/boot material so wear never greys them out
lg = bpy.data.materials["CAP_leather"].copy(); lg.name = "CAP_leather_dark"
for n in lg.node_tree.nodes:
    if n.type == 'AMBIENT_OCCLUSION': n.inputs['Distance'].default_value = 0.0004
for nm in ("gloves", "boots"):
    o = bpy.data.objects["GEO_captain_america_" + nm]; o.data.materials.clear(); o.data.materials.append(lg)
bpy.data.objects["GEO_captain_america_gloves"].color = (0.025, 0.022, 0.02, 1.0)
bpy.data.objects["GEO_captain_america_boots"].color = (0.06, 0.04, 0.03, 0.95)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get("cap_role") == "leather" and not any(k in o.name for k in ("gloves", "boots", "boom", "shield")):
        o.color = (0.15, 0.07, 0.03, 1.0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v07.blend")
print("saved v07")
