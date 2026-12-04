"""Render presets for the arena. Usage: import render_presets as RP; RP.preview(scene) / RP.final(scene) / RP.cycles_hero(scene)
preview: Eevee, 960x540, no raytracing/volumes/motion-blur, for animation previews.
final  : Eevee 1920x1080, raytraced reflections + GI, volumetric god-rays, motion blur, compositor glare + mist haze.
cycles_hero: Cycles 1280x720 stills (CPU, denoised, path-limited)."""
import bpy


def _common(sc):
    sc.render.use_motion_blur = False
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.eevee.shadow_pool_size = "1024" if False else sc.eevee.shadow_pool_size


def _compositor(sc, glare=True, haze=True, strength=.35, haze_amount=.30):
    sc.view_layers[0].use_pass_mist = bool(haze)
    if sc.compositing_node_group is not None:
        bpy.data.node_groups.remove(sc.compositing_node_group)
    if not (glare or haze):
        sc.compositing_node_group = None
        return
    ng = bpy.data.node_groups.new("ARENA_comp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = ng.nodes.new; L = ng.links.new
    rl = N("CompositorNodeRLayers"); go = N("NodeGroupOutput")
    cur = rl.outputs["Image"]
    if haze:
        mr = N("ShaderNodeMapRange"); L(rl.outputs["Mist"], mr.inputs[0])
        mr.inputs[1].default_value = .0; mr.inputs[2].default_value = 1.0; mr.clamp = True
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"
        L(mr.outputs[0], mix.inputs[0]); L(cur, mix.inputs[6]); mix.inputs[7].default_value = (.40, .47, .56, 1)
        mr.inputs[4].default_value = haze_amount
        cur = mix.outputs[2]
    if glare:
        gl = N("CompositorNodeGlare")
        try:
            gl.inputs["Type"].default_value = "Bloom"
        except Exception:
            pass
        for k, v in (("Strength", strength), ("Size", .6), ("Highlights Threshold", 1.2), ("Quality", "Medium")):
            try: gl.inputs[k].default_value = v
            except Exception: pass
        L(cur, gl.inputs["Image"]); cur = gl.outputs[0]
    L(cur, go.inputs[0])
    sc.compositing_node_group = ng


def preview(sc):
    _common(sc)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    e = sc.eevee
    e.taa_render_samples = 12
    e.use_raytracing = False
    e.use_fast_gi = False if hasattr(e, "use_fast_gi") else None
    e.use_shadows = True
    e.shadow_ray_count = 1; e.shadow_step_count = 3
    e.volumetric_tile_size = "16"; e.volumetric_samples = 16
    sc.render.use_motion_blur = False
    for o in bpy.data.objects:
        if o.name.startswith("VOL_"): o.hide_render = True
    _compositor(sc, glare=True, haze=True, strength=.3)
    return sc


def final(sc):
    _common(sc)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    e = sc.eevee
    e.taa_render_samples = 48
    e.use_raytracing = True
    try:
        e.ray_tracing_method = "SCREEN"
        e.ray_tracing_options.resolution_scale = "2"
        e.ray_tracing_options.trace_max_roughness = .6
        e.ray_tracing_options.use_denoise = True
    except Exception as ex:
        print("rt opts", ex)
    e.use_fast_gi = True if hasattr(e, "use_fast_gi") else None
    e.use_shadows = True
    e.shadow_ray_count = 2; e.shadow_step_count = 6
    e.volumetric_tile_size = "4"; e.volumetric_samples = 96; e.use_volumetric_shadows = True
    e.volumetric_shadow_samples = 24
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .4
    e.motion_blur_steps = 4
    for o in bpy.data.objects:
        if o.name.startswith("VOL_"): o.hide_render = False
    _compositor(sc, glare=True, haze=True, strength=.45)
    return sc


def cycles_hero(sc):
    _common(sc)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.cycles.samples = 48; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 3; sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_indirect = 8.0
    try: sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 24
    except Exception: pass
    sc.render.use_motion_blur = False
    for o in bpy.data.objects:
        if o.name.startswith("VOL_"): o.hide_render = False
    _compositor(sc, glare=True, haze=False, strength=.3)
    return sc
