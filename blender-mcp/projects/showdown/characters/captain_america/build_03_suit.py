"""Stage 3: costume. Suit shell, plates (bisect-cut conforming patches), leather ribbons/straps, boots, gloves, emblem, shield."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
random.seed(11)
bpy.ops.wm.open_mainfile(filepath=OUT+"/cap_v02.blend")
body = bpy.data.objects["GEO_captain_america_body"]; BME = body.data
CH = bpy.data.collections["CH_captain_america"]
V = Vector
# landmarks (left side, +X)
S_=V((0.21,0,1.46)); E_=V((0.33,0,1.20)); W_=V((0.42,-0.015,1.0))
H_=V((0.105,0,0.92)); K_=V((0.148,-0.01,0.50)); A_=V((0.19,0.05,0.10))
def mir(v): return V((-v.x, v.y, v.z))
bm_full = bmesh.new(); bm_full.from_mesh(BME); bm_full.normal_update()
bvh = BVHTree.FromBMesh(bm_full)
def surf(p):
    r = bvh.find_nearest(p); return r[0], r[1]
def cast(o, d, md=0.6):
    r = bvh.ray_cast(o, d.normalized(), md); return (r[0], r[1]) if r[0] is not None else (None, None)

def new_obj(name, bm, mat_index_fn=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); CH.objects.link(o)
    return o
def solid(o, t, off=-1, bevel=0.0, bseg=2, angle=35):
    m = o.modifiers.new("Solid","SOLIDIFY"); m.thickness=t; m.offset=off; m.use_even_offset=True
    if bevel>0:
        b = o.modifiers.new("Bevel","BEVEL"); b.width=bevel; b.segments=bseg; b.limit_method='ANGLE'; b.angle_limit=math.radians(angle)

def patch(name, mask, keep, off, thick, planes=(), bevel=0.0, nmask=None, vfn=None):
    """conforming patch cut from the body by exact planes; mask=coarse face filter, keep=final face filter(center, normal)"""
    bm = bm_full.copy()
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not mask(f.calc_center_median())], context='FACES')
    bm.normal_update()
    for co,no in planes:
        g = bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=co, plane_no=no)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median(), f.normal)], context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    if not bm.faces: print("EMPTY", name); bm.free(); return None
    for v in bm.verts:
        n = v.normal
        v.co = v.co + n*(off)
        if vfn: v.co = vfn(v.co)
    o = new_obj(name, bm); solid(o, thick, -1, bevel); return o

def band_planes(axis_o, axis_d, t0, t1):
    d = axis_d.normalized()
    return [(axis_o+d*t0, d), (axis_o+d*t1, d)]
def tpos(p, o, d): return (p-o).dot(d.normalized())
def sym(fn, *a, **k):
    out=[]
    for sg in (1,-1): out.append(fn(sg,*a,**k))
    return out

# ============ SUIT SHELL ============
def suit_keep(c, n):
    if c.z < 0.11: return False            # boots cover
    if abs(c.x) < 0.1 and c.z > 1.585 : return False   # neck
    if c.z > 1.585 and abs(c.x) < 0.14 and c.y < 0.2 and c.z>1.6: return False
    if c.z > 1.66: return False
    # hands: beyond wrist
    for sg in (1,-1):
        w = V((sg*W_.x, W_.y, W_.z)); e = V((sg*E_.x,E_.y,E_.z))
        if (c.x*sg) > 0.33 and tpos(c, e, w-e) > (w-e).length*1.03: return False
    return True
suit = patch("GEO_captain_america_suit", lambda c: c.z>0.08 and c.z<1.68, suit_keep, 0.0028, 0.0028, planes=[(V(0,0,0.11) if False else V((0,0,0.11)), V((0,0,1)))])
suit.data.materials.clear()

# ============ GLOVES ============
def glove_keep(c,n):
    for sg in (1,-1):
        w = V((sg*W_.x, W_.y, W_.z)); e = V((sg*E_.x,E_.y,E_.z))
        if (c.x*sg) > 0.33 and c.z<1.12 and tpos(c, e, w-e) > (w-e).length*0.93: return True
    return False
gloves = patch("GEO_captain_america_gloves", lambda c: c.z<1.15 and abs(c.x)>0.33, glove_keep, 0.0022, 0.0022,
               planes=[(e + (w-e)*0.93, (w-e)) for e,w in ((E_,W_),)] + [(mir(E_)+(mir(W_)-mir(E_))*0.93, mir(W_)-mir(E_))])
# ============ BOOTS ============
boots = patch("GEO_captain_america_boots", lambda c: c.z<0.36, lambda c,n: c.z<0.30, 0.0055, 0.0040,
              planes=[(V((0,0,0.30)), V((0,0,1)))], bevel=0.0015,
              vfn=lambda p: V((p.x,p.y,max(p.z,0.0))))
# toe/heel bulk: push boot soles slightly wider
# ============ PLATES (steel) ============
plates=[]
def P(name, **k):
    o = patch(name, **k)
    if o: plates.append(o)
    return o
O=0.0095; T=0.006; B=0.0016
for sg in (1,-1):
    X=lambda x: x*sg
    side = "L" if sg>0 else "R"
    nn = lambda ax,ay,az: V((ax*sg,ay,az))
    # pec plates
    P("pec_"+side, mask=lambda c: 1.25<c.z<1.52 and c.y<0.0 and abs(c.x)<0.2,
      keep=lambda c,n: n.y<-0.2 and 1.30<=c.z<=1.46 and 0.013<=c.x*sg<=0.17 and (c.x*sg+c.z)<1.60 and (c.x*sg-c.z)>-1.17 and c.y<-0.05,
      off=0.011, thick=T, bevel=B,
      planes=[(V((sg*0.013,0,0)),V((1,0,0))),(V((sg*0.17,0,0)),V((1,0,0))),(V((0,0,1.30)),V((0,0,1))),(V((0,0,1.46)),V((0,0,1))),
              (V((sg*0.165,0,1.435)),V((sg*0.707,0,0.707))),(V((sg*0.165,0,1.325)),V((sg*0.707,0,-0.707)))])
    P("clav_"+side, mask=lambda c: 1.44<c.z<1.6 and abs(c.x)<0.2,
      keep=lambda c,n: 1.475<=c.z<=1.535 and 0.02<=c.x*sg<=0.165 and n.y<0.3 and n.z>-0.2 and c.y<0.0,
      off=0.010, thick=0.005, bevel=B,
      planes=[(V((0,0,1.475)),V((0,0,1))),(V((0,0,1.535)),V((0,0,1))),(V((sg*0.02,0,0)),V((1,0,0))),(V((sg*0.165,0,0)),V((1,0,0)))])
    # abs bands
    for i,(z0,z1,hw) in enumerate([(1.245,1.295,0.100),(1.18,1.235,0.108),(1.115,1.17,0.112)]):
        P("abs%d_%s"%(i,side), mask=lambda c,z0=z0,z1=z1: z0-0.02<c.z<z1+0.02 and c.y<0.0 and abs(c.x)<0.2,
          keep=lambda c,n,z0=z0,z1=z1,hw=hw: z0<=c.z<=z1 and 0.007<=c.x*sg<=hw and n.y<-0.15,
          off=0.010, thick=0.005, bevel=0.0013,
          planes=[(V((0,0,z0)),V((0,0,1))),(V((0,0,z1)),V((0,0,1))),(V((sg*0.007,0,0)),V((1,0,0))),(V((sg*hw,0,0)),V((1,0,0)))])
    # flank plate
    P("flank_"+side, mask=lambda c: 1.17<c.z<1.4 and abs(c.x)>0.14 and abs(c.x)<0.33 and abs(c.y)<0.16,
      keep=lambda c,n: 1.20<=c.z<=1.36 and c.x*sg>0.185 and abs(n.x*sg)>0.55 and abs(c.y)<0.1,
      off=0.009, thick=0.005, bevel=B,
      planes=[(V((0,0,1.20)),V((0,0,1))),(V((0,0,1.36)),V((0,0,1)))])
    # scapula
    P("scap_"+side, mask=lambda c: 1.34<c.z<1.56 and c.y>-0.02 and abs(c.x)<0.24,
      keep=lambda c,n: 1.38<=c.z<=1.52 and 0.045<=c.x*sg<=0.17 and n.y>0.25,
      off=0.010, thick=0.005, bevel=B,
      planes=[(V((0,0,1.38)),V((0,0,1))),(V((0,0,1.52)),V((0,0,1))),(V((sg*0.045,0,0)),V((1,0,0))),(V((sg*0.17,0,0)),V((1,0,0)))])
    # pauldron lames
    S=V((sg*S_.x,S_.y,S_.z)); Ee=V((sg*E_.x,E_.y,E_.z)); Wr=V((sg*W_.x,W_.y,W_.z))
    u=(Ee-S).normalized()
    up=V((sg*0.45,0,0.89))
    for i,(t0,t1,offv) in enumerate([(-0.045,0.012,0.019),(0.020,0.062,0.0155),(0.070,0.112,0.0135),(0.120,0.160,0.0115)]):
        P("lame%d_%s"%(i,side), mask=lambda c,S=S: (c-S).length<0.2 and c.z>1.3,
          keep=lambda c,n,S=S,u=u,t0=t0,t1=t1,up=up: t0<=tpos(c,S,u)<=t1 and n.dot(up)>0.05 and (c-S).length<0.19 and c.z>1.38,
          off=offv, thick=0.005, bevel=0.0018, planes=band_planes(S,u,t0,t1))
    # forearm bracers
    w=Wr; e=Ee; d=(w-e).normalized(); L=(w-e).length
    out=V((sg,0,0.25)).normalized()
    for i,(a,b,offv) in enumerate([(0.30,0.46,0.010),(0.48,0.64,0.0105),(0.66,0.90,0.0115)]):
        P("brace%d_%s"%(i,side), mask=lambda c,e=e,d=d,L=L: e.z>=c.z>=w.z-0.02 and abs(c.x)>0.28,
          keep=lambda c,n,e=e,d=d,L=L,a=a,b=b,out=out: a*L<=tpos(c,e,d)<=b*L and n.dot(out)>-0.25,
          off=offv, thick=0.005, bevel=0.0016, planes=band_planes(e,d,a*L,b*L))
    # shin plates
    for i,(z0,z1) in enumerate([(0.385,0.445),(0.30,0.375),(0.21,0.29),(0.14,0.20)]):
        P("shin%d_%s"%(i,side), mask=lambda c,z0=z0,z1=z1: z0-0.02<c.z<z1+0.02 and c.x*sg>0.05,
          keep=lambda c,n,z0=z0,z1=z1: z0<=c.z<=z1 and n.y<-0.1 and c.x*sg>0.05 and c.y < (0.05 if c.z<0.3 else 0.0),
          off=0.0125-0.0015*i, thick=0.005, bevel=0.0016, planes=[(V((0,0,z0)),V((0,0,1))),(V((0,0,z1)),V((0,0,1)))])
    P("knee_"+side, mask=lambda c: 0.42<c.z<0.58 and c.x*sg>0.05,
      keep=lambda c,n: 0.455<=c.z<=0.545 and n.y<-0.25 and c.x*sg>0.085 and c.x*sg<0.215 and (abs(c.x*sg-0.15)+abs(c.z-0.5))<0.1,
      off=0.0135, thick=0.006, bevel=0.002,
      planes=[(V((0,0,0.455)),V((0,0,1))),(V((0,0,0.545)),V((0,0,1))),(V((sg*0.095,0,0)),V((1,0,0))),(V((sg*0.205,0,0)),V((1,0,0)))])
# back spine bands (centre)
for i,(z0,z1) in enumerate([(1.40,1.47),(1.32,1.38),(1.24,1.30),(1.16,1.22)]):
    P("spine%d"%i, mask=lambda c,z0=z0,z1=z1: z0-0.02<c.z<z1+0.02 and c.y>-0.02 and abs(c.x)<0.1,
      keep=lambda c,n,z0=z0,z1=z1: z0<=c.z<=z1 and abs(c.x)<=0.04 and n.y>0.3,
      off=0.010, thick=0.005, bevel=0.0013,
      planes=[(V((0,0,z0)),V((0,0,1))),(V((0,0,z1)),V((0,0,1))),(V((0.04,0,0)),V((1,0,0))),(V((-0.04,0,0)),V((1,0,0)))])
print("plates", len(plates))

# ============ RIBBONS (straps, belts, piping) ============
def ribbon(name, pts, width, off, thick, closed=False, bevel=0.0, up=None, stitch=False):
    """pts: list of surface points; builds a strip hugging the body (normal offset) of given width"""
    sp=[]
    for p in pts:
        q,n = surf(p); sp.append((q,n))
    # smooth
    for _ in range(2):
        sp=[(sp[i][0] if (not closed and i in (0,len(sp)-1)) else (sp[i-1][0]+sp[i][0]*2+sp[(i+1)%len(sp)][0])/4, sp[i][1]) for i in range(len(sp))]
    bm=bmesh.new(); rows=[]
    N=len(sp)
    for i,(q,n) in enumerate(sp):
        a = sp[(i+1)%N][0] if (closed or i<N-1) else sp[i][0]
        b = sp[i-1][0] if (closed or i>0) else sp[i][0]
        t=(a-b).normalized(); side=t.cross(n).normalized()
        c=q+n*off
        rows.append((bm.verts.new(c+side*width/2), bm.verts.new(c-side*width/2)))
    rng = range(N) if closed else range(N-1)
    for i in rng:
        j=(i+1)%N
        try: bm.faces.new((rows[i][0],rows[j][0],rows[j][1],rows[i][1]))
        except Exception: pass
    bm.normal_update()
    # orient outward (away from body)
    fl=[f for f in bm.faces if f.normal.dot(surf(f.calc_center_median())[1])<0]
    if len(fl)>len(bm.faces)/2: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    # stitches along both edges
    if stitch or (width>=0.02 and 'collar' not in name and 'pipe' not in name):
        cum=0.0; last=None
        for i in range(N):
            q,n=sp[i]
            a = sp[(i+1)%N][0] if (closed or i<N-1) else sp[i][0]
            b = sp[i-1][0] if (closed or i>0) else sp[i][0]
            t=(a-b).normalized(); side=t.cross(n).normalized(); seg=(a-q).length if (closed or i<N-1) else 0
            k=0
            while k<seg:
                c=q+(a-q)*(k/max(seg,1e-6))
                for sgn in (1,-1):
                    pc=c+n*(off+thick*0.0+0.0006)+side*sgn*(width/2-0.0042)
                    STITCH.append((pc,t,side,n))
                k+=0.0085
    o=new_obj(name,bm); solid(o,thick,-1,bevel); return o
STITCH=[]
def ring_pts(o, d, u, z_fn=None, n=64, md=0.5, ang0=0, ang1=2*math.pi):
    d=d.normalized(); u=(u-d*u.dot(d)).normalized(); v=d.cross(u)
    pts=[]
    for k in range(n if ang1-ang0>=2*math.pi-1e-6 else n+1):
        a=ang0+(ang1-ang0)*k/n
        dirv=u*math.cos(a)+v*math.sin(a)
        r=cast(o+dirv*md, -dirv, md*1.2)  # from outside in
        if r[0] is not None: pts.append(r[0])
    return pts
def torso_ring(z, cy=-0.025, n=96):
    pts=[]
    for k in range(n):
        a=2*math.pi*k/n; dv=V((math.cos(a),math.sin(a)*1.0,0))
        r=cast(V((0,cy,z))+dv*0.5, -dv, 0.6)
        if r[0] is not None: pts.append(r[0])
    return pts
def leg_ring(sg, z, n=48):
    c = H_.lerp(K_,(H_.z-z)/(H_.z-K_.z)) if z>K_.z else K_.lerp(A_,(K_.z-z)/(K_.z-A_.z))
    c = V((sg*c.x,c.y,z)); return ring_pts(c, V((0,0,1)), V((1,0,0)), n=n)
def limb_ring(sg, a, b, t, n=48):
    A=V((sg*a.x,a.y,a.z)); Bv=V((sg*b.x,b.y,b.z)); d=(Bv-A); c=A+d*t
    return ring_pts(c, d, V((0,-1,0)), n=n)
leather=[]
belt = ribbon("GEO_captain_america_belt", torso_ring(1.075), 0.050, 0.013, 0.005, closed=True, bevel=0.0012); leather.append(belt)
belt2 = ribbon("GEO_captain_america_belt_lower", torso_ring(1.025), 0.014, 0.012, 0.004, closed=True); leather.append(belt2)
# harness straps (shoulder -> opposite belt), front and back
def waypts(a,b,n=24):
    return [a.lerp(b,i/(n-1)) for i in range(n)]
for sg in (1,-1):
    top=V((sg*0.105,-0.02,1.585))
    fpts=[]; 
    for i in range(30):
        t=i/29.0
        p=V((sg*0.105*(1-t) - sg*0.07*t*0, 0,0)); 
        x = sg*0.105*(1-t) + (-sg*0.055)*t
        z = 1.585*(1-t) + 1.095*t
        r=cast(V((x,-0.4,z)), V((0,1,0)), 0.6)
        if r[0] is not None: fpts.append(r[0])
    leather.append(ribbon("GEO_captain_america_strap_front_%s"%("L" if sg>0 else "R"), fpts, 0.030, 0.021, 0.0045, bevel=0.001))
    bpts=[]
    for i in range(30):
        t=i/29.0
        x = sg*0.10*(1-t) + (-sg*0.06)*t
        z = 1.58*(1-t) + 1.10*t
        r=cast(V((x,0.4,z)), V((0,-1,0)), 0.6)
        if r[0] is not None: bpts.append(r[0])
    leather.append(ribbon("GEO_captain_america_strap_back_%s"%("L" if sg>0 else "R"), bpts, 0.030, 0.014, 0.0045, bevel=0.001))
    # thigh straps, shin boot straps, upper-arm band
    for z,w_ in ((0.72,0.036),(0.62,0.03)):
        leather.append(ribbon("GEO_captain_america_thigh_strap_%s_%d"%("L" if sg>0 else "R",int(z*100)), leg_ring(sg,z), w_, 0.008, 0.004, closed=True, bevel=0.001))
    leather.append(ribbon("GEO_captain_america_boot_strap_%s"%("L" if sg>0 else "R"), ring_pts(V((sg*0.17,0.04,0.285)), V((0,0,1)), V((1,0,0)), n=48), 0.028, 0.0115, 0.004, closed=True, bevel=0.001))
    leather.append(ribbon("GEO_captain_america_boot_strap2_%s"%("L" if sg>0 else "R"), ring_pts(V((sg*0.17,0.04,0.20)), V((0,0,1)), V((1,0,0)), n=48), 0.024, 0.0115, 0.004, closed=True, bevel=0.001))
    # upper arm band under pauldron
    leather.append(ribbon("GEO_captain_america_arm_strap_%s"%("L" if sg>0 else "R"), limb_ring(sg,S_,E_,0.62), 0.030, 0.010, 0.004, closed=True, bevel=0.001))
    # forearm strap under bracers (visible) near elbow
    leather.append(ribbon("GEO_captain_america_elbow_strap_%s"%("L" if sg>0 else "R"), limb_ring(sg,E_,W_,0.15), 0.022, 0.009, 0.004, closed=True))
print("leather ribbons", len(leather))

# stitching object (thread quads floating on leather ribbons)
sb=bmesh.new()
for (pc,t,side,n) in STITCH:
    h=0.0026; w=0.0007
    vs=[sb.verts.new(pc+t*h*sx+side*w*sy+n*0.0003*(1 if sx==0 else 0)) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    try: sb.faces.new(vs)
    except Exception: pass
sb.normal_update()
for f in sb.faces:
    pass
stitching=new_obj("GEO_captain_america_stitching",sb); leather.append(stitching); stitching["cap_role"]="thread"
print("stitches",len(STITCH))
# piping (blue accent)
piping=[]
def line_pts(o, d, ang, ts, n=40):
    pass
for sg in (1,-1):
    pts=[]
    for i in range(24):
        z=1.47-0.38*i/23; 
        r=cast(V((sg*0.5,-0.0,z)), V((-sg,0,0)), 0.6)   # side seam torso (lateral)
        if r[0] is not None: pts.append(r[0])
    piping.append(ribbon("GEO_captain_america_pipe_side_%s"%("L" if sg>0 else "R"), pts, 0.0045, 0.0042, 0.0014))
    pts=[]
    for i in range(34):
        z=0.98-0.84*i/33
        r=cast(V((sg*0.6,0.0,z)), V((-sg,0,0)), 0.6)
        if r[0] is not None: pts.append(r[0])
    piping.append(ribbon("GEO_captain_america_pipe_leg_%s"%("L" if sg>0 else "R"), pts, 0.0045, 0.0042, 0.0014))
    pts=[]
    for i in range(20):
        t=i/19
        c=S_.lerp(E_,t) if t<0.5 else E_
        a=S_.lerp(E_, min(1,t*2)); 
    # arm outer line: along E->S upper arm top
    pts=[]
    for i in range(26):
        t=i/25
        c=(S_.lerp(E_,t/0.5) if t<0.5 else E_.lerp(W_,(t-0.5)/0.5)); c=V((sg*c.x,c.y,c.z))
        o_=c+V((0,0,0.5))*0 + V((sg*0.0,0,0))
        r=cast(c+V((sg*0.3,0,0.4)).normalized()*0.4, -V((sg*0.3,0,0.4)).normalized(), 0.6)
        if r[0] is not None: pts.append(r[0])
    piping.append(ribbon("GEO_captain_america_pipe_arm_%s"%("L" if sg>0 else "R"), pts, 0.0045, 0.0042, 0.0014))
# collar piping ring
collar_ring = ring_pts(V((0,-0.02,1.60)), V((0,0,1)), V((1,0,0)), n=64, md=0.3)
# collar band (suit neck trim) + piping
collar = ribbon("GEO_captain_america_collar", ring_pts(V((0,-0.015,1.590)), V((0,0,1)), V((1,0,0)), n=64, md=0.3), 0.035, 0.0075, 0.004, closed=True, bevel=0.001)
piping.append(ribbon("GEO_captain_america_pipe_collar", ring_pts(V((0,-0.015,1.612)), V((0,0,1)), V((1,0,0)), n=64, md=0.3), 0.004, 0.0075, 0.0015, closed=True))
for o in piping: pass

# ============ HARDWARE: buckles, rivets, pouches, emblem ============
hardware=[]; pouches=[]
def box(name, size, loc, basis, bevel=0.0012, rivets=False):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.0); bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    M=Matrix.Translation(loc)@basis.to_4x4(); bm.transform(M)
    o=new_obj(name,bm)
    if bevel: 
        b=o.modifiers.new("Bevel","BEVEL"); b.width=bevel; b.segments=2; b.limit_method='ANGLE'
    return o
def frame_at(p, hint=None):
    q,n=surf(p); 
    up=V((0,0,1)); t=up.cross(n).normalized(); u=n.cross(t).normalized()
    # local: X=t (side), Y=n (outward), Z=u (up)
    return q, Matrix((t, n, u)).transposed()
def pouch(name, p, size, off=0.02):
    q,B = frame_at(p); loc=q+B.col[1].to_3d()*(size[1]/2+off)
    o=box(name, size, loc, B, bevel=0.003); pouches.append(o)
    # flap + stud
    flap=box(name+"_flap",(size[0]*1.02,size[1]*0.3,size[2]*0.45), loc+B.col[1].to_3d()*(size[1]*0.35)+B.col[2].to_3d()*(size[2]*0.28), B, bevel=0.002); pouches.append(flap)
    st=box(name+"_stud",(0.01,0.006,0.01), loc+B.col[1].to_3d()*(size[1]*0.5+0.003)+B.col[2].to_3d()*(size[2]*0.05), B, bevel=0.002); hardware.append(st)
for sg in (1,-1):
    pouch("GEO_captain_america_pouch_front_%s"%("L" if sg>0 else "R"), V((sg*0.14,-0.2,1.07)), (0.075,0.04,0.095))
    pouch("GEO_captain_america_pouch_hip_%s"%("L" if sg>0 else "R"), V((sg*0.30,-0.02,1.06)), (0.065,0.035,0.085))
pouch("GEO_captain_america_pouch_back", V((0,0.3,1.07)), (0.15,0.04,0.075))
# thigh holster/utility pouch on right (-x) outer thigh
pouch("GEO_captain_america_pouch_thigh", V((-0.30,0.0,0.74)), (0.06,0.045,0.12), off=0.008)
# belt buckle (hex) + riveted harness junctions
def hex_mesh(bm, r, z0, z1, cx=0, cy=0):
    vs=[(cx+r*math.cos(math.radians(60*i+30)), cy+r*math.sin(math.radians(60*i+30))) for i in range(6)]
    b=[bm.verts.new((x,y,z0)) for x,y in vs]; t=[bm.verts.new((x,y,z1)) for x,y in vs]
    bm.faces.new(b[::-1]); bm.faces.new(t)
    for i in range(6): bm.faces.new((b[i],b[(i+1)%6],t[(i+1)%6],t[i]))
def chevron(bm, z0, z1, k=1.0):
    P=[(-0.040,-0.016),(0,0.026),(0.040,-0.016),(0.040,-0.032),(0,0.010),(-0.040,-0.032)]
    P=[(x*k,y*k) for x,y in P]
    b=[bm.verts.new((x,y,z0)) for x,y in P]; t=[bm.verts.new((x,y,z1)) for x,y in P]
    bm.faces.new(b[::-1]); bm.faces.new(t)
    for i in range(6): bm.faces.new((b[i],b[(i+1)%6],t[(i+1)%6],t[i]))
def emblem(name_prefix, center, rad, mat_group):
    q,n=surf(center); 
    B=Matrix(((1,0,0),(0,0,1),(0,-1,0))).transposed()   # local Z -> -Y world, local Y -> +Z
    # hex field (dark), rim (steel), chevron (steel)
    out=[]
    bm=bmesh.new(); hex_mesh(bm,rad,0,0.0075); o=new_obj(name_prefix+"_hex",bm)
    b=o.modifiers.new("Bevel","BEVEL"); b.width=0.0015; b.segments=2; b.limit_method='ANGLE'; out.append(o)
    bm=bmesh.new(); hex_mesh(bm,rad*1.0,0.0075,0.0105); 
    # rim: hex ring = outer hex minus inner hex → emulate with 3 thin boxes? use inset
    me_o=new_obj(name_prefix+"_rim",bm)
    bm=bmesh.new(); bm.from_mesh(me_o.data)
    fs=[f for f in bm.faces if f.normal.z>0.9]
    r=bmesh.ops.inset_region(bm,faces=fs,thickness=rad*0.1,depth=0)
    bmesh.ops.delete(bm,geom=fs,context='FACES_ONLY') if False else None
    top=[f for f in bm.faces if f.normal.z>0.9]
    bmesh.ops.delete(bm,geom=top,context='FACES')
    bm.to_mesh(me_o.data); bm.free(); 
    b=me_o.modifiers.new("Solid","SOLIDIFY"); b.thickness=0.0008; b.offset=0
    out.append(me_o)
    bm=bmesh.new(); chevron(bm,0.0075,0.0135,k=rad/0.05*0.95); o=new_obj(name_prefix+"_chevron",bm)
    b=o.modifiers.new("Bevel","BEVEL"); b.width=0.0012; b.segments=2; b.limit_method='ANGLE'; out.append(o)
    for o in out:
        o.matrix_world = Matrix.Translation(q+n*0.0)@B.to_4x4()
    return out, q, n
# chest emblem on sternum (placed over the gap, outside plates)
c_front=cast(V((0,-0.5,1.40)),V((0,1,0)))[0]
emb,q,n = emblem("GEO_captain_america_emblem", c_front, 0.048, None)
for o in emb: o.matrix_world = Matrix.Translation(c_front+V((0,-0.014,0)))@Matrix(((1,0,0),(0,0,-1),(0,1,0))).transposed().to_4x4()
# local axes: after matrix, local Z must face -Y: Matrix rows..., verify via bbox later
# belt buckle
bq=cast(V((0,-0.5,1.075)),V((0,1,0)))[0]
bk,_,_ = emblem("GEO_captain_america_buckle", bq, 0.028, None)
for o in bk: o.matrix_world = Matrix.Translation(bq+V((0,-0.020,0)))@Matrix(((1,0,0),(0,0,-1),(0,1,0))).transposed().to_4x4()
hardware += emb + bk
# rivets on plates (small domes) along plate centers: pecs, shoulder lames, shin plates
def rivet(p, r=0.0042):
    q,n=surf(p)
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=6,radius=r)
    for v in bm.verts: 
        if v.co.z<0: v.co.z=0
    bm.transform(Matrix.Translation(q+n*0.0125))
    return bm
rbm=bmesh.new()
rpts=[]
for sg in (1,-1):
    for (x,z) in ((0.04,1.325),(0.145,1.325),(0.04,1.44),(0.15,1.43)): rpts.append(V((sg*x,-0.3,z)))
    for z in (1.27,1.205,1.14): rpts.append(V((sg*0.095,-0.3,z)))
    for z in (0.415,0.335,0.25): rpts.append(V((sg*0.14,-0.3,z)))
for sg in (1,-1):
    for p in rpts: pass
rb=bmesh.new()
for p in rpts:
    r=cast(p,V((0,1,0)),0.7)
    if r[0] is None: continue
    q,n=r; 
    m=bmesh.new(); bmesh.ops.create_uvsphere(m,u_segments=10,v_segments=6,radius=0.0042)
    m.transform(Matrix.Translation(q+n*(0.0155 if p.z>1.1 else 0.0165)))
    me_=bpy.data.meshes.new("t"); m.to_mesh(me_); m.free(); rb.from_mesh(me_); bpy.data.meshes.remove(me_)
rivets=new_obj("GEO_captain_america_rivets", rb); hardware.append(rivets)
# ear comm unit
earp = box("GEO_captain_america_earpiece",(0.012,0.016,0.026),V((0.0795,0.002,1.735)),Matrix.Identity(3),bevel=0.004); hardware.append(earp)
boom = box("GEO_captain_america_earpiece_cable",(0.0025,0.0025,0.095),V((0.0775,0.002,1.69)),Matrix.Identity(3),bevel=0.001); hardware.append(boom)

# ============ SHIELD ============
R=0.38; DEPTH=0.055
def dome(r): return DEPTH*(1-(r/R)**2)
sh_objs=[]
# base dish (graphite back/skin)
bm=bmesh.new(); rings=18; seg=72
vr=[]
for i in range(rings+1):
    r=R*i/rings if i>0 else 0.0
    row=[]
    for k in range(seg if i>0 else 1):
        a=2*math.pi*k/seg
        row.append(bm.verts.new((r*math.cos(a), r*math.sin(a), dome(r))))
    vr.append(row)
for k in range(seg): bm.faces.new((vr[0][0],vr[1][(k+1)%seg],vr[1][k]))
for i in range(1,rings):
    for k in range(seg):
        bm.faces.new((vr[i][k],vr[i][(k+1)%seg],vr[i+1][(k+1)%seg],vr[i+1][k]))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
dish=new_obj("GEO_captain_america_shield_dish",bm); solid(dish,0.012,-1,0.002)
# plating segments: annular sectors
def ann_sector(r0,r1,a0,a1,nr=3,na=6,lift=0.0):
    bm=bmesh.new(); g=[]
    for i in range(nr+1):
        r=r0+(r1-r0)*i/nr; row=[]
        for k in range(na+1):
            a=a0+(a1-a0)*k/na
            row.append(bm.verts.new((r*math.cos(a), r*math.sin(a), dome(r)+lift)))
        g.append(row)
    for i in range(nr):
        for k in range(na): bm.faces.new((g[i][k],g[i][k+1],g[i+1][k+1],g[i+1][k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    return bm
plate_bm=bmesh.new()
ringsdef=[(0.075,0.145,6),(0.152,0.236,12),(0.243,0.335,18)]
for (r0,r1,ns) in ringsdef:
    for s in range(ns):
        gap=0.006/((r0+r1)/2)
        a0=2*math.pi*s/ns+gap/2+(math.pi/ns if r0>0.1 else 0); a1=2*math.pi*(s+1)/ns-gap/2+(math.pi/ns if r0>0.1 else 0)
        b=ann_sector(r0+0.003,r1-0.003,a0,a1,nr=3,na=4,lift=0.0)
        # chamfer outer corners: shrink radial ends slightly by scaling toward centre of sector
        tmp=bpy.data.meshes.new("t"); b.to_mesh(tmp); b.free(); plate_bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
plates_sh=new_obj("GEO_captain_america_shield_plates",plate_bm)
solid(plates_sh,0.006,1,0.0018,2,30)    # raised plates
# rim: torus
bm=bmesh.new(); 
for k in range(seg):
    pass
rim_r=R; tub=0.0085
rv=[]
nseg=96; ntub=10
for k in range(nseg):
    a=2*math.pi*k/nseg; row=[]
    for j in range(ntub):
        b_=2*math.pi*j/ntub
        rr=rim_r-0.002+tub*math.cos(b_)
        row.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), dome(R)+tub*math.sin(b_)*1.1+0.004)))
    rv.append(row)
for k in range(nseg):
    for j in range(ntub):
        bm.faces.new((rv[k][j],rv[(k+1)%nseg][j],rv[(k+1)%nseg][(j+1)%ntub],rv[k][(j+1)%ntub]))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
rim=new_obj("GEO_captain_america_shield_rim",bm)
# inner rim step ring (accent line)
bm=bmesh.new()
for k in range(seg*0+1): pass
inr=0.345
rv=[];ntub=6;nseg=96
for k in range(nseg):
    a=2*math.pi*k/nseg; row=[]
    for j in range(ntub):
        b_=2*math.pi*j/ntub
        rr=inr+0.0028*math.cos(b_)
        row.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), dome(inr)+0.0028*math.sin(b_)+0.009)))
    rv.append(row)
for k in range(nseg):
    for j in range(ntub): bm.faces.new((rv[k][j],rv[(k+1)%nseg][j],rv[(k+1)%nseg][(j+1)%ntub],rv[k][(j+1)%ntub]))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
inline=new_obj("GEO_captain_america_shield_inlay_ring",bm)
# central crest: hex boss + chevron inlay in blue
bm=bmesh.new(); hex_mesh(bm,0.068,dome(0)-0.001,dome(0)+0.016)
boss=new_obj("GEO_captain_america_shield_boss",bm); b=boss.modifiers.new("Bevel","BEVEL"); b.width=0.003; b.segments=2; b.limit_method='ANGLE'
bm=bmesh.new(); hex_mesh(bm,0.060,dome(0)+0.0155,dome(0)+0.0185)
hexin=new_obj("GEO_captain_america_shield_crest_hex",bm)
bm=bmesh.new(); chevron(bm,dome(0)+0.0185,dome(0)+0.0215,k=1.25)
chev=new_obj("GEO_captain_america_shield_crest_chevron",bm)
# back: strap loops + grip + standoffs
back=[]
def tube(name, pts, rad, seg=8):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rad; cu.bevel_resolution=2; cu.resolution_u=6
    sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts): sp.points[i].co=(p[0],p[1],p[2],1)
    o=bpy.data.objects.new(name,cu); CH.objects.link(o); return o
def flat_loop(name, cx, w, h, rad_arm, z_arm):
    pass
# loops in shield-local coords: z negative = behind. forearm runs along local -Y? set by orientation below.
loops=[]
for yy in (0.115,-0.06):
    bm=bmesh.new(); n=24
    # strap loop: arch over forearm (arm axis along local Y), arch in XZ plane
    for i in range(n+1):
        a=math.pi*i/n
        x=0.056*math.cos(a)*1.0; z=-0.012-0.070*math.sin(a)
    path=[V((0.058*math.cos(math.pi*i/20), yy, dome(0)-0.012-0.075*math.sin(math.pi*i/20)*0.9)) for i in range(21)]
    # ribbon with width 0.034 along Y, thickness 0.004
    bm=bmesh.new(); rows=[]
    for p in path:
        rows.append((bm.verts.new((p.x,p.y+0.017,p.z)),bm.verts.new((p.x,p.y-0.017,p.z))))
    for i in range(len(rows)-1): bm.faces.new((rows[i][0],rows[i+1][0],rows[i+1][1],rows[i][1]))
    o=new_obj("GEO_captain_america_shield_strap_%d"%int(yy*100),bm); solid(o,0.005,0,0.0008); loops.append(o)
    # mount plates
    for sx in (-0.058,0.058):
        mp=box("GEO_captain_america_shield_mount",(0.03,0.05,0.006),V((sx,yy,dome(0)-0.009)),Matrix.Identity(3),bevel=0.0012); loops.append(mp)
        rv=box("GEO_captain_america_shield_rv",(0.008,0.008,0.004),V((sx,yy,dome(0)-0.0125)),Matrix.Identity(3),bevel=0.0012); loops.append(rv)
# grip bar: across (along X) near the wrist end
grip=box("GEO_captain_america_shield_grip",(0.13,0.026,0.026),V((0,-0.22,dome(0.22)-0.045)),Matrix.Identity(3),bevel=0.008)
bk1=box("GEO_captain_america_shield_gripmount1",(0.012,0.04,0.045),V((-0.06,-0.22,dome(0.22)-0.022)),Matrix.Identity(3),bevel=0.003)
bk2=box("GEO_captain_america_shield_gripmount2",(0.012,0.04,0.045),V((0.06,-0.22,dome(0.22)-0.022)),Matrix.Identity(3),bevel=0.003)
loops += [grip,bk1,bk2]
shield_parts = [dish,plates_sh,rim,inline,boss,hexin,chev]+loops
# placeholder materials so join keeps per-part slots
def role_of(o):
    return "graphite" if o in (dish,rim,) else "plate" if o is plates_sh else "blue" if o in (hexin,chev,inline) else "steel" if o in (boss,) else "leather" if "strap" in o.name else "steel"
for o in shield_parts:
    ph=bpy.data.materials.get("PH_"+role_of(o)) or bpy.data.materials.new("PH_"+role_of(o))
    o.data.materials.clear(); o.data.materials.append(ph)
# join shield into one object, placed at forearm
for o in shield_parts:
    if o.modifiers:
        activate(o)
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception as ex: print("mod fail",o.name,m.name,ex)
# group materials by marking material slots via names for stage-4 (store as custom prop per part)
for o in shield_parts:
    role = "graphite" if o in (dish,rim,) else "plate" if o is plates_sh else "blue" if o in (hexin,chev,inline) else "steel" if o in (boss,) else "leather" if "strap" in o.name else "steel"
    o["cap_role"]=role
# orient: local Z = shield front normal; local Y = down along forearm
eL=V((E_.x,E_.y,E_.z)); wL=V((W_.x,W_.y,W_.z)); down=(wL-eL).normalized()
horiz=V((0.7,0.7,0)); horiz=(horiz-down*horiz.dot(down)).normalized()   # along disc, away from body
nrm=horiz.cross(down).normalized()        # candidate
if nrm.dot(V((0.7,-0.7,0)))<0: nrm=-nrm
# local axes: X=horiz, Y=down(-> local Y = along forearm toward wrist =  -?), Z=nrm
Yloc=down; Xloc=Yloc.cross(nrm).normalized(); 
Mrot=Matrix((Xloc,Yloc,nrm)).transposed()
mid=eL.lerp(wL,0.52)
cent=mid+nrm*(0.0 + 0.10)    # dish back surface sits ~0.10 from forearm axis
Mshield=Matrix.Translation(cent)@Mrot.to_4x4()
# the loops sit at dome(0)-0.075 below dish apex: shift so arm axis passes through loop centre
Mshield=Matrix.Translation(cent+nrm*0.075)@Mrot.to_4x4()
bpy.ops.object.select_all(action='DESELECT')
for o in shield_parts: o.select_set(True)
bpy.context.view_layer.objects.active=dish
bpy.ops.object.join()
shield=bpy.context.view_layer.objects.active; shield.name="GEO_captain_america_shield"; shield.data.name="GEO_captain_america_shield"
shield.matrix_world=Mshield
bpy.ops.object.transform_apply(location=False,rotation=False,scale=False)
print("shield bbox", [round(x,3) for x in shield.dimensions])

# ============ FINALISE: apply modifiers on costume parts ============
costume = [suit,gloves,boots,collar]+plates+leather+piping+pouches+hardware
costume=[o for o in costume if o]
for o in costume:
    if o.modifiers:
        activate(o)
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception as ex: print("mod fail",o.name,m.name,ex)
# record roles
roles={}
for o in plates: o["cap_role"]="steel"
for o in leather:
    if o.get("cap_role")!="thread": o["cap_role"]="leather"
for o in piping: o["cap_role"]="blue"
for o in pouches: o["cap_role"]="leather"
for o in hardware:
    o["cap_role"]= "blue" if False else ("steel" if "rivets" not in o.name else "steel")
suit["cap_role"]="suit"; collar["cap_role"]="suit"; gloves["cap_role"]="leather"; boots["cap_role"]="leather"
earp["cap_role"]="steel"; boom["cap_role"]="leather"
for o in bpy.data.objects:
    if o.name.startswith("GEO_") and o.type=='MESH':
        o.data.shade_smooth(); 
print("COSTUME TRIS", tri_count([o for o in bpy.data.objects if o.type=='MESH']))
print("objects", len([o for o in bpy.data.objects if o.type=='MESH']))
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/cap_v03.blend")
