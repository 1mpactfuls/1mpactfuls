import bpy, bmesh, math, os
OUT = "/tmp/blender-projects/smoke"  # scratch output; never committed
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
# objects
bpy.ops.mesh.primitive_plane_add(size=12); floor = bpy.context.view_layer.objects.active; floor.name = "Floor"
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 1.2)); ball = bpy.context.view_layer.objects.active; ball.name = "Hero"
bpy.ops.mesh.primitive_cube_add(size=1.2, location=(2.5, 0.5, 0.6)); box = bpy.context.view_layer.objects.active; box.name = "Crate"
# modify mesh: bmesh extrude top face + bevel modifier applied
bm = bmesh.new(); bm.from_mesh(box.data); bm.faces.ensure_lookup_table()
top = max(bm.faces, key=lambda f: f.calc_center_median().z)
r = bmesh.ops.extrude_face_region(bm, geom=[top]); v = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=v, vec=(0, 0, 0.6)); bm.to_mesh(box.data); bm.free()
m = box.modifiers.new("Bevel", "BEVEL"); m.width = 0.08; m.segments = 3
with bpy.context.temp_override(object=box, active_object=box, selected_objects=[box]): bpy.ops.object.modifier_apply(modifier="Bevel")
box.data.shade_smooth(); ball.data.shade_smooth()
# materials
def mat(name, rgb, metal=0.0, rough=0.5, emit=None):
    mt = bpy.data.materials.new(name); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = 3
    return mt
ball.data.materials.append(mat("Gold", (1.0, 0.766, 0.336), 1, 0.3))
box.data.materials.append(mat("Crate", (0.553, 0.359, 0.192), 0, 0.6))
floor.data.materials.append(mat("Concrete", (0.4, 0.38, 0.35), 0, 0.9))
# lighting: three-point
def light(n, t, loc, e, col=(1, 1, 1)):
    d = bpy.data.lights.new(n, t); d.energy = e; d.color = col; o = bpy.data.objects.new(n, d); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new("TRACK_TO"); c.target = ball; return o
light("Key", "AREA", (4, -4, 5), 600); light("Fill", "AREA", (-5, -3, 3), 180); light("Rim", "SPOT", (-1, 5, 4), 500, (1, .8, .6))
# camera
cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); cam.location = (6, -7, 4)
cam.constraints.new("TRACK_TO").target = ball; sc.camera = cam
# animation
sc.frame_start, sc.frame_end = 1, 48
ball.location.z = 1.2; ball.keyframe_insert("location", frame=1)
ball.location.z = 3.0; ball.keyframe_insert("location", frame=24)
ball.location.z = 1.2; ball.keyframe_insert("location", frame=48)
box.rotation_euler.z = 0; box.keyframe_insert("rotation_euler", frame=1); box.rotation_euler.z = math.pi; box.keyframe_insert("rotation_euler", frame=48)
# save + export
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/smoke.blend")
win = bpy.context.window_manager.windows[0]
ctx = dict(window=win, screen=win.screen, area=next(a for a in win.screen.areas if a.type == "VIEW_3D"), active_object=ball, object=ball, selected_objects=[ball, box, floor])
with bpy.context.temp_override(**ctx): bpy.ops.export_scene.gltf(filepath=OUT + "/smoke.glb", export_format="GLB", export_animations=True, export_lights=True, export_cameras=True)
with bpy.context.temp_override(**ctx): bpy.ops.export_scene.fbx(filepath=OUT + "/smoke.fbx", bake_anim=True)
print({"objects": [o.name for o in sc.objects], "files": {f: os.path.getsize(OUT + "/" + f) for f in os.listdir(OUT)},
       "anim": [ (o.name, len(o.animation_data.action.fcurves) if o.animation_data and o.animation_data.action and hasattr(o.animation_data.action,'fcurves') else 'layered') for o in (ball, box)]})
