"""Geometry helpers for stage 9 (bmesh): surface overlays, ribbons, cylinders, polyline snapping."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

def poly(bm, vs, mat=0):
    try:
        f = bm.faces.new(vs); f.material_index = mat; f.smooth = True; return f
    except ValueError:
        return None

def fix_orient(bm, faces, refdir_fn):
    faces = [f for f in faces if f and f.is_valid]
    if not faces: return
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    s = sum(f.normal.dot(refdir_fn(f)) for f in faces)
    if s < 0: bmesh.ops.reverse_faces(bm, faces=faces)

def overlay(bm, faces, off, mat, bevel=0.45, tag=None):
    """Raised patch over `faces` (offset along vertex normals) with chamfered walls. Returns new verts."""
    faces = [f for f in faces if f.is_valid]; fs = set(faces)
    if not fs: return []
    vs = {v for f in faces for v in f.verts}
    bnd = set(); bedges = []
    for f in faces:
        for e in f.edges:
            if sum(1 for lf in e.link_faces if lf in fs) == 1: bnd.update(e.verts); bedges.append((f, e))
    nv = {v: bm.verts.new(v.co + v.normal * off * (bevel if v in bnd else 1.0)) for v in vs}
    newf = []; bv = {}
    for f in faces:
        newf.append(poly(bm, [nv[v] for v in f.verts], mat))
    for f, e in bedges:
        for l in f.loops:
            if l.edge == e:
                p, q = l.vert, l.link_loop_next.vert
        for v in (p, q):
            if v not in bv: bv[v] = bm.verts.new(v.co)
        newf.append(poly(bm, [nv[q], nv[p], bv[p], bv[q]], mat))
    # orient relative to source normals
    srcn = {}
    for f in faces:
        for v in f.verts: srcn[v] = v.normal
    nf = [f for f in newf if f]
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    top = [f for f in nf if len(f.verts) == 3 or True]
    s = 0
    for f in nf:
        c = f.calc_center_median()
        s += f.normal.dot((c - min(vs, key=lambda v: (v.co - c).length_squared).co))
    if s < 0: bmesh.ops.reverse_faces(bm, faces=nf)
    return list(nv.values()) + list(bv.values())

def ribbon(bm, pts, sides, w, th, mat=0):
    """Rectangular-section sweep along pts; sides = list of side vectors. Returns new verts."""
    n = len(pts); rings = []; allv = []
    if n < 2: return []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        if t.length < 1e-9: t = V((0, 0, 1))
        t.normalize(); s = sides[i] if isinstance(sides, (list, tuple)) else sides
        N = s.cross(t)
        if N.length < 1e-9: N = V((0, 1, 0)).cross(t)
        N.normalize(); s = t.cross(N).normalized()
        r = [bm.verts.new(p + s * w / 2 + N * th / 2), bm.verts.new(p - s * w / 2 + N * th / 2),
             bm.verts.new(p - s * w / 2 - N * th / 2), bm.verts.new(p + s * w / 2 - N * th / 2)]
        rings.append(r); allv += r
    fs = []
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(4): fs.append(poly(bm, [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]], mat))
    fs.append(poly(bm, rings[0][::-1], mat)); fs.append(poly(bm, rings[-1], mat))
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in fs if f])
    return allv

def ribbon_fix(bm, newverts):
    fs = {f for v in newverts for f in v.link_faces}
    bmesh.ops.recalc_face_normals(bm, faces=list(fs))

def cyl(bm, c, axis, r, h, seg=10, mat=0, hole=0.0):
    axis = axis.normalized(); a = axis.cross(V((0, 0, 1)))
    if a.length < 1e-3: a = axis.cross(V((0, 1, 0)))
    a.normalize(); b = axis.cross(a)
    top = []; bot = []; itop = []
    for i in range(seg):
        ang = 2 * math.pi * i / seg; d = a * math.cos(ang) + b * math.sin(ang)
        top.append(bm.verts.new(c + d * r + axis * h / 2)); bot.append(bm.verts.new(c + d * r - axis * h / 2))
        if hole: itop.append(bm.verts.new(c + d * hole + axis * (h / 2 - 0.0009)))
    fs = []
    for i in range(seg):
        j = (i + 1) % seg
        fs.append(poly(bm, [bot[i], bot[j], top[j], top[i]], mat))
        if hole:
            fs.append(poly(bm, [top[i], top[j], itop[j], itop[i]], mat))
        
    if not hole: fs.append(poly(bm, top, mat))
    else:
        fs.append(poly(bm, itop, mat))
    fs.append(poly(bm, bot[::-1], mat))
    fs = [f for f in fs if f]; bmesh.ops.recalc_face_normals(bm, faces=fs)
    return fs

def snap(bvh, p, off=0.0):
    loc, n, i, d = bvh.find_nearest(p)
    if loc is None: return p, V((0, 0, 1))
    return loc + n * off, n

def patch(bm, bvh, P, offs, mat=0, bevel=0.45, rev=False):
    """Grid patch snapped to a surface (P[i][j] points near the surface, outside), raised by offs (float or [[..]]).
    Border chamfered; walls close the border. Returns new verts."""
    nu, nv = len(P), len(P[0]); top = []; low = []; nn = []
    for i in range(nu):
        tr = []; lr = []; nr = []
        for j in range(nv):
            loc, n, _, _ = bvh.find_nearest(P[i][j])
            o = offs[i][j] if isinstance(offs, list) else offs
            border = i in (0, nu - 1) or j in (0, nv - 1)
            tr.append(bm.verts.new(loc + n * o * (bevel if border else 1.0))); lr.append(bm.verts.new(loc)); nr.append(n)
        top.append(tr); low.append(lr); nn.append(nr)
    fs = []
    for i in range(nu - 1):
        for j in range(nv - 1): fs.append(poly(bm, [top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]], mat))
    for i in range(nu - 1):
        fs.append(poly(bm, [low[i + 1][0], low[i][0], top[i][0], top[i + 1][0]], mat))
        fs.append(poly(bm, [low[i][nv - 1], low[i + 1][nv - 1], top[i + 1][nv - 1], top[i][nv - 1]], mat))
    for j in range(nv - 1):
        fs.append(poly(bm, [low[0][j], low[0][j + 1], top[0][j + 1], top[0][j]], mat))
        fs.append(poly(bm, [low[nu - 1][j + 1], low[nu - 1][j], top[nu - 1][j], top[nu - 1][j + 1]], mat))
    fs = [f for f in fs if f]; bmesh.ops.recalc_face_normals(bm, faces=fs)
    s = sum(f.normal.dot(bvh.find_nearest(f.calc_center_median())[1]) for f in fs[:max(1, (nu - 1) * (nv - 1))])
    if s < 0: bmesh.ops.reverse_faces(bm, faces=fs)
    return [v for r in top for v in r] + [v for r in low for v in r]

def box(bm, c, ex, ey, ez, mat=0):
    vs = [bm.verts.new(c + ex * sx + ey * sy + ez * sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    fs = [poly(bm, [vs[i] for i in q], mat) for q in idx]; bmesh.ops.recalc_face_normals(bm, faces=[f for f in fs if f]); return vs
