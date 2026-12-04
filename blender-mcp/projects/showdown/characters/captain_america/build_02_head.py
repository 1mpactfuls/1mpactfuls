"""Stage 2: rugged head reshape, lip slit + mouth cavity, eyes, teeth, tongue, hair/brow/stubble curves."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
random.seed(7)
bpy.ops.wm.open_mainfile(filepath=OUT+"/cap_v01.blend")
body = bpy.data.objects["GEO_captain_america_body"]; me = body.data
CH = bpy.data.collections["CH_captain_america"]
def bump(d, w): return math.exp(-(d/w)**2)
# ---- face character: squarer jaw, stronger brow ridge, slightly broader chin
for v in me.vertices:
    x,y,z = v.co
    if z>1.55 and y<0.02:
        jaw = bump(z-1.625,0.035)*max(0,min(1,(-y-0.05)/0.05)) if True else 0
        v.co.x = x*(1+0.07*bump(z-1.63,0.04)); 
        v.co.y = y - 0.006*bump(z-1.60,0.025)*bump(x,0.04)         # chin forward
        v.co.y -= 0.006*bump(z-1.775,0.012)*bump(x,0.06)            # brow ridge
        v.co.x *= 1+0.03*bump(z-1.60,0.03)
# ---- mouth slit
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
mz = 1.6765
def in_slit(c):
    if c.y > -0.12: return False
    dz = abs(c.z - (mz + 6*c.x*c.x*0.0 - 0.0))  # nearly straight line
    return abs(c.x) < 0.029 and dz < 0.0022*(1-(c.x/0.031)**2)+0.0006
kill = [f for f in bm.faces if in_slit(f.calc_center_median())]
print("slit faces", len(kill))
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.edges.ensure_lookup_table()
bnd = [e for e in bm.edges if e.is_boundary]
print("boundary edges", len(bnd))
ext = bmesh.ops.extrude_edge_only(bm, edges=bnd)
nv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
for v in nv:
    v.co.y += 0.034; v.co.z = mz + (v.co.z-mz)*0.6
    v.co.x *= 0.92
# cap cavity back
nb = [e for e in bm.edges if e.is_boundary]
if nb:
    try: bmesh.ops.holes_fill(bm, edges=nb, sides=0)
    except Exception as ex: print("fill", ex)
bm.to_mesh(me); bm.free()
mouth_vg = None
# ---- eyes
def mk_eye(side):
    sx = 0.0366*side
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.0123)
    me_ = bpy.data.meshes.new("eye"); bm.to_mesh(me_); bm.free()
    o = bpy.data.objects.new("GEO_captain_america_eye_"+("L" if side>0 else "R"), me_); CH.objects.link(o)
    o.location = (sx, -0.1255, 1.752); o.rotation_euler=(math.pi/2,0,0)
    for p in me_.polygons: p.use_smooth=True
    # cornea: slightly larger glossy shell, front only (second object)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.0129)
    # keep front hemisphere (local +Z after rotation -> -Y world)
    for v in list(bm.verts):
        if v.co.z < 0.002: bm.verts.remove(v)
    bm.verts.ensure_lookup_table()
    cm = bpy.data.meshes.new("cornea"); bm.to_mesh(cm); bm.free()
    c = bpy.data.objects.new("GEO_captain_america_cornea_"+("L" if side>0 else "R"), cm); CH.objects.link(c)
    c.parent = o; 
    for p in cm.polygons: p.use_smooth=True
    # iris/pupil disc via vertex colors painted by uv later in materials (use Z coordinate in shader)
    return o
eyes=[mk_eye(1), mk_eye(-1)]
# ---- teeth + tongue + gum
def row(name, z, y, rad, n, h, up):
    bm = bmesh.new()
    for i in range(n):
        t = (i-(n-1)/2)/((n-1)/2)
        ang = t*1.05
        cx = math.sin(ang)*rad; cy = y + (1-math.cos(ang))*rad*0.95 *-1 *-1
        w = 0.0050 if abs(t)<0.6 else 0.0042
        m = bmesh.ops.create_cube(bm, size=1.0)
        vs = m['verts']
        bmesh.ops.scale(bm, vec=(w,0.0032,h), verts=vs)
        bmesh.ops.rotate(bm, verts=vs, cent=(0,0,0), matrix=Matrix.Rotation(-ang,3,'Z'))
        bmesh.ops.translate(bm, vec=(cx, cy, z+(h/2 if up else -h/2)), verts=vs)
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free()
    o = bpy.data.objects.new(name, me_); CH.objects.link(o)
    bv = o.modifiers.new("Bevel","BEVEL"); bv.width=0.0006; bv.segments=2
    for p in me_.polygons: p.use_smooth=True
    return o
# mouth interior sits behind lips: face front y~-0.155, teeth arc radius 0.026 centered y=-0.135
upper = row("GEO_captain_america_teeth_upper", mz-0.0004, -0.1555+0.0, 0.026, 8, 0.0085, False)
lower = row("GEO_captain_america_teeth_lower", mz+0.0004, -0.1555+0.0, 0.025, 8, 0.0075, True)
for t in (upper, lower):
    t.location.y = 0.0
# fix arc orientation: arc curves backward (+y) at sides
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=10,radius=0.017)
for v in bm.verts: v.co = Vector((v.co.x*1.0, v.co.y*1.6, v.co.z*0.35))
tm = bpy.data.meshes.new("tongue"); bm.to_mesh(tm); bm.free()
tongue = bpy.data.objects.new("GEO_captain_america_tongue", tm); CH.objects.link(tongue)
tongue.location=(0,-0.118,mz-0.008)
for p in tm.polygons: p.use_smooth=True
# ---- scalp / eyebrow / stubble hair curves (Blender Curves objects)
bm_t = bmesh.new(); bm_t.from_mesh(me); bm_t.transform(body.matrix_world)
bvh = BVHTree.FromBMesh(bm_t)
def hair_obj(name, strands, base_rad=0.00022):
    cd = bpy.data.hair_curves.new(name)
    cd.add_curves([len(s) for s in strands])
    pos = cd.attributes["position"]
    flat = [p for s in strands for p in s]
    pos.data.foreach_set("vector", [c for p in flat for c in p])
    r = cd.attributes.new("radius", 'FLOAT', 'POINT')
    rad=[]
    for s in strands:
        n=len(s)
        for i in range(n): rad.append(base_rad*(1.0-0.75*i/max(1,n-1)))
    r.data.foreach_set("value", rad)
    o = bpy.data.objects.new(name, cd); CH.objects.link(o)
    return o, cd
def raycast_surf(origin, direction):
    h = bvh.ray_cast(origin, direction, 0.5)
    return h
def sample_head(pred, n, tries=400000):
    out=[]; vs=[v for v in me.vertices]
    faces=me.polygons
    import itertools
    while len(out)<n and tries>0:
        tries-=1
        f = faces[random.randrange(len(faces))]
        c = f.center
        if not pred(c): continue
        # random barycentric on first tri
        vv = [me.vertices[i].co for i in f.vertices[:3]]
        a,b = random.random(), random.random()
        if a+b>1: a,b=1-a,1-b
        p = vv[0]+a*(vv[1]-vv[0])+b*(vv[2]-vv[0])
        out.append((p, f.normal.copy()))
    return out
# scalp: above hairline
def scalp(c):
    if c.z < 1.74: return False
    if abs(c.x) > 0.071 and c.z < 1.80: return False
    # hairline: front above brow z>1.83 at y<-0.1; sides/back lower
    if c.y < -0.07 and c.z < 1.835 - 0.0: return False
    if c.z < 1.74 + 0.07*max(0,(c.y+0.0)/0.1): return c.z>1.70 and c.y>0.0 and abs(c.x)<0.075 or (abs(c.x)<0.08 and c.y>-0.02 and c.z>1.74)
    return abs(c.x) < 0.082
pts = sample_head(scalp, 9000)
strands=[]; rads=[]
for p,nrm in pts:
    nrm = Vector(nrm); 
    p = p - nrm*0.001
    L = random.uniform(0.016,0.026)
    if p.z > 1.86: L = random.uniform(0.026,0.038)
    if p.y > 0.03 and p.z < 1.78: L = random.uniform(0.008,0.015)   # tapered nape
    if abs(p.x) > 0.06 and p.z < 1.8: L = random.uniform(0.008,0.016) # fade over ears
    # sweep direction: front hair brushed up/back, sides down
    sweep = Vector((0, 0.5 if p.y<-0.03 else 0.2, 0.6 if p.z>1.84 else 0.0))
    d0 = (nrm*0.8 + sweep + Vector((random.gauss(0,.12),random.gauss(0,.12),random.gauss(0,.12)))).normalized()
    pts_=[p]; cur=p.copy(); d=d0
    for i in range(1,5):
        d = (d + Vector((0,0.05,-0.35)) *i*0.25).normalized()   # gravity droop
        cur = cur + d*(L/4)
        pts_.append(cur.copy())
    strands.append(pts_)
hair, hcd = hair_obj("GEO_captain_america_hair", strands)
print("hair strands", len(strands))
# brows
def brow(c): return False
bstr=[]
for side in (1,-1):
    for i in range(230):
        t = random.random()
        x = side*(0.012+t*0.040); 
        zc = 1.7795 + 0.010*math.sin(t*2.2)*(1-t*0.2) + (0.004*(1-t)) - 0.0*t
        zc = 1.776 + 0.012*math.sin(t*2.6)
        zc += random.uniform(-0.0045,0.0045)
        o_ = Vector((x, -0.3, zc))
        h = bvh.ray_cast(o_, Vector((0,1,0)), 0.4)
        if not h[0]: continue
        p = h[0]
        dirx = side*(0.7-0.5*t); dirz = (0.5*(0.8-t))*0.4
        d = Vector((dirx, -0.15, dirz+ (0.25 if t>0.7 else 0.1))).normalized()
        L = random.uniform(0.008,0.013)*(1.0 if t<0.8 else 0.75)
        pp=[p+Vector((0,-0.0004,0))]
        for k in range(1,4): pp.append(pp[-1]+d*(L/3)+Vector((0,-0.0004,0)))
        bstr.append(pp)
brows,_ = hair_obj("GEO_captain_america_brows", bstr, 0.00018)
print("brow strands", len(bstr))
# stubble: short curves on jaw/chin/upper lip/cheeks lower
def stub(c):
    if c.y > -0.03 or c.z>1.715 or c.z<1.52: return False
    if c.z>1.69 and abs(c.x)>0.05: return False
    if c.z>1.70 and abs(c.x)<0.045: return False
    if abs(c.x)>0.085: return False
    # not on lips band
    if abs(c.z-1.6765)<0.0065 and abs(c.x)<0.03: return False
    return True
sp = sample_head(stub, 14000)
sstr=[]
for p,nrm in sp:
    nrm=Vector(nrm); p=p-nrm*0.0004
    L=random.uniform(0.0012,0.0024)
    sstr.append([p, p+nrm*L*0.5+Vector((0,0,-0.0002)), p+nrm*L+Vector((0,0,-0.0006))])
stubble,_ = hair_obj("GEO_captain_america_stubble", sstr, 0.00011)
print("stubble strands", len(sstr))
bm_t.free()
for o in eyes+[upper,lower,tongue]:
    pass
print("tris body", tri_count([body]))
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/cap_v02.blend")
