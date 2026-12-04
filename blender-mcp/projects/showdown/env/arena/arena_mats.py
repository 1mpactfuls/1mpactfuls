"""Procedural + PBR materials for the arena (wet asphalt with in-shader road paint, pavement, kerb, walls, glass...)."""
from arena_lib import *


def _planar(nb, coord):
    """metre-space planar coordinates. coord 'world' = world xy, 'uv' = UV baked to rest-world xy (for moving chunks)."""
    if coord == "uv":
        u = nb.uv()
        x, y, _ = nb.sep(u)
        return x, y, nb.comb(x, y, 0.0)
    x, y, z = nb.sep(nb.pos())
    return x, y, nb.comb(x, y, 0.0)


def _flat_normal(nb, tex_nor, strength):
    n = nb.n("ShaderNodeNormalMap")
    if tex_nor is not None:
        nb.put(n.inputs["Color"], tex_nor)
    nb.put(n.inputs["Strength"], strength)
    return n.outputs[0]


def road_mat(name="arena_road", coord="world", wetness=1.0):
    m, nb, out = new_mat(name)
    x, y, xy = _planar(nb, coord)
    ax, ay = abs(x), abs(y)
    # --- two asphalts blended in big patches
    a = pbr_maps(nb, "asphalt_02", xy, size=3.0, seed=0.0)
    b = pbr_maps(nb, "asphalt_04", xy, size=3.0, seed=2.0)
    nm, _ = nb.noise(xy, scale=.045, detail=2.0)
    patch = nb.sstep(.42, .58, nm)
    col = nb.mixc(patch, a["col"], b["col"])
    ao = nb.lerp(patch, a["ao"], b["ao"]) if (a["ao"] is not None and b["ao"] is not None) else nb.f(1.0)
    nor = nb.mixc(patch, a["nor"], b["nor"])
    rough0 = nb.lerp(patch, a["rough"], b["rough"])
    # repair patches (fresh, darker asphalt with straight-ish edges)
    vor = nb.voronoi(xy, scale=.055, rand=.9, dim="2D")
    cellr = nb.lum(vor.outputs["Color"])
    rep = nb.sstep(.0, .015, cellr - .90) * nb.sstep(.0, 1.0, nb.f(1.0))
    col = nb.mixc(rep * .75, col, nb.cscale(col, .45))
    # sealed cracks (thin dark lines) from voronoi edge distance
    vc = nb.voronoi(xy, scale=.35, rand=1.0, feature="DISTANCE_TO_EDGE", dim="2D")
    crack_n, _ = nb.noise(xy, scale=.3, detail=1.0)
    crack = (1.0 - nb.sstep(.0, .035, vc.outputs[0])) * nb.sstep(.55, .7, crack_n)
    col = nb.mixc(crack * .8, col, (.02, .02, .022))
    # --- geometry-derived masks
    arm_av = nb.gt(ay, 7.9)           # avenue arm (along Y)
    arm_cr = nb.gt(ax, 7.9)           # cross street arm (along X)
    in_av = nb.lt(ax, 8.0)
    in_cr = nb.lt(ay, 8.0)
    # wheel tracks (4 lanes per avenue, 4 per cross street)
    fr_x = nb.fract(ax / 4.0); fr_y = nb.fract(ay / 4.0)
    tr_av = (nb.lt(abs(fr_x - .29), .05) + nb.lt(abs(fr_x - .71), .05)) * nb.lt(ax, 8.0)
    tr_cr = (nb.lt(abs(fr_y - .29), .05) + nb.lt(abs(fr_y - .71), .05)) * nb.lt(ay, 8.0)
    tracks = nb.clamp(tr_av * arm_av + tr_cr * arm_cr)
    tn, _ = nb.noise(xy, scale=.7, detail=3.0)
    tracks = tracks * nb.sstep(.25, .6, tn + .15)
    # distance to kerb (gutter) -> water collects
    d_av = (8.0 - ax) + nb.gt(ay, -1.0) * 0 + nb.lt(ay, 8.0) * 100.0
    d_cr = (8.0 - ay) + nb.lt(ax, 8.0) * 100.0
    d_co = nb.sqrt((ax - 12.0) * (ax - 12.0) + (ay - 12.0) * (ay - 12.0)) - 4.0 + (nb.lt(ax, 8.0) + nb.lt(ay, 8.0)) * 100.0
    dk = nb.minf(nb.minf(d_av, d_cr), d_co)
    gutter = 1.0 - nb.sstep(0.0, 1.1, dk)
    # --- road paint (all in-shader: no floating decals, no z-fight)
    dash_y = nb.band(nb.fract(ay / 9.0), .0, .34); dash_x = nb.band(nb.fract(ax / 9.0), .0, .34)
    ylw_av = nb.band(ax, .07, .17) * arm_av + nb.band(ax, .30, .40) * arm_av * 0   # double yellow
    ylw_av = (nb.band(ax, .06, .16)) * arm_av * nb.gt(ay, 8.0)
    ylw_cr = (nb.band(ay, .06, .16)) * arm_cr * nb.gt(ax, 8.0)
    wht_av = (nb.band(ax, 3.94, 4.06) * dash_y + nb.band(ax, 7.45, 7.57)) * arm_av
    wht_cr = (nb.band(ay, 3.94, 4.06) * dash_x + nb.band(ay, 7.45, 7.57)) * arm_cr
    # crosswalks (zebra) and stop bars
    zx = nb.band(nb.fract(x / 1.1), .08, .62) * nb.lt(ax, 7.4)
    zy = nb.band(nb.fract(y / 1.1), .08, .62) * nb.lt(ay, 7.4)
    cw_av = zx * nb.band(ay, 8.7, 11.7)
    cw_cr = zy * nb.band(ax, 8.7, 11.7)
    sb_av = nb.band(ay, 12.3, 12.8) * (nb.gt(y, 0.0) * nb.band(x, .3, 7.5) + nb.lt(y, 0.0) * nb.band(x, -7.5, -.3))
    sb_cr = nb.band(ax, 12.3, 12.8) * (nb.gt(x, 0.0) * nb.band(y, .3, 7.5) + nb.lt(x, 0.0) * nb.band(y, -7.5, -.3))
    # turn arrows (simple chevron bars) skipped; add a "bike/bus" hatched box on the avenue
    white = nb.clamp(wht_av + wht_cr + cw_av + cw_cr + sb_av + sb_cr)
    yellow = nb.clamp(ylw_av + ylw_cr)
    wn, _ = nb.noise(xy, scale=5.0, detail=5.0, rough=.7)
    wear = nb.sstep(.30, .62, wn + (ao - .5) * .6 + .1)
    white = white * wear
    yellow = yellow * wear
    col = nb.mixc(white, col, (.62, .62, .58))
    col = nb.mixc(yellow, col, (.62, .40, .06))
    paint = nb.clamp(white + yellow)
    # --- puddles + damp
    pn1, _ = nb.noise(xy, scale=.085, detail=3.0, rough=.55, distortion=.9)
    pn2, _ = nb.noise(xy, scale=.5, detail=4.0, rough=.6)
    pn = pn1 * .78 + pn2 * .22 + gutter * .20 - tracks * .07 - paint * .02
    # rain on a crowned road runs to the gutters: bias puddles away from the crown
    puddle = nb.sstep(.505 - .02 * wetness, .525 - .02 * wetness, pn) * wetness
    puddle_soft = nb.sstep(.44, .55, pn)       # wet halo around puddles
    dn, _ = nb.noise(xy, scale=1.3, detail=4.0)
    damp = nb.clamp(.55 + .45 * dn + gutter * .3 + puddle_soft * .4) * wetness
    col = nb.mixc(damp * .65, col, nb.cscale(col, .55))
    col = nb.mixc(puddle, col, nb.cscale(col, .35))
    rough = nb.lerp(damp, rough0 * 1.0, rough0 * .30 + .06)
    rough = nb.lerp(paint, rough, nb.maxf(rough, .45))
    rough = nb.lerp(tracks * damp, rough, rough * .6)
    rough = nb.lerp(puddle, rough, .02)
    nrm = _flat_normal(nb, nor, nb.lerp(puddle, 1.0, .03))
    bs = nb.bsdf(Base_Color=col, Roughness=rough, Normal=nrm, Specular_IOR_Level=.85)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def pave_mat(name="arena_pavement", prefix="concrete_pavement", size=1.8, tint=(.82, .82, .84), joint=1.5, coord="world", puddle_thr=.55):
    """Sidewalk: concrete slabs with joints, dirt along building line, damp, small puddles near the kerb."""
    m, nb, out = new_mat(name)
    x, y, xy = _planar(nb, coord)
    t = pbr_maps(nb, prefix, xy, size=size, seed=1.0)
    t2 = pbr_maps(nb, "brushed_concrete_03", xy, size=3.0, seed=4.0)
    nm, _ = nb.noise(xy, scale=.06, detail=2.0)
    col = nb.mixc(nb.sstep(.4, .6, nm), t["col"], t2["col"])
    col = nb.mixc(1.0, col, tint, "MULTIPLY")
    nor = nb.mixc(nb.sstep(.4, .6, nm), t["nor"], t2["nor"])
    rough0 = nb.lerp(nb.sstep(.4, .6, nm), t["rough"], t2["rough"])
    # slab joints: per-slab brightness variation + dark joint lines
    sx = nb.fract(x / joint); sy = nb.fract(y / joint)
    jd = nb.minf(nb.minf(sx, 1.0 - sx) * joint, nb.minf(sy, 1.0 - sy) * joint)
    joint_m = 1.0 - nb.sstep(.004, .02, jd)
    cid = nb.comb(nb.floor(x / joint), nb.floor(y / joint), 0.0)
    r, _ = nb.white(cid)
    col = nb.cscale(col, .82 + r * .3)
    col = nb.mixc(joint_m * .8, col, (.03, .03, .035))
    # dirt / wear
    gn, _ = nb.noise(xy, scale=.9, detail=5.0, rough=.7)
    col = nb.mixc(nb.sstep(.5, .8, gn) * .5, col, nb.cscale(col, .55))
    pn, _ = nb.noise(xy, scale=.14, detail=3.0, rough=.55, distortion=.7)
    puddle = nb.sstep(puddle_thr, puddle_thr + .02, pn) * (1.0 - joint_m * .5)
    damp = nb.clamp(.55 + .45 * nb.sstep(.3, .6, gn) + nb.sstep(.45, .55, pn) * .3)
    col = nb.mixc(damp * .5, col, nb.cscale(col, .6))
    col = nb.mixc(puddle, col, nb.cscale(col, .4))
    rough = nb.lerp(damp, rough0, rough0 * .4 + .08)
    rough = nb.lerp(puddle, rough, .03)
    nrm = _flat_normal(nb, nor, nb.lerp(puddle, 1.0, .05))
    bs = nb.bsdf(Base_Color=col, Roughness=rough, Normal=nrm, Specular_IOR_Level=.7)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def box_pbr_mat(name, prefix, size, tint=(1, 1, 1), damp=.5, rough_mul=1.0, grime=True, metal=0.0, base_dirt=True):
    """Triplanar (world, box projection) PBR with rain-streak grime and a damp splash band near the ground."""
    m, nb, out = new_mat(name)
    p = nb.pos()
    x, y, z = nb.sep(p)
    # per-object random offset so neighbours don't align
    off = nb.vm("SCALE", nb.comb(nb.rand() * 37.0, nb.rand() * 53.0, nb.rand() * 29.0), scale=1.0)
    pp = nb.vm("ADD", p, off)
    # box projection by axis: build 2D coords from the dominant normal
    n = nb.nrm()
    nx, ny, nz = nb.sep(n)
    ux = nb.comb(y, z, 0.0); uy = nb.comb(x, z, 0.0); uz = nb.comb(x, y, 0.0)
    ux = nb.vm("ADD", ux, off); uy = nb.vm("ADD", uy, off); uz = nb.vm("ADD", uz, off)
    sel_x = nb.gt(abs(nx), .6); sel_z = nb.gt(abs(nz), .6)
    uvv = nb.mixv(sel_x, nb.mixv(sel_z, uy, uz), ux)
    t = pbr_maps(nb, prefix, uvv, size=size, seed=3.0)
    col = nb.mixc(1.0, t["col"], tint, "MULTIPLY")
    if grime:
        gn, _ = nb.noise(nb.comb(x * 1.5, y * 1.5, z * .12), scale=1.2, detail=4.0, rough=.6)
        streak = nb.sstep(.45, .75, gn)
        col = nb.mixc(streak * .45, col, nb.cscale(col, .5))
        splash = 1.0 - nb.sstep(.2, 2.2, z)
        col = nb.mixc(splash * .5 * damp, col, nb.cscale(col, .45))
    rough = t["rough"] * rough_mul
    if damp:
        gnd = 1.0 - nb.sstep(.1, 1.8, z)
        rough = nb.lerp(gnd * damp, rough, rough * .5)
    nrm = _flat_normal(nb, t["nor"], 1.0)
    bs = nb.bsdf(Base_Color=col, Roughness=rough, Normal=nrm, Metallic=metal)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def simple_mat(name, color, rough=.5, metal=0.0, emit=None, emit_str=0.0, coat=0.0, ior=1.45):
    return lib.mat(name, color, metal=metal, rough=rough, emit=emit, emit_str=emit_str, coat=coat, ior=ior)
