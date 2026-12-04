"""Draft Duel: 360° arena backdrops (equirectangular) rendered in Cycles.
Run: blender -b --factory-startup --python arenas.py -- [width] [samples] [theme ...]"""
import bpy, math, random, os, sys
from mathutils import Vector
OUT = "/tmp/blender-projects/draft-duel"; os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
W = int(argv[0]) if argv else 2048; SAMPLES = int(argv[1]) if len(argv) > 1 else 48
THEMES = argv[2:] or ["cosmic", "city", "temple", "lab", "inferno"]

def reset():
    bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = W, W // 2; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 86
    cd = bpy.data.cameras.new("pano"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"
    cam = bpy.data.objects.new("pano", cd); cam.location = (0, 0, 1.7); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2); sc.collection.objects.link(cam); sc.camera = cam
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; random.seed(7); return sc, w.node_tree
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k.startswith("i_"): n.inputs[k[2:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def ramp(nt, stops):
    r = N(nt, "ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1); el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]: e = el.new(p); e.color = (*c, 1)
    return r
def sky(nt, grad, nebula=None, stars=1.0, strength=1.0):
    """grad: list of (height 0..1, rgb) from horizon-ish to zenith; nebula: (rgb_a, rgb_b, amount)."""
    out = nt.nodes["World Output"]; bg = nt.nodes["Background"]; bg.inputs[1].default_value = strength
    tc = N(nt, "ShaderNodeTexCoord"); sep = N(nt, "ShaderNodeSeparateXYZ"); L(nt, tc.outputs["Generated"], sep.inputs[0])
    mp = N(nt, "ShaderNodeMapRange", i_From_Min=-.2, i_From_Max=1.0); L(nt, sep.outputs[2], mp.inputs[0])
    g = ramp(nt, grad); L(nt, mp.outputs[0], g.inputs[0]); col = g.outputs[0]
    if nebula:
        nz = N(nt, "ShaderNodeTexNoise", i_Scale=1.6, i_Detail=8.0, i_Roughness=.62); L(nt, tc.outputs["Generated"], nz.inputs["Vector"])
        r2 = ramp(nt, [(.42, (0, 0, 0)), (.55, nebula[0]), (.72, nebula[1])])
        L(nt, nz.outputs["Fac"], r2.inputs[0])
        add = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", i_Factor=nebula[2]); L(nt, col, add.inputs[6]); L(nt, r2.outputs[0], add.inputs[7]); col = add.outputs[2]
    if stars:
        vo = N(nt, "ShaderNodeTexVoronoi", i_Scale=420.0); L(nt, tc.outputs["Generated"], vo.inputs["Vector"])
        sr = ramp(nt, [(0, (1, 1, 1)), (.07, (0, 0, 0))]); L(nt, vo.outputs["Distance"], sr.inputs[0])
        hm = N(nt, "ShaderNodeMath", operation="MULTIPLY", i_Value=stars); L(nt, sr.outputs[0], hm.inputs[0]); L(nt, mp.outputs[0], hm.inputs[1])
        add2 = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", i_Factor=1.0); L(nt, col, add2.inputs[6]); L(nt, hm.outputs[0], add2.inputs[7]); col = add2.outputs[2]
    L(nt, col, bg.inputs[0])
def mat(name, rgb, emit=None, es=4.0, rough=.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m
def obj(mesh_op, m, **kw):
    mesh_op(**kw); o = bpy.context.view_layer.objects.active; o.data.materials.append(m); return o
def ground(rgb=(.02, .02, .03), rough=.35, metal=.5):
    return obj(bpy.ops.mesh.primitive_plane_add, mat("ground", rgb, rough=rough, metal=metal), size=800)
def ring_of(n, r0, r1, fn):
    for i in range(n):
        a = random.random() * 2 * math.pi; r = r0 + random.random() * (r1 - r0); fn(math.cos(a) * r, math.sin(a) * r, a)
def sun(energy, rgb, rot):
    d = bpy.data.lights.new("sun", "SUN"); d.energy = energy; d.color = rgb; o = bpy.data.objects.new("sun", d); o.rotation_euler = rot; bpy.context.scene.collection.objects.link(o)

def cosmic():
    sc, nt = reset()
    sky(nt, [(0, (.02, .005, .04)), (.5, (.01, .01, .03)), (1, (0, 0, .01))], nebula=((.35, .1, .6), (.1, .5, .9), .9), stars=1.2)
    ground((.015, .012, .03), .3, .6)
    obj(bpy.ops.mesh.primitive_uv_sphere_add, mat("planet", (.25, .12, .45), emit=(.4, .2, .7), es=.6), radius=38, location=(-70, 120, 45), segments=96, ring_count=48)
    r = obj(bpy.ops.mesh.primitive_torus_add, mat("pring", (.8, .7, 1), emit=(.7, .6, 1), es=1.5), major_radius=62, minor_radius=3.5, location=(-70, 120, 45)); r.scale.z = .08; r.rotation_euler = (.35, .2, 0)
    rock = mat("rock", (.08, .07, .1), rough=.8)
    ring_of(40, 30, 90, lambda x, y, a: obj(bpy.ops.mesh.primitive_ico_sphere_add, rock, subdivisions=1, radius=1 + random.random() * 4, location=(x, y, 4 + random.random() * 35)))
    beam = mat("beam", (0, 0, 0), emit=(.5, .3, 1), es=12)
    for i in range(8):
        a = i / 8 * 2 * math.pi; obj(bpy.ops.mesh.primitive_cylinder_add, beam, radius=.5, depth=160, location=(math.cos(a) * 55, math.sin(a) * 55, 0))
    sun(2, (.8, .7, 1), (.9, 0, .6)); return sc
def city():
    sc, nt = reset()
    sky(nt, [(0, (.9, .35, .15)), (.18, (.35, .1, .3)), (.5, (.05, .03, .12)), (1, (.01, .01, .04))], stars=.5)
    ground((.03, .03, .035), .2, .2)
    win = bpy.data.materials.new("windows"); win.use_nodes = True; t = win.node_tree; b = t.nodes["Principled BSDF"]
    br = N(t, "ShaderNodeTexBrick", i_Scale=1.0, i_Mortar_Size=.35, i_Brick_Width=1.0, i_Row_Height=1.4, offset=0.0)
    br.inputs["Color1"].default_value = (1, .75, .35, 1); br.inputs["Color2"].default_value = (.05, .06, .1, 1); br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    geo = N(t, "ShaderNodeNewGeometry"); sp = N(t, "ShaderNodeSeparateXYZ"); L(t, geo.outputs["Position"], sp.inputs[0])
    ad = N(t, "ShaderNodeMath", operation="ADD"); L(t, sp.outputs[0], ad.inputs[0]); L(t, sp.outputs[1], ad.inputs[1])
    cb = N(t, "ShaderNodeCombineXYZ"); L(t, ad.outputs[0], cb.inputs[0]); L(t, sp.outputs[2], cb.inputs[1])
    br.inputs["Scale"].default_value = .45; L(t, cb.outputs[0], br.inputs["Vector"]); L(t, br.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 2.5; b.inputs["Base Color"].default_value = (.03, .03, .04, 1); b.inputs["Roughness"].default_value = .3; b.inputs["Metallic"].default_value = .4
    def tower(x, y, a):
        if math.hypot(x, y) < 16: return
        h = 15 + random.random() ** 2 * 120; w = 5 + random.random() * 9
        o = obj(bpy.ops.mesh.primitive_cube_add, win, size=1, location=(x, y, h / 2)); o.scale = (w, w * (.7 + random.random() * .6), h); o.rotation_euler.z = a
    ring_of(260, 22, 260, tower)
    neon = [mat("n%d" % i, (0, 0, 0), emit=c, es=10) for i, c in enumerate([(1, .1, .5), (.1, .8, 1), (.6, .2, 1)])]
    ring_of(24, 30, 90, lambda x, y, a: obj(bpy.ops.mesh.primitive_cube_add, random.choice(neon), size=1, location=(x, y, 10 + random.random() * 30)).scale.__setitem__(slice(0, 3), (6, .3, 1.5)))
    obj(bpy.ops.mesh.primitive_uv_sphere_add, mat("moon", (1, .95, .85), emit=(1, .95, .85), es=6), radius=14, location=(150, -200, 140))
    sun(.6, (.6, .6, 1), (1.1, 0, 2.5)); return sc
def temple():
    sc, nt = reset()
    sky(nt, [(0, (.15, .35, .3)), (.25, (.05, .15, .2)), (.6, (.02, .04, .1)), (1, (0, .01, .03))], nebula=((.05, .4, .3), (.3, .9, .6), .5), stars=.8)
    ground((.05, .05, .045), .7, 0)
    stone = mat("stone", (.35, .32, .28), rough=.75)
    for i in range(14):
        a = i / 14 * 2 * math.pi; x, y = math.cos(a) * 24, math.sin(a) * 24; h = 14 + (i % 3) * 4
        o = obj(bpy.ops.mesh.primitive_cylinder_add, stone, radius=1.4, depth=h, vertices=12, location=(x, y, h / 2))
        obj(bpy.ops.mesh.primitive_cube_add, stone, size=4, location=(x, y, h + .5)).scale.z = .25
    rune = mat("rune", (0, 0, 0), emit=(1, .7, .25), es=8)
    for k, (R, z, tilt) in enumerate([(20, 30, .2), (32, 45, -.15), (12, 22, .4)]):
        t = obj(bpy.ops.mesh.primitive_torus_add, rune, major_radius=R, minor_radius=.18, major_segments=128, location=(0, 0, z)); t.rotation_euler = (tilt, tilt * .5, 0)
    rock = mat("isle", (.2, .25, .2), rough=.9)
    def isle(x, y, a):
        o = obj(bpy.ops.mesh.primitive_cone_add, rock, radius1=4 + random.random() * 8, radius2=.5, depth=8 + random.random() * 10, vertices=7, location=(x, y, 15 + random.random() * 40)); o.rotation_euler.x = math.pi
    ring_of(18, 45, 120, isle)
    mnt = mat("mnt", (.06, .08, .09), rough=.9)
    ring_of(30, 150, 260, lambda x, y, a: obj(bpy.ops.mesh.primitive_cone_add, mnt, radius1=30 + random.random() * 40, depth=40 + random.random() * 70, vertices=6, location=(x, y, 10)))
    sun(1.5, (1, .85, .6), (1.2, 0, .8)); return sc
def lab():
    sc, nt = reset()
    sky(nt, [(0, (.02, .03, .05)), (1, (.01, .015, .03))], stars=0)
    ground((.03, .035, .045), .25, .7)
    dome = bpy.data.materials.new("dome"); dome.use_nodes = True; t = dome.node_tree; b = t.nodes["Principled BSDF"]
    vo = N(t, "ShaderNodeTexVoronoi", i_Scale=.13, feature="DISTANCE_TO_EDGE"); tc = N(t, "ShaderNodeTexCoord"); L(t, tc.outputs["Object"], vo.inputs["Vector"])
    r = ramp(t, [(0, (.2, .7, 1)), (.035, (0, 0, 0))]); L(t, vo.outputs["Distance"], r.inputs[0]); L(t, r.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 5; b.inputs["Base Color"].default_value = (.04, .05, .07, 1); b.inputs["Metallic"].default_value = .8; b.inputs["Roughness"].default_value = .35
    d = obj(bpy.ops.mesh.primitive_uv_sphere_add, dome, radius=45, segments=64, ring_count=32, location=(0, 0, -5)); d.scale.z = .6
    with bpy.context.temp_override(object=d, active_object=d, selected_editable_objects=[d]):
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")
    strip = mat("strip", (0, 0, 0), emit=(1, .5, .15), es=8)
    for i in range(16):
        a = i / 16 * 2 * math.pi; o = obj(bpy.ops.mesh.primitive_cube_add, strip, size=1, location=(math.cos(a) * 30, math.sin(a) * 30, 1)); o.scale = (.3, 3, .2); o.rotation_euler.z = a
    turret = mat("turret", (.15, .16, .18), rough=.3, metal=.9)
    for i in range(6):
        a = i / 6 * 2 * math.pi + .3; obj(bpy.ops.mesh.primitive_cylinder_add, turret, radius=2.2, depth=6, location=(math.cos(a) * 36, math.sin(a) * 36, 12))
    light = bpy.data.lights.new("top", "AREA"); light.energy = 4000; light.size = 30; o = bpy.data.objects.new("top", light); o.location = (0, 0, 24); sc.collection.objects.link(o)
    return sc
def inferno():
    sc, nt = reset()
    sky(nt, [(0, (1, .25, .05)), (.15, (.45, .05, .03)), (.5, (.12, .02, .03)), (1, (.03, 0, .01))], nebula=((.4, .05, .02), (.9, .3, .05), .6), stars=.15)
    lava = bpy.data.materials.new("lava"); lava.use_nodes = True; t = lava.node_tree; b = t.nodes["Principled BSDF"]
    vo = N(t, "ShaderNodeTexVoronoi", i_Scale=.08, feature="DISTANCE_TO_EDGE"); tc = N(t, "ShaderNodeTexCoord"); L(t, tc.outputs["Object"], vo.inputs["Vector"])
    r = ramp(t, [(0, (1, .35, .05)), (.06, (0, 0, 0))]); L(t, vo.outputs["Distance"], r.inputs[0]); L(t, r.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 10; b.inputs["Base Color"].default_value = (.03, .02, .02, 1); b.inputs["Roughness"].default_value = .8
    obj(bpy.ops.mesh.primitive_plane_add, lava, size=800)
    rock = mat("spire", (.06, .03, .03), rough=.85)
    ring_of(70, 25, 160, lambda x, y, a: obj(bpy.ops.mesh.primitive_cone_add, rock, radius1=2 + random.random() * 7, radius2=0, depth=10 + random.random() * 45, vertices=5, location=(x, y, 4)).rotation_euler.__setitem__(1, (random.random() - .5) * .4))
    ember = mat("ember", (0, 0, 0), emit=(1, .4, .08), es=20)
    ring_of(160, 8, 70, lambda x, y, a: obj(bpy.ops.mesh.primitive_ico_sphere_add, ember, subdivisions=1, radius=.08 + random.random() * .15, location=(x, y, 1 + random.random() * 25)))
    sun(1.2, (1, .4, .2), (1.35, 0, 1)); return sc

import time
for th in THEMES:
    t0 = time.time(); sc = globals()[th](); sc.render.filepath = f"{OUT}/arena_{th}.jpg"; bpy.ops.render.render(write_still=True)
    print("ARENA_OK", th, round(time.time() - t0, 1), "s", os.path.getsize(sc.render.filepath), "bytes")
