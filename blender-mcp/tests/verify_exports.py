import bpy
D="/tmp/blender-projects/smoke/"
def summary(tag):
    obs=bpy.context.scene.objects
    anim=sorted(o.name for o in bpy.data.objects if o.animation_data and o.animation_data.action)
    print("VERIFY",tag,"objects",len(obs),sorted(o.type for o in obs).count('MESH'),"meshes | lights",sum(o.type=='LIGHT' for o in obs),"| cams",sum(o.type=='CAMERA' for o in obs),"| mats",sorted(m.name for m in bpy.data.materials)[:5],"| animated",anim)
bpy.ops.wm.open_mainfile(filepath=D+"smoke.blend"); summary(".blend")
bpy.ops.wm.read_homefile(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+"smoke.glb"); summary(".glb")
bpy.ops.wm.read_homefile(use_empty=True); bpy.ops.import_scene.fbx(filepath=D+"smoke.fbx"); summary(".fbx")
