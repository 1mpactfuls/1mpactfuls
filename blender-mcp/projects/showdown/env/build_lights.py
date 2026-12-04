"""LIGHTS + world + render settings. Re-runnable."""
import bpy, math, os, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown")
import importlib, lib; importlib.reload(lib)
from lib import coll

sc = bpy.context.scene
c = coll("LIGHTS", clear=True)

# world: dusk HDRI, rotated so the sunset glow sits down the avenue (+Y)
w = bpy.data.worlds.get("showdown_world") or bpy.data.worlds.new("showdown_world")
sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs[1].default_value = 0.55
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(lib.ASSETS + "/hdri/the_sky_is_on_fire_2k.hdr", check_existing=True)
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (0, 0, math.radians(sc.get("hdri_rot", 200)))
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])

# low warm sun from down the avenue + cool skylight fill from opposite side
def light(name, kind, energy, color, loc, rot, size=None, angle=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if size is not None: ld.size = size
    if angle is not None: ld.angle = angle
    o = bpy.data.objects.new(name, ld); c.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o

light("sun_key", "SUN", 2.2, (1.0, .62, .36), (0, 0, 60), (math.radians(82), 0, math.radians(180)), angle=math.radians(1.5))
light("sky_fill", "SUN", .35, (.55, .65, 1.0), (0, 0, 60), (math.radians(40), 0, math.radians(20)), angle=math.radians(30))

# render defaults (Eevee for previews/final animation)
sc.render.engine = "BLENDER_EEVEE"
e = sc.eevee
e.taa_render_samples = 32
e.use_raytracing = True
e.ray_tracing_options.resolution_scale = "2"
e.use_shadows = True
e.shadow_ray_count = 1; e.shadow_step_count = 6
e.volumetric_tile_size = "8"; e.volumetric_samples = 48; e.volumetric_end = 220
e.use_volumetric_shadows = False
e.fast_gi_method = "GLOBAL_ILLUMINATION"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.0
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = 24
sc.render.film_transparent = False
sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"

# atmosphere: low-density world volume = distance haze, lit by sun
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (.75, .62, .55, 1); vol.inputs["Density"].default_value = sc.get("haze", .0035)
vol.inputs["Anisotropy"].default_value = .45
nt.links.new(vol.outputs[0], out.inputs["Volume"])
result = {"lights": len(c.objects)}
