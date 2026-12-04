"""SUPERPOWER SHOWDOWN render presets (owner: A4 Cinematics + QA).

Import inside Blender:
    import sys; sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/cinema")
    import render_presets as rp
    rp.apply(bpy.context.scene, "anim_final")

Every setting is applied to the in-memory scene only; nothing is saved.
Measured timings and the reasoning behind each preset: ../qa/RENDER_STRATEGY.md
"""
import bpy

# ---------------------------------------------------------------------------
# Low-level setters
# ---------------------------------------------------------------------------

def set_eevee(sc, samples=16, rt=False, rt_scale="2", rt_method="SCREEN", rt_denoise=True,
              shadows=True, shadow_rays=1, shadow_steps=6, shadow_res=1.0,
              vol_tile="8", vol_samples=48, vol_shadows=False, vol_end=220.0,
              fast_gi=True, fast_gi_method="GLOBAL_ILLUMINATION", fast_gi_res="2",
              motion_blur=False, mb_steps=1, mb_shutter=0.5, clamp_indirect=10.0, shadow_pool=None):
    sc.render.engine = "BLENDER_EEVEE"
    e = sc.eevee
    if shadow_pool:
        e.shadow_pool_size = str(shadow_pool)
    e.taa_render_samples = samples
    e.use_raytracing = rt
    e.ray_tracing_method = rt_method
    e.ray_tracing_options.resolution_scale = rt_scale
    e.ray_tracing_options.use_denoise = rt_denoise
    e.use_shadows = shadows
    e.shadow_ray_count = shadow_rays
    e.shadow_step_count = shadow_steps
    e.shadow_resolution_scale = shadow_res
    e.volumetric_tile_size = vol_tile
    e.volumetric_samples = vol_samples
    e.use_volumetric_shadows = vol_shadows
    e.volumetric_end = vol_end
    e.use_fast_gi = fast_gi
    e.fast_gi_method = fast_gi_method
    e.fast_gi_resolution = fast_gi_res
    e.clamp_surface_indirect = clamp_indirect
    sc.render.use_motion_blur = motion_blur
    sc.render.motion_blur_shutter = mb_shutter
    e.motion_blur_steps = mb_steps


def set_cycles(sc, samples=64, adaptive=True, threshold=0.05, min_samples=0, denoise=True,
               denoiser="OPENIMAGEDENOISE", light_tree=True, guiding=False, max_bounces=8,
               clamp_indirect=10.0, motion_blur=False):
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = adaptive
    c.adaptive_threshold = threshold
    c.adaptive_min_samples = min_samples
    c.use_denoising = denoise
    c.denoiser = denoiser
    c.use_light_tree = light_tree
    c.use_guiding = guiding
    c.max_bounces = max_bounces
    c.sample_clamp_indirect = clamp_indirect
    sc.render.use_motion_blur = motion_blur


def set_resolution(sc, w, h, pct=100):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct


def set_colour(sc, look="AgX - Punchy", exposure=0.0):
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure


# ---------------------------------------------------------------------------
# Atmosphere: world volume <-> compositor mist
# ---------------------------------------------------------------------------

def world_volume(sc, enable):
    """Connect/disconnect the world's volume shader (in memory). Returns previous state."""
    w = sc.world
    if not w or not w.use_nodes:
        return None
    nt = w.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    if out is None:
        return None
    vol_in = out.inputs["Volume"]
    was = vol_in.is_linked
    if not enable and was:
        # remember the source node in a custom prop so it can be relinked
        src = vol_in.links[0].from_node
        w["_vol_src"] = src.name
        nt.links.remove(vol_in.links[0])
    elif enable and not was and w.get("_vol_src") in nt.nodes:
        nt.links.new(nt.nodes[w["_vol_src"]].outputs[0], vol_in)
    return was


def mist_compositor(sc, color=(0.62, 0.50, 0.46), start=12.0, depth=260.0, strength=0.55,
                    sky_strength=0.18, falloff="QUADRATIC", glare=True):
    """Depth haze in the compositor (replacement for an expensive world volume).

    haze factor = mist * strength on geometry, sky_strength on the background
    (sky pixels are detected from the Z pass), so the HDRI sunset is kept.
    Optional soft bloom (Glare node, Fog Glow) for emissive windows / VFX.
    """
    vl = sc.view_layers[0]
    vl.use_pass_mist = True
    vl.use_pass_z = True
    w = sc.world
    w.mist_settings.start = start
    w.mist_settings.depth = depth
    w.mist_settings.falloff = falloff

    ng = bpy.data.node_groups.get("COMP_showdown_mist")
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("COMP_showdown_mist", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes.new, ng.links.new
    rl = N("CompositorNodeRLayers"); rl.scene = sc; rl.location = (-800, 0)
    out = N("NodeGroupOutput"); out.location = (600, 0)

    def math(op, a, b, loc):
        m = N("ShaderNodeMath"); m.operation = op; m.location = loc
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                L(v, m.inputs[i])
        return m.outputs[0]

    # sky mask: depth > 1e4 means background
    is_geo = math("LESS_THAN", rl.outputs["Depth"], 1.0e4, (-500, -250))
    geo_f = math("MULTIPLY", rl.outputs["Mist"], strength, (-500, -100))
    geo_f = math("MULTIPLY", geo_f, is_geo, (-300, -100))
    sky = math("SUBTRACT", 1.0, is_geo, (-300, -300))
    sky_f = math("MULTIPLY", sky, sky_strength, (-150, -300))
    fac = math("ADD", geo_f, sky_f, (0, -200))
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"; mix.location = (200, 0)
    L(fac, mix.inputs[0]); L(rl.outputs["Image"], mix.inputs[6]); mix.inputs[7].default_value = (*color, 1)
    img = mix.outputs[2]
    if glare:
        g = N("CompositorNodeGlare"); g.location = (400, 0)
        try:
            g.glare_type = "FOG_GLOW"
        except Exception:
            pass
        # 5.x exposes glare parameters as inputs
        for k, v in (("Threshold", 1.2), ("Strength", 0.35), ("Size", 0.5)):
            if k in g.inputs:
                try:
                    g.inputs[k].default_value = v
                except Exception:
                    pass
        L(img, g.inputs[0]); img = g.outputs[0]
    L(img, out.inputs[0])
    sc.compositing_node_group = ng
    try:
        sc.render.use_compositing = True
    except Exception:
        pass
    return ng


def no_compositor(sc):
    sc.compositing_node_group = None


# ---------------------------------------------------------------------------
# Named presets (numbers chosen from qa/RENDER_STRATEGY.md measurements)
# ---------------------------------------------------------------------------

PRESETS = {
    # quick storyboards / blocking: 640x360, cheap everything
    "preview": dict(engine="EEVEE", res=(640, 360), eevee=dict(samples=8, rt=False, shadow_steps=2,
                    fast_gi_method="AMBIENT_OCCLUSION_ONLY"), world_volume=False, mist=True),
    # final animation (see RENDER_STRATEGY.md for the measured cost)
    "anim_final": dict(engine="EEVEE", res=(1280, 720), eevee=dict(samples=16, rt=False, shadow_steps=4,
                       shadow_rays=1, fast_gi_method="GLOBAL_ILLUMINATION", motion_blur=True, mb_steps=1),
                       world_volume=False, mist=True),
    # final animation, higher quality fallback for close-up / reflective shots
    "anim_final_rt": dict(engine="EEVEE", res=(1280, 720), eevee=dict(samples=16, rt=True, rt_scale="4",
                          shadow_steps=4, motion_blur=True), world_volume=False, mist=True),
    # Cycles hero still
    "hero_still": dict(engine="CYCLES", res=(1920, 1080), cycles=dict(samples=128, threshold=0.03,
                       light_tree=True, guiding=False), world_volume=True, mist=False),
    "hero_still_draft": dict(engine="CYCLES", res=(960, 540), cycles=dict(samples=64, threshold=0.05),
                             world_volume=True, mist=False),
}


def apply(sc, name, res=None, **eevee_or_cycles_overrides):
    p = PRESETS[name]
    w, h = res or p["res"]
    set_resolution(sc, w, h)
    set_colour(sc)
    if p["engine"] == "EEVEE":
        kw = dict(p.get("eevee", {})); kw.update(eevee_or_cycles_overrides)
        set_eevee(sc, **kw)
    else:
        kw = dict(p.get("cycles", {})); kw.update(eevee_or_cycles_overrides)
        set_cycles(sc, **kw)
    world_volume(sc, p.get("world_volume", True))
    if p.get("mist"):
        mist_compositor(sc)
    else:
        no_compositor(sc)
    return p
