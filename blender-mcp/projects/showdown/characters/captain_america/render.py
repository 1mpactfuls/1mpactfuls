"""Render helper. blender -b file.blend --gpu-backend opengl -t 3 --python render.py -- OUTDIR PREFIX ENGINE W H SAMPLES LIGHT SHOT[,SHOT...] [POSE_ACTION]
ENGINE eevee|cycles ; LIGHT studio|dusk ; shots: front q3 side back face hands shieldF shieldB full_q3 hero"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--")+1:]
outdir, prefix, engine, W, H, S, light, shots = a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5]), a[6], a[7].split(",")
action = a[8] if len(a) > 8 else None
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
if engine == "cycles":
    sc.render.engine = 'CYCLES'; sc.cycles.samples = S; sc.cycles.device='CPU'
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    import os as _o
    if _o.environ.get('CYC_TIME'): sc.cycles.time_limit = float(_o.environ['CYC_TIME'])
else:
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = S
    try: sc.eevee.use_raytracing = (__import__('os').environ.get('RT','1')=='1')
    except Exception: pass
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.identifier for l in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
sc.render.image_settings.file_format = 'PNG'
# remove old rig lights/cams
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA') or o.name.startswith('STUDIO_'): bpy.data.objects.remove(o, do_unlink=True)
# world
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], out.inputs[0])
col = bpy.data.collections.get("STUDIO_RIG") or bpy.data.collections.new("STUDIO_RIG")
if col.name not in sc.collection.children: sc.collection.children.link(col)
def L(name, kind, loc, energy, size, color=(1,1,1), target=(0,0,1.1)):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size; d.shape='RECTANGLE'; d.size_y=size*1.5
    o = bpy.data.objects.new(name, d); col.objects.link(o); o.location = loc
    c = o.constraints.new('TRACK_TO'); empty_t.append(1)
    t = bpy.data.objects.new(name+"_t", None); t.location = target; col.objects.link(t)
    c.target = t; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
    return o
empty_t = []
if light == "studio":
    tcg = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'
    sepz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tcg.outputs['Generated'], sepz.inputs[0])
    rmp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(sepz.outputs['Z'], rmp.inputs['Fac'])
    rmp.color_ramp.elements[0].position = 0.15; rmp.color_ramp.elements[0].color = (0.02, 0.022, 0.03, 1); rmp.color_ramp.elements[1].position = 0.9; rmp.color_ramp.elements[1].color = (0.45, 0.5, 0.58, 1)
    e_ = rmp.color_ramp.elements.new(0.5); e_.color = (0.1, 0.11, 0.13, 1)
    nt.links.new(rmp.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 1.5
    L("STUDIO_key",'AREA',(-2.2,-2.8,2.8),float(os.environ.get('KEYP','520')),2.0,(1,.95,.9))
    L("STUDIO_fill",'AREA',(3.0,-2.2,1.4),150,3.0,(.85,.92,1))
    L("STUDIO_rim",'AREA',(1.8,3.0,2.6),520,1.5,(1,1,1))
    L("STUDIO_rim2",'AREA',(-2.5,2.5,2.2),300,1.5,(.8,.9,1))
else:
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load("/tmp/blender-projects/showdown/assets/hdri/the_sky_is_on_fire_2k.hdr")
    mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
    mp.inputs['Rotation'].default_value[2] = math.radians(float(__import__('os').environ.get('HDRI_ROT','200')))
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    L("STUDIO_rim",'AREA',(2.0,3.2,2.4),1400,1.5,(.75,.85,1))
    L("STUDIO_key",'AREA',(-2.6,-2.6,2.2),520,2.0,(1,.85,.7))
# floor
import bmesh
me = bpy.data.meshes.new("floor"); fl = bpy.data.objects.new("STUDIO_floor", me); col.objects.link(fl)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=6, segments=64); bm.to_mesh(me); bm.free()
fm = bpy.data.materials.new("floor"); fm.use_nodes=True
fm.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value=(.045,.047,.055,1); fm.node_tree.nodes["Principled BSDF"].inputs['Roughness'].default_value=.55
me.materials.append(fm); fl.location.z = -0.031   # boot soles sit slightly below z=0
# pose
rig = bpy.data.objects.get("RIG_captain_america")
if action and rig:
    ac = bpy.data.actions.get(action)
    if ac:
        rig.animation_data_create().action = ac
        try: rig.animation_data.action_slot = ac.slots[0]
        except Exception: pass
        sc.frame_set(1)
if os.environ.get("POSE") == "fist":
    from mathutils import Matrix
    def _upd(): bpy.context.view_layer.update()
    def _rotw(name, axis, deg):
        pb = rig.pose.bones[name]; _upd(); head = pb.head.copy()
        R_ = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head); pb.matrix = R_ @ pb.matrix; _upd()
    for sg, sf in ((1, ".L"), (-1, ".R")):
        for f in ("index", "middle", "ring", "pinky"):
            for k, a_ in ((1, 80), (2, 95), (3, 70)): _rotw("%s.%02d%s" % (f, k, sf), 'Y', sg*a_)
        for k, a_ in ((1, 40), (2, 45), (3, 30)): _rotw("thumb.%02d%s" % (k, sf), 'Y', sg*a_)
CAMS = {  # name: (cam loc, target, focal)
 "front": ((0,-6.6,1.0),(0,0,0.93),60), "q3": ((4.0,-5.2,1.25),(0,0,0.93),60),
 "side": ((6.6,0,1.0),(0,0,0.93),60), "back": ((0,6.6,1.0),(0,0,0.93),60),
 "face": ((0.0,-1.2,1.68),(0,0,1.68),85), "hands": ((0.55,-1.0,0.95),(0.1,0,0.85),50),
 "shieldF": ((0,-3.2,1.1),(0,0,1.1),50), "shieldB": ((0,3.2,1.1),(0,0,1.1),50),
 "hero": ((2.6,-3.6,1.1),(0,0,1.0),55), "boot": ((1.0,-0.85,0.35),(0.22,-0.02,0.12),60), "fist": ((-0.78,-0.48,0.56),(-0.47,-0.14,0.84),85), "face2": ((0.45,-1.15,1.7),(0,0,1.69),85), "full_q3": ((3.4,-4.4,1.25),(0,0,0.95),50),
}
import json, os
camfile = os.environ.get("CAMJSON")
if camfile and os.path.exists(camfile): CAMS.update({k:tuple(map(lambda x: tuple(x) if isinstance(x,list) else x, v)) for k,v in json.load(open(camfile)).items()})
cd = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("STUDIO_cam", cd); col.objects.link(co); sc.camera = co
cd.clip_end = 100
for s in shots:
    loc, tgt, f = CAMS[s]
    co.location = loc; cd.lens = f
    d = Vector(tgt) - Vector(loc); co.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = f"{outdir}/{prefix}_{s}.png"
    import time; t0=time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", s, round(time.time()-t0,1), "s")
    import json as _j; _tf=outdir+"/"+prefix+"_timings.json"; _d=_j.load(open(_tf)) if os.path.exists(_tf) else {}; _d[s]=round(time.time()-t0,1); _j.dump(_d,open(_tf,"w"))
