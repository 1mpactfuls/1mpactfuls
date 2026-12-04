"""Stage 9d (w3 -> cap_v09): skin tone tweak (less orange, stronger pores), packs images, saves the checkpoint."""
import bpy, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
bpy.ops.wm.open_mainfile(filepath=OUT + "/cap_w3.blend")
sk = bpy.data.materials["CAP_skin"]; nt = sk.node_tree; pr = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
lk = [l for l in nt.links if l.to_socket == pr.inputs['Base Color']][0]; src = lk.from_socket; nt.links.remove(lk)
hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.8; hs.inputs['Value'].default_value = 0.93; hs.inputs['Hue'].default_value = 0.49
nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], pr.inputs['Base Color'])
for n in nt.nodes:
    if n.type == 'BUMP': n.inputs['Strength'].default_value = 0.35
bpy.ops.file.pack_all()
print("images", [(i.name, i.packed_file is not None) for i in bpy.data.images])
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/cap_v09.blend")
