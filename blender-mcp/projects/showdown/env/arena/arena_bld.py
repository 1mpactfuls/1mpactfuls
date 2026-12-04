"""Building kit: modular facade geometry (inset windows, mullions, slab bands, storefronts, awnings, signs), rooftop clutter,
cheap procedural facades for far buildings, and the matching materials."""
from arena_mats import *
import layout as LAY

_attr = lambda nb, name: S(nb, nb.n("ShaderNodeAttribute", attribute_name=name, attribute_type="GEOMETRY").outputs["Fac"])


# ------------------------------------------------------------------ materials
def glass_interior_mat(name, ww, wh, depth, lit_p, office, tint=(1, 1, 1), strength=2.4, refl_rough=.06, sheen=(.05, .07, .09)):
    """Window glass: parallax interior (room box, furniture, blinds) + sky reflection. UV (0..1) per window pane, face attr 'wr'."""
    m, nb, out = new_mat(name)
    n = nb.nrm(); inc = nb.incoming()
    nx, ny, nz = nb.sep(n); ix, iy, iz = nb.sep(inc)
    tx, ty = -ny, nx                       # tangent = up x normal
    du = -(ix * tx + iy * ty) / ww         # ray into room, window-normalised
    dv = -iz / wh
    dw = (ix * nx + iy * ny) / depth
    u, v, _ = nb.sep(nb.uv())
    rnd = _attr(nb, "wr")
    em = interior(nb, u, v, du, dv, dw, rnd, lit_p=lit_p, office=office, strength=strength, tint=tint)
    bs = nb.bsdf(Base_Color=sheen, Roughness=refl_rough, Metallic=.0, Emission_Color=em, Emission_Strength=1.0, Specular_IOR_Level=1.0, IOR=1.6)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def cheap_facade_mat(name, wall=(.38, .36, .34), floor=3.7, bay=3.0, lit=.32, win=(.04, .06, .09), glassy=False, tex="concrete_tile_facade"):
    """No-geometry facade (grid of windows in the shader) for far / secondary walls and impostors."""
    m, nb, out = new_mat(name)
    x, y, z = nb.sep(nb.pos()); u = x + y
    rnd = nb.rand()
    fu = nb.fract(u / bay); fz = nb.fract(z / floor)
    winm = nb.band(fu, .14, .86) * nb.band(fz, .2, .78)
    nxv = nb.sep(nb.nrm())[2]
    winm = winm * nb.lt(abs(nxv), .5) * nb.gt(z, 4.5)
    cid = nb.comb(nb.floor(u / bay) + rnd * 91.0, nb.floor(z / floor), 0.0)
    r, _ = nb.white(cid)
    litm = nb.lt(r, lit * (.6 + rnd * .8))
    r2, _ = nb.white(nb.comb(nb.floor(u / bay), nb.floor(z / floor), rnd * 7.0))
    lc = nb.ramp(r2, [(0, (1.0, .66, .36)), (.5, (1.0, .84, .62)), (1, (.72, .84, 1.0))])
    flick = nb.lerp(litm, nb.f(.015), 1.6 + r * 1.2)
    emc = nb.cscale(lc, flick * winm)
    t = pbr_maps(nb, tex, nb.comb(u, z, 0.0), size=2.1, seed=5.0, anti_tile=False)
    k = .8 + rnd * .5
    col = nb.mixc(1.0, t["col"], nb.comb(k * wall[0], k * wall[1], k * wall[2]), "MULTIPLY")
    col = nb.mixc(winm, col, win)
    gn, _ = nb.noise(nb.comb(x * 1.5, y * 1.5, z * .1), scale=1.0, detail=3.0)
    col = nb.mixc(nb.sstep(.45, .8, gn) * .4, col, nb.cscale(col, .55))
    rough = nb.lerp(winm, t["rough"], .08)
    bs = nb.bsdf(Base_Color=col, Roughness=rough, Emission_Color=emc, Emission_Strength=1.0, Specular_IOR_Level=.6)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def sign_mat(name="arena_sign"):
    """Abstract lit sign panel: glowing glyph-like blocks (no real text / brands). UV u in metres, v 0..1. face attr 'wr' picks the colour."""
    m, nb, out = new_mat(name)
    u, v, _ = nb.sep(nb.uv()); r = _attr(nb, "wr")
    col = nb.ramp(nb.fract(r * 5.7), [(0, (1.0, .15, .1)), (.25, (.1, .75, 1.0)), (.5, (1.0, .7, .1)), (.75, (.95, .2, .65)), (1, (.9, .95, 1.0))])
    gl = nb.fract(u * 2.3 + r * 9.0)
    cell = nb.floor(u * 2.3 + r * 9.0)
    h, _ = nb.white(nb.comb(cell, r * 13.0, 0.0))
    glyph = nb.band(gl, .12, .88) * nb.band(v, .2 + h * .1, .8 - h * .12) * nb.gt(h, .22)
    hole = nb.gt(nb.fract(u * 4.6 + r * 5.0), .5) * nb.band(v, .46, .54)
    glyph = nb.clamp(glyph * (1.0 - hole * .7))
    edge = nb.maxf(1.0 - nb.sstep(.0, .05, v), 1.0 - nb.sstep(.0, .05, 1.0 - v))
    face = nb.clamp(glyph + edge * .6)
    bs = nb.bsdf(Base_Color=(.02, .02, .025), Roughness=.35, Emission_Color=col, Emission_Strength=face * 7.0)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


def awning_mat(name):
    m, nb, out = new_mat(name)
    u, v, _ = nb.sep(nb.uv()); r = _attr(nb, "wr")
    col = nb.ramp(nb.fract(r * 3.3), [(0, (.45, .07, .06)), (.34, (.06, .18, .3)), (.67, (.08, .25, .14)), (1, (.15, .13, .12))])
    stripe = nb.gt(nb.fract(u * 2.0), .5)
    col = nb.mixc(stripe * .35, col, nb.cscale(col, 1.8))
    bs = nb.bsdf(Base_Color=col, Roughness=.7, Specular_IOR_Level=.3)
    nb.L(bs.outputs[0], out.inputs[0])
    return m


class Kit:
    def __init__(s):
        s.wall = {
            "concrete": box_pbr_mat("w_concrete", "concrete_tile_facade", 2.1, (.8, .78, .75)),
            "brick": box_pbr_mat("w_brick", "brick_wall_006", 2.5, (.95, .8, .72)),
            "brick2": box_pbr_mat("w_brick_dark", "brick_4", 2.5, (.7, .62, .6)),
            "curtain": box_pbr_mat("w_metal_panel", "metal_plate", .6, (.35, .38, .42), metal=.6, rough_mul=.7),
            "fins": box_pbr_mat("w_beige", "beige_wall_001", 3.0, (.85, .8, .72)),
            "granite": box_pbr_mat("w_granite", "granite_tile", 2.3, (.5, .5, .52)),
        }
        s.trim = box_pbr_mat("w_trim", "brushed_concrete_03", 3.0, (.72, .72, .74))
        s.frame = simple_mat("a_frame", (.015, .016, .02), rough=.35, metal=.85)
        s.glass = {
            "office": glass_interior_mat("g_office", 1.8, 1.9, 6.0, .42, True, strength=.9),
            "home": glass_interior_mat("g_home", 1.4, 1.8, 5.0, .38, False, strength=1.0),
            "curtain": glass_interior_mat("g_curtain", 1.7, 3.0, 7.0, .22, True, strength=.8, refl_rough=.04, sheen=(.03, .05, .07)),
            "store": glass_interior_mat("g_store", 3.0, 2.9, 6.5, .92, False, tint=(1.0, .9, .78), strength=1.5),
        }
        s.sign = sign_mat(); s.awn = awning_mat("a_awning")
        s.shutter = box_pbr_mat("a_shutter", "painted_metal_shutter", 2.0, (.7, .75, .8), metal=.3)
        s.roof = box_pbr_mat("a_roof", "gravel_concrete", 2.1, (.5, .5, .52), grime=False)
        s.hvac = simple_mat("a_hvac", (.42, .44, .46), rough=.5, metal=.6)
        s.cheap = [cheap_facade_mat(f"cheap_{i}", wall=c, lit=l, bay=b, floor=f)
                   for i, (c, l, b, f) in enumerate([((.55, .5, .46), .3, 3.0, 3.7), ((.4, .42, .48), .45, 2.4, 3.5),
                                                     ((.6, .55, .5), .22, 3.6, 4.0), ((.32, .34, .38), .5, 1.8, 3.8),
                                                     ((.5, .42, .38), .35, 3.2, 3.4)])]
        s.cheap_glassy = cheap_facade_mat("cheap_glass", wall=(.12, .16, .2), lit=.3, bay=1.8, floor=3.9, win=(.05, .08, .12), tex="metal_plate")


STYLE = {  # bay, win_w, win_h, floor_h, sill, recess, fin_d, wall key, glass key
    "concrete": dict(bay=3.4, ww=1.8, wh=1.9, fh=3.8, sill=.95, rec=.32, fin=0.0, wall="concrete", glass="office"),
    "brick": dict(bay=3.0, ww=1.4, wh=2.0, fh=3.6, sill=.85, rec=.26, fin=0.0, wall="brick", glass="home"),
    "curtain": dict(bay=1.8, ww=1.62, wh=3.0, fh=3.9, sill=.55, rec=.07, fin=0.0, wall="curtain", glass="curtain"),
    "fins": dict(bay=3.6, ww=2.2, wh=2.0, fh=3.9, sill=.9, rec=.35, fin=.45, wall="fins", glass="office"),
}


class FB:
    """facade bmesh builder for one building (world-aligned, ±X/±Y facing). Material slots: 0 wall,1 glass,2 frame,3 trim,4 store glass,5 sign,6 awning,7 shutter,8 granite"""
    def __init__(s, R):
        s.bm = None; s.R = R
        s.uv = None

    def start(s):
        s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new("UVMap"); s.wr = s.bm.faces.layers.float.new("wr")

    def q(s, pts, mat, uvs=None, wr=None):
        vs = [s.bm.verts.new(p) for p in pts]
        try:
            f = s.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = mat
        if uvs:
            for l, uv in zip(f.loops, uvs): l[s.uv].uv = uv
        if wr is not None: f[s.wr] = wr
        return f

    def facade(s, p0, n, width, z0, z1, style, storefront=True, ground_h=5.0):
        """p0 = left end (seen from outside) of the face on the wall plane; n=(nx,ny) outward normal."""
        R = s.R; st = STYLE[style]; nx, ny = n; tx, ty = -ny, nx
        P = lambda u, z, o: (p0[0] + tx * u + nx * o, p0[1] + ty * u + ny * o, z)
        def Q(u0, u1, zz0, zz1, o0, o1, mat, outward, uvs=None):
            """axis-aligned rectangle in (u,z,off) space. Quad lies on a plane: outward = '+n','+t','-t','+z','-z'"""
            if outward == "n":   pts = [P(u0, zz0, o0), P(u1, zz0, o0), P(u1, zz1, o0), P(u0, zz1, o0)]
            elif outward == "-n": pts = [P(u1, zz0, o0), P(u0, zz0, o0), P(u0, zz1, o0), P(u1, zz1, o0)]
            elif outward == "t": pts = [P(u0, zz0, o0), P(u0, zz0, o1), P(u0, zz1, o1), P(u0, zz1, o0)][::-1]
            elif outward == "-t": pts = [P(u0, zz0, o0), P(u0, zz0, o1), P(u0, zz1, o1), P(u0, zz1, o0)]
            elif outward == "z": pts = [P(u0, zz0, o0), P(u1, zz0, o0), P(u1, zz0, o1), P(u0, zz0, o1)][::-1]
            else: pts = [P(u0, zz0, o0), P(u1, zz0, o0), P(u1, zz0, o1), P(u0, zz0, o1)]
            return s.q(pts, mat, uvs)
        def box(u0, u1, zz0, zz1, o0, o1, mat, wr=None):
            """box protruding from offset o0 (surface) to o1 (outer). faces: front(n), left, right, top, bottom"""
            for kind, args in (("n", (u0, u1, zz0, zz1, o1)), ("-t", (u0, u0, zz0, zz1, o0, o1)), ("t", (u1, u1, zz0, zz1, o0, o1)),
                               ("z", (u0, u1, zz1, zz1, o0, o1)), ("-z", (u0, u1, zz0, zz0, o0, o1))):
                if kind in ("n",): Q(args[0], args[1], args[2], args[3], args[4], args[4], mat, "n")
                elif kind in ("t", "-t"):
                    f = Q(args[0], args[0], args[2], args[3], args[4], args[5], mat, kind)
                else:
                    Q(args[0], args[1], args[2], args[2], args[4], args[5], mat, kind)
        nb_ = max(1, int(round(width / st["bay"]))); bw = width / nb_
        zf = z0
        # --- ground floor / storefront
        if storefront:
            s.storefront(P, Q, box, width, z0, ground_h, style)
            zf = z0 + ground_h
        # trim band above ground floor
        box(0, width, zf - .35, zf + .1, 0, .22, 3)
        nfl = max(1, int((z1 - zf - .6) / st["fh"]))
        fh = (z1 - zf - .6) / nfl
        ww, wh, sill, rec = st["ww"], st["wh"], st["sill"], st["rec"]
        for j in range(nfl):
            zb0 = zf + j * fh
            if j > 0:
                box(0, width, zb0 - .1, zb0 + .1, 0, .12, 3)            # slab line
            for i in range(nb_):
                u0 = i * bw + (bw - ww) / 2; u1 = u0 + ww
                wb = zb0 + sill; wt = min(wb + wh, zb0 + fh - .25)
                rr = R.random()
                # wall pieces around the opening (on the facade plane)
                Q(i * bw, u0, zb0, zb0 + fh, 0, 0, 0, "n"); Q(u1, (i + 1) * bw, zb0, zb0 + fh, 0, 0, 0, "n")
                Q(u0, u1, zb0, wb, 0, 0, 0, "n"); Q(u0, u1, wt, zb0 + fh, 0, 0, 0, "n")
                # reveals
                Q(u0, u0, wb, wt, 0, -rec, 0, "t"); Q(u1, u1, wb, wt, 0, -rec, 0, "-t")
                Q(u0, u1, wb, wb, 0, -rec, 0, "z"); Q(u0, u1, wt, wt, 0, -rec, 0, "-z")
                # glass pane (UV 0..1, per-window random)
                s.q([P(u0, wb, -rec), P(u1, wb, -rec), P(u1, wt, -rec), P(u0, wt, -rec)], 1, [(0, 0), (1, 0), (1, 1), (0, 1)], rr)
                # frame: centre mullion + head/sill bars
                um = (u0 + u1) / 2
                box(um - .035, um + .035, wb, wt, -rec, -rec + .09, 2)
                box(u0, u1, wb, wb + .05, -rec, -rec + .07, 2)
                if style != "curtain":
                    box(u0 - .03, u1 + .03, wb - .06, wb, 0, .10, 3)   # projecting sill
                else:
                    box(u0, u1, (wb + wt) / 2 - .03, (wb + wt) / 2 + .03, -rec, -rec + .07, 2)
            if st["fin"]:
                pass
        if st["fin"]:
            for i in range(nb_ + 1):
                box(i * bw - .07, i * bw + .07, zf, z1, 0, st["fin"], 3)
        # spandrel + parapet cap
        Q(0, width, zf + nfl * fh, z1, 0, 0, 0, "n")
        box(-.05, width + .05, z1 - .02, z1 + .35, 0, .25, 3)

    def storefront(s, P, Q, box, width, z0, gh, style):
        R = s.R
        nu = max(1, int(round(width / 6.5))); uw = width / nu
        for k in range(nu):
            a = k * uw; b = a + uw
            kind = R.random()
            pil = .35
            box(a, a + pil, z0, z0 + gh, 0, .12, 8)          # granite pilaster
            if kind < .15:                                    # closed roller shutter
                Q(a + pil, b, z0, z0 + 3.4, 0, 0, 7, "n", [(0, 0), (1, 0), (1, 1), (0, 1)])
            else:
                g0, g1 = a + pil + .1, b - .1 if k < nu - 1 else b - .05
                rec = .28
                Q(a + pil, b, z0, z0 + .45, 0, 0, 8, "n")                      # stall riser
                Q(a + pil, a + pil + .1, z0 + .45, z0 + 3.4, 0, 0, 8, "n"); Q(b - .1, b, z0 + .45, z0 + 3.4, 0, 0, 8, "n")
                Q(g0, g1, z0 + .45, z0 + .45, 0, -rec, 8, "-z"); Q(g0, g1, z0 + 3.4, z0 + 3.4, 0, -rec, 8, "z")
                Q(g0, g0, z0 + .45, z0 + 3.4, 0, -rec, 8, "t"); Q(g1, g1, z0 + .45, z0 + 3.4, 0, -rec, 8, "-t")
                s.q([P(g0, z0 + .45, -rec), P(g1, z0 + .45, -rec), P(g1, z0 + 3.4, -rec), P(g0, z0 + 3.4, -rec)], 4, [(0, 0), (1, 0), (1, 1), (0, 1)], R.random())
                npan = max(1, int((g1 - g0) / 1.9))
                for q_ in range(npan + 1):
                    uq = g0 + (g1 - g0) * q_ / npan
                    box(uq - .04, uq + .04, z0 + .45, z0 + 3.4, -rec, -rec + .12, 2)
                box(g0, g1, z0 + 2.2, z0 + 2.26, -rec, -rec + .1, 2)
                # door in one panel: dark door frame emphasis
                if R.random() < .6:
                    ud = g0 + (g1 - g0) * R.uniform(.25, .7)
                    box(ud, ud + 1.0, z0 + .45, z0 + 2.2, -rec, -rec + .16, 2)
                # awning
                if R.random() < .55:
                    d = 1.5; zt = z0 + 3.55; zb = z0 + 3.0
                    wra = R.random()
                    s.q([P(a + pil, zt, 0), P(b, zt, 0), P(b, zb, d), P(a + pil, zb, d)][::-1], 6, [(0, 0), ((b - a), 0), ((b - a), 1), (0, 1)], wra)
                    s.q([P(a + pil, zt, 0), P(b, zt, 0), P(b, zb, d), P(a + pil, zb, d)], 6, [(0, 0), ((b - a), 0), ((b - a), 1), (0, 1)], wra)
                    s.q([P(a + pil, zb, d), P(b, zb, d), P(b, zb - .18, d), P(a + pil, zb - .18, d)], 6, [(0, 0), (1, 0), (1, 1), (0, 1)], wra)
            # fascia sign band
            if kind >= .15 or R.random() < .5:
                zs0, zs1 = z0 + 3.6, z0 + 4.7
                su0, su1 = a + pil + .3, b - .3
                Q(a + pil, b, z0 + 3.4, zs0, 0, 0, 3, "n")
                box(su0 - .05, su1 + .05, zs0, zs1, 0, .16, 2)
                s.q([P(su0, zs0 + .06, .17), P(su1, zs0 + .06, .17), P(su1, zs1 - .06, .17), P(su0, zs1 - .06, .17)], 5,
                    [(0, 0), (su1 - su0, 0), (su1 - su0, 1), (0, 1)], R.random())
                Q(a + pil, b, zs1, z0 + gh, 0, 0, 0, "n")
            else:
                Q(a + pil, b, z0 + 3.4, z0 + gh, 0, 0, 0, "n")
        box(width - .35, width, z0, z0 + gh, 0, .12, 8)

    def done(s, name, mats):
        me = bm_to_mesh(s.bm, name)
        for m in mats: me.materials.append(m)
        return me


def rooftop(R, kit, bm_roof, bm_hvac, x0, x1, y0, y1, z, tall=False):
    """parapet ring + HVAC boxes + water tank + antennas (into two bmeshes: roof concrete / metal)"""
    pw = .5; ph = .9
    bm_box(bm_roof, x0, x1, y0, y0 + pw, z, z + ph); bm_box(bm_roof, x0, x1, y1 - pw, y1, z, z + ph)
    bm_box(bm_roof, x0, x0 + pw, y0 + pw, y1 - pw, z, z + ph); bm_box(bm_roof, x1 - pw, x1, y0 + pw, y1 - pw, z, z + ph)
    bm_box(bm_roof, x0 + pw, x1 - pw, y0 + pw, y1 - pw, z - .05, z + .04)
    W, D = x1 - x0, y1 - y0
    for _ in range(R.randint(2, 6)):
        w, d, h = R.uniform(1.5, 4.5), R.uniform(1.5, 4.0), R.uniform(.8, 2.6)
        if W < w + 3 or D < d + 3: continue
        cx, cy = R.uniform(x0 + 1.5 + w / 2, x1 - 1.5 - w / 2), R.uniform(y0 + 1.5 + d / 2, y1 - 1.5 - d / 2)
        bm_box(bm_hvac, cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, z + h)
        if R.random() < .5:
            bm_cyl(bm_hvac, cx, cy, z + h, z + h + .5, min(w, d) * .32, 10)
    if R.random() < .35 and W > 8 and D > 8:
        cx, cy = R.uniform(x0 + 3, x1 - 3), R.uniform(y0 + 3, y1 - 3)
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): bm_cyl(bm_hvac, cx + dx, cy + dy, z, z + 2.5, .08, 6)
        bm_cyl(bm_hvac, cx, cy, z + 2.5, z + 5.0, 1.7, 14); bm_cyl(bm_hvac, cx, cy, z + 5.0, z + 6.0, 1.7, 14, r2=.1)
    for _ in range(R.randint(0, 2) + (2 if tall else 0)):
        cx, cy = R.uniform(x0 + 1.2, x1 - 1.2), R.uniform(y0 + 1.2, y1 - 1.2)
        bm_cyl(bm_hvac, cx, cy, z, z + R.uniform(5, 16 if tall else 8), .05, 5)


def plain_box(bm, x0, x1, y0, y1, z0, z1):
    bm_box(bm, x0, x1, y0, y1, z0, z1)
