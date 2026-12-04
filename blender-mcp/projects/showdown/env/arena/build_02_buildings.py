"""Step 2: buildings. Hero facades (real inset windows, mullions, storefronts, awnings, signs), cheap procedural mid-tier,
far skyline impostors, rooftop clutter. arena_v01 -> arena_v02.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arena_bld import *

open_checkpoint("arena_v01.blend")
C = tree(); bc = C["buildings"]
kit = Kit()
R = random.Random(11)
lots = LAY.lots(seed=7)

# far ground so the world never ends in a void
fg = bmesh.new(); bm_box(fg, -2500, 2500, -2500, 2500, -.6, -.3)
me = bm_to_mesh(fg, "far_ground"); me.materials.append(simple_mat("far_ground", (.02, .02, .025), rough=.5)); obj("FAR_GROUND", me, C["ground"])

bm_roof = bmesh.new(); bm_hvac = bmesh.new()
face_sides = lambda l: [(-1, 0, "x0") if abs(l["x0"] - BLINE) < .01 else None, (1, 0, "x1") if abs(l["x1"] + BLINE) < .01 else None,
                        (0, -1, "y0") if abs(l["y0"] - BLINE) < .01 else None, (0, 1, "y1") if abs(l["y1"] + BLINE) < .01 else None]
n_hero = 0
for l in lots:
    sides = [s for s in face_sides(l) if s]
    masses = l["masses"]
    cm = kit.cheap[int(l["tint"] * 5) % 5]
    if l["tier"] == "hero" and sides:
        n_hero += 1
        style = R.choice(["concrete", "brick", "fins", "curtain"]) if len(masses) == 1 and masses[0][5] < 80 else R.choice(["curtain", "concrete"])
        if l["name"].startswith("bld_corner"):
            style = {"bld_corner_EN": "curtain", "bld_corner_WN": "brick", "bld_corner_ES": "concrete", "bld_corner_WS": "fins"}[l["name"]]
        st = STYLE[style]
        fb = FB(R); fb.start()
        body = bmesh.new()
        for mi, (x0, x1, y0, y1, z0, z1) in enumerate(masses):
            bx0, bx1, by0, by1 = x0, x1, y0, y1
            for sx, sy, k in sides:
                # facade on this mass
                if sx < 0: p0, wd = (x0, y1), y1 - y0
                elif sx > 0: p0, wd = (x1, y0), y1 - y0
                elif sy < 0: p0, wd = (x0, y0), x1 - x0
                else: p0, wd = (x1, y1), x1 - x0
                if mi == 0:
                    fb.facade(p0, (sx, sy), wd, z0, z1, style, storefront=True, ground_h=5.0)
                else:
                    fb.facade(p0, (sx, sy), wd, z0, z1, style, storefront=False)
                if sx < 0: bx0 += .7
                if sx > 0: bx1 -= .7
                if sy < 0: by0 += .7
                if sy > 0: by1 -= .7
            vs = bm_box(body, bx0, bx1, by0, by1, z0 - (0 if mi == 0 else .2), z1)
            for f in {f for v in vs for f in v.link_faces}:
                f.normal_update(); f.material_index = 1 if f.normal.z > .5 else 0
            rooftop(R, kit, bm_roof, bm_hvac, x0 + .1, x1 - .1, y0 + .1, y1 - .1, z1, tall=z1 > 70)
        mats = [kit.wall[st["wall"]], kit.glass[st["glass"]], kit.frame, kit.trim, kit.glass["store"], kit.sign, kit.awn, kit.shutter, kit.wall["granite"]]
        o = obj("BLD_" + l["name"] + "_facade", fb.done("fac_" + l["name"], mats), bc)
        o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(30)) if hasattr(o.data, "set_sharp_from_angle") else None
        me = bm_to_mesh(body, "body_" + l["name"]); me.materials.append(cm); me.materials.append(kit.roof)
        obj("BLD_" + l["name"] + "_body", me, bc)
    else:
        body = bmesh.new()
        for mi, (x0, x1, y0, y1, z0, z1) in enumerate(masses):
            vs = bm_box(body, x0, x1, y0, y1, z0 if mi == 0 else z0 - .2, z1)
            for f in {f for v in vs for f in v.link_faces}:
                f.normal_update(); f.material_index = 1 if f.normal.z > .5 else 0
            rooftop(R, kit, bm_roof, bm_hvac, x0, x1, y0, y1, z1, tall=z1 > 70)
        me = bm_to_mesh(body, "mid_" + l["name"]); me.materials.append(kit.cheap_glassy if (masses[0][5] > 90 and l["tint"] > .5) else cm); me.materials.append(kit.roof)
        obj("BLD_" + l["name"], me, bc)
# hero facades that face street only via non-detailed lots: second-row / far lots are cheap boxes (above)

# rooftops merged
for bm_, nm, mt in ((bm_roof, "ROOF_parapets", kit.roof), (bm_hvac, "ROOF_hvac", kit.hvac)):
    me = bm_to_mesh(bm_, nm); me.materials.append(mt); obj(nm, me, bc)

# far skyline impostors (stacked setbacks), mostly cheap shader
sky = bmesh.new(); sky2 = bmesh.new()
for (x, y, w, d, h) in LAY.skyline():
    tgt = sky if R.random() < .55 else sky2
    bm_box(tgt, x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, h)
    if h > 120 and R.random() < .6:
        bm_box(tgt, x - w * .3, x + w * .3, y - d * .3, y + d * .3, h, h * 1.25)
        bm_cyl(tgt, x, y, h * 1.25, h * 1.25 + 25, .4, 5)
for bm_, nm, mt in ((sky, "SKYLINE_a", kit.cheap[1]), (sky2, "SKYLINE_b", kit.cheap_glassy)):
    me = bm_to_mesh(bm_, nm); me.materials.append(mt); obj(nm, me, bc)
# a low far block that closes the end of the avenue so the vista reads as city
end = bmesh.new()
for i in range(26):
    x = -260 + i * 20 + R.uniform(-4, 4); w = R.uniform(14, 26)
    if abs(x) < 16: continue
    bm_box(end, x - w / 2, x + w / 2, 380 + R.uniform(0, 70), 450 + R.uniform(0, 90), 0, R.uniform(25, 95))
me = bm_to_mesh(end, "AVENUE_END"); me.materials.append(kit.cheap[2]); obj("AVENUE_END_blocks", me, bc)
print("hero buildings", n_hero, "objects", len(bc.objects))
save_checkpoint("arena_v02.blend")
