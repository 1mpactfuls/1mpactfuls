"""Shared, deterministic city layout (no bpy). Arena convention from STANDARDS.md:
intersection centre (0,0,0), avenue along Y, cross street along X, road z=0, sidewalks z=0.15 for |x| or |y| in 8..12.5.
"""
import math, random

ROAD_W = 8.0          # half road width
WALK = 12.5           # outer edge of sidewalk (building line)
CURB_H = 0.15
CORNER_R = 4.0        # kerb radius at the four intersection corners
CAMBER = 0.06         # gutter is 6 cm below the crown
AV_Y0, AV_Y1 = -330.0, 460.0   # avenue extents (long, for the shot-1 drone glide)
CR_X = 300.0                    # cross street half length
BLINE = WALK + 0.2              # building front line

# arena landmarks shared with the DEST builder (also documented in README.md)
DEST_SLAB = (-4.0, 4.0, -4.0, 4.0)   # x0,x1,y0,y1: pre-fractured road slab, road-level, top z=0
DEST_CAR = (4.6, -21.0, math.pi / 2)  # x, y, heading (car faces +Y, stopped in the northbound lane)
DEST_SHELTER = (10.9, 21.0)           # bus shelter centre on the east sidewalk, faces the avenue (-X)
DEST_LAMP = (-8.75, -17.0)            # streetlight that snaps, west sidewalk


def road_z(x, y):
    """Road surface height (camber) — 0 at the crown and intersection centre."""
    ax, ay = min(1.0, (x / ROAD_W) ** 2), min(1.0, (y / ROAD_W) ** 2)
    if abs(y) > WALK and abs(x) <= WALK:
        return -CAMBER * ax
    if abs(x) > WALK and abs(y) <= WALK:
        return -CAMBER * ay
    return -CAMBER * ax * ay


STYLES = ["concrete", "curtain", "brick", "fins"]


def lots(seed=7):
    """Returns list of dicts: x0,x1,y0,y1 footprint, masses [(x0,x1,y0,y1,z0,z1)], style, tier ('hero'|'mid'), name."""
    R = random.Random(seed)
    out = []

    def add(name, x0, x1, y0, y1, h, style, tier):
        masses = [(x0, x1, y0, y1, CURB_H, CURB_H + h)]
        if h > 70 and R.random() < .7:   # setback tower on top
            fx, fy = (x1 - x0), (y1 - y0)
            ix, iy = fx * R.uniform(.12, .22), fy * R.uniform(.12, .22)
            h2 = h * R.uniform(.25, .45)
            masses.append((x0 + ix, x1 - ix, y0 + iy, y1 - iy, CURB_H + h, CURB_H + h + h2))
        out.append(dict(name=name, x0=x0, x1=x1, y0=y0, y1=y1, masses=masses, style=style, tier=tier,
                        tint=R.random(), lit=R.random()))

    # four hero corner buildings (front both streets)
    corner = {(1, 1): (118, "curtain", 30, 34), (-1, 1): (27.5, "brick", 26, 30),
              (1, -1): (62, "concrete", 32, 30), (-1, -1): (44, "fins", 28, 32)}
    for (sx, sy), (h, st, dx, dy) in corner.items():
        xa, xb = sorted((sx * BLINE, sx * (BLINE + dx)))
        ya, yb = sorted((sy * BLINE, sy * (BLINE + dy)))
        add(f"bld_corner_{'E' if sx > 0 else 'W'}{'N' if sy > 0 else 'S'}", xa, xb, ya, yb, h, st, "hero")

    def frontage(axis, side, a0, a1, tag):
        """axis 'Y': buildings along the avenue on side x=side*BLINE, from |y|=a0 to a1 (a0<a1, sign from a)."""
        a = a0; i = 0
        sgn = 1 if a1 > a0 else -1
        while abs(a - a1) > 8:
            w = R.uniform(14, 28)
            b = a + sgn * w
            if (b - a1) * sgn > 0:
                b = a1
            d = abs(a) if abs(a) < abs(b) else abs(b)
            tier = "hero" if d < 80 else "mid"
            dep = R.uniform(20, 30)
            r = R.random()
            if tier == "hero":
                h = R.choice([R.uniform(16, 30), R.uniform(30, 60), R.uniform(60, 110)])
            else:
                h = R.choice([R.uniform(18, 40), R.uniform(40, 90), R.uniform(90, 170)])
            st = R.choice(STYLES) if h < 80 else R.choice(["curtain", "curtain", "concrete", "fins"])
            lo, hi = sorted((a, b))
            gap = .4 if R.random() > .2 else 4.0   # occasional alley
            lo2, hi2 = (lo + gap / 2, hi - gap / 2)
            if axis == "Y":
                xa, xb = sorted((side * BLINE, side * (BLINE + dep)))
                add(f"bld_{tag}_{i}", xa, xb, lo2, hi2, h, st, tier)
                # second row behind (mid tier always) for aerial density
                xa2, xb2 = sorted((side * (BLINE + dep + 6), side * (BLINE + dep + 6 + R.uniform(18, 30))))
                add(f"bld_{tag}_{i}b", xa2, xb2, lo2, hi2, R.uniform(20, 120), R.choice(STYLES), "mid")
            else:
                ya, yb = sorted((side * BLINE, side * (BLINE + dep)))
                add(f"bld_{tag}_{i}", lo2, hi2, ya, yb, h, st, tier)
                ya2, yb2 = sorted((side * (BLINE + dep + 6), side * (BLINE + dep + 6 + R.uniform(18, 30))))
                add(f"bld_{tag}_{i}b", lo2, hi2, ya2, yb2, R.uniform(20, 120), R.choice(STYLES), "mid")
            a = b; i += 1

    c0 = BLINE + 34 + 5      # past the corner lots (+5 m alley)
    for side in (-1, 1):
        frontage("Y", side, c0, AV_Y1 - 10, f"av{'E' if side > 0 else 'W'}N")
        frontage("Y", side, -c0, AV_Y0 + 10, f"av{'E' if side > 0 else 'W'}S")
        frontage("X", side, c0, CR_X - 10, f"cr{'N' if side > 0 else 'S'}E")
        frontage("X", side, -c0, -CR_X + 10, f"cr{'N' if side > 0 else 'S'}W")
    return out


def skyline(seed=99):
    """Far impostor towers: list of (x, y, w, d, h)."""
    R = random.Random(seed)
    out = []
    for k in range(70):
        a = R.uniform(0, math.tau)
        dist = R.uniform(340, 700)
        x, y = math.cos(a) * dist, math.sin(a) * dist
        if abs(x) < 70 and y > 0:      # keep the avenue vista open down the middle
            x += 70 * (1 if x >= 0 else -1)
        out.append((x, y, R.uniform(25, 55), R.uniform(25, 55), R.choice([R.uniform(40, 120), R.uniform(120, 260)])))
    return out
