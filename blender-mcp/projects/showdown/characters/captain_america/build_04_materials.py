"""Stage 4: procedural PBR materials (8 on the character): skin, eye, mouth, hair, suit, steel, leather(+thread/sole), blue. Shield adds graphite."""
import bpy, bmesh, math, sys
sys.path.insert(0, "/home/user/1mpactfuls/blender-mcp/projects/showdown/characters/captain_america")
from capkit import *
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=OUT+"/cap_v03.blend")
def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+0.055)/1.055)**2.4 if x>0.04045 else x/12.92 for x in c)+(1,)
# ---- rest-position attribute on every mesh
for o in bpy.data.objects:
    if o.type=='MESH':
        a=o.data.attributes.get("rp") or o.data.attributes.new("rp",'FLOAT_VECTOR','POINT')
        a.data.foreach_set("vector",[c for v in o.data.vertices for c in v.co])
# ---- node helpers
class G:
    def __init__(s,m):
        m.use_nodes=True; s.m=m; s.nt=m.node_tree; s.nt.nodes.clear(); s.y=0
    def n(s,t,**kw):
        nd=s.nt.nodes.new(t)
        for k,v in kw.items():
            if k=='inputs':
                for kk,vv in v.items():
                    if isinstance(vv,(tuple,list)) and len(vv)==3 and nd.inputs[kk].type in ('RGBA',):  vv=tuple(vv)+(1,)
                    nd.inputs[kk].default_value=vv
            else: setattr(nd,k,v)
        return nd
    def L(s,a,b): s.nt.links.new(a,b)
    def rp(s):
        a=s.n('ShaderNodeAttribute',attribute_name='rp',attribute_type='GEOMETRY'); return a.outputs['Vector']
    def math(s,op,a,b=None,clamp=False):
        n=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,x in enumerate((a,b)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: s.L(x,n.inputs[i])
        return n.outputs[0]
    def vmath(s,op,a,b=None):
        n=s.n('ShaderNodeVectorMath',operation=op)
        for i,x in enumerate((a,b)):
            if x is None: continue
            if isinstance(x,(tuple,list,Vector)): n.inputs[i].default_value=tuple(x)
            else: s.L(x,n.inputs[i])
        return n
    def noise(s,vec,scale,detail=4,rough=0.5,dist=0.0,w=None):
        n=s.n('ShaderNodeTexNoise',inputs={'Scale':scale,'Detail':detail,'Roughness':rough}); s.L(vec,n.inputs['Vector']); return n
    def ramp(s,fac,stops,interp='LINEAR'):
        n=s.n('ShaderNodeValToRGB'); n.color_ramp.interpolation=interp
        n.color_ramp.elements[0].position=stops[0][0]; n.color_ramp.elements[0].color=stops[0][1]
        n.color_ramp.elements[1].position=stops[-1][0]; n.color_ramp.elements[1].color=stops[-1][1]
        for p,c in stops[1:-1]:
            e=n.color_ramp.elements.new(p); e.color=c
        s.L(fac,n.inputs['Fac']); return n
    def mix(s,a,b,f):
        n=s.n('ShaderNodeMix',data_type='RGBA')
        if isinstance(f,(int,float)): n.inputs[0].default_value=f
        else: s.L(f,n.inputs[0])
        for i,x in ((6,a),(7,b)):
            if isinstance(x,(tuple,list)): n.inputs[i].default_value=tuple(x)+((1,) if len(x)==3 else ())
            else: s.L(x,n.inputs[i])
        return n.outputs[2]
    def maprange(s,v,a,b,c=0,d=1,clamp=True):
        n=s.n('ShaderNodeMapRange',clamp=clamp); n.inputs[1].default_value=a;n.inputs[2].default_value=b;n.inputs[3].default_value=c;n.inputs[4].default_value=d
        s.L(v,n.inputs[0]); return n.outputs[0]
    def princ(s):
        p=s.n('ShaderNodeBsdfPrincipled'); o=s.n('ShaderNodeOutputMaterial'); s.L(p.outputs[0],o.inputs[0]); return p,o
    def objinfo(s): return s.n('ShaderNodeObjectInfo')
    def sep(s,v):
        n=s.n('ShaderNodeSeparateXYZ'); s.L(v,n.inputs[0]); return n
    def bump(s,h,strength,dist=0.01):
        n=s.n('ShaderNodeBump',inputs={'Strength':strength,'Distance':dist}); s.L(h,n.inputs['Height']); return n.outputs[0]
    def blob(s,rp,c,r):   # gaussian-ish falloff around point c, radius r
        d=s.vmath('DISTANCE',rp,tuple(c)); return s.maprange(d.outputs['Value'],0,r,1,0)
mats={}
def M(name): 
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); return G(m)

# ================= SKIN =================
body=bpy.data.objects["GEO_captain_america_body"]
hv=[v.co for v in body.data.vertices if v.co.z>1.68]
nose=min((v for v in hv if abs(v.x)<0.012 and 1.68<v.z<1.76), key=lambda v:v.y)
ear=max((v for v in hv if 1.70<v.z<1.78), key=lambda v:v.x)
print("nose",nose,"ear",ear)
g=M("CAP_skin"); rp=g.rp(); p,o=g.princ()
nz=g.noise(rp,6,3,0.5); nz2=g.noise(rp,900,2,0.6)
base=g.mix(lin("#c98a6b"),lin("#b87358"),nz.outputs['Fac'])
red=lin("#d1624f")
mask=g.math('MAXIMUM',g.blob(rp,(0,nose.y+0.004,nose.z),0.022), g.blob(rp,(0.056,nose.y+0.03,nose.z-0.03),0.04))
mask=g.math('MAXIMUM',mask,g.blob(rp,(-0.056,nose.y+0.03,nose.z-0.03),0.04))
mask=g.math('MAXIMUM',mask,g.blob(rp,(ear.x,ear.y,ear.z),0.028)); mask=g.math('MAXIMUM',mask,g.blob(rp,(-ear.x,ear.y,ear.z),0.028))
mask=g.math('MULTIPLY',mask,0.55)
base=g.mix(base,red,mask)
# lips
mz=1.6765
lipm=g.math('MULTIPLY',g.blob(rp,(0,-0.150,mz),0.03),0.8)
base=g.mix(base,lin("#a8525a"),lipm)
# stubble shadow: lower face
sx=g.sep(rp)
low=g.math('MULTIPLY',g.maprange(sx.outputs['Z'],1.725,1.65,0,1), g.maprange(g.sep(rp).outputs['Y'],-0.02,-0.12,0,1))
vor=g.n('ShaderNodeTexVoronoi',inputs={'Scale':1100,'Randomness':1.0}); g.L(rp,vor.inputs['Vector'])
dots=g.maprange(vor.outputs['Distance'],0.15,0.35,1,0)
stub=g.math('MULTIPLY',g.math('MULTIPLY',low,dots),0.75)
stub=g.math('MULTIPLY',stub,g.maprange(nz.outputs['Fac'],0.35,0.65,0.5,1.0))
lipclear=g.maprange(g.vmath('DISTANCE',rp,(0,-0.152,mz)).outputs['Value'],0.012,0.022,0,1)
stub=g.math('MULTIPLY',stub,lipclear)
base=g.mix(base,lin("#3d3c47"),stub)
# mouth interior darkness
cav=g.math('MULTIPLY',g.maprange(g.sep(rp).outputs['Y'],-0.146,-0.136,0,1),g.blob(rp,(0,-0.125,mz),0.06))
base=g.mix(base,lin("#4a1216"),g.math('MULTIPLY',cav,1.0,True))
g.L(base,p.inputs['Base Color'])
rough=g.ramp(g.noise(rp,60,3,0.6).outputs['Fac'],[(0.3,(0.42,0.42,0.42,1)),(0.7,(0.62,0.62,0.62,1))])
g.L(rough.outputs['Color'],p.inputs['Roughness'])
pores=g.math('ADD',g.math('MULTIPLY',nz2.outputs['Fac'],0.6),g.math('MULTIPLY',dots,0.4))
bn=g.bump(pores,0.18,0.002); g.L(bn,p.inputs['Normal'])
p.inputs['Subsurface Weight'].default_value=0.25; p.inputs['Subsurface Scale'].default_value=0.012
p.inputs['Subsurface Radius'].default_value=(1.0,0.32,0.2)
p.inputs['Specular IOR Level'].default_value=0.45; p.inputs['Coat Weight'].default_value=0.0
body.data.materials.clear(); body.data.materials.append(g.m)

# ================= EYE (eyeball + cornea) =================
g=M("CAP_eye"); p,o=g.princ(); oi=g.objinfo()
tc=g.n('ShaderNodeTexCoord'); loc=tc.outputs['Object']; sp=g.sep(loc)
rad=g.math('POWER',g.math('ADD',g.math('POWER',sp.outputs['X'],2),g.math('POWER',sp.outputs['Y'],2)),0.5)
front=g.maprange(sp.outputs['Z'],0.0,0.004,0,1)
iris_m=g.math('MULTIPLY',g.maprange(rad,0.0062,0.0056,0,1),front)
pup_m=g.maprange(rad,0.0027,0.0022,0,1)
ang=g.n('ShaderNodeTexNoise',inputs={'Scale':90,'Detail':6}); 
streak=g.n('ShaderNodeVectorMath',operation='MULTIPLY'); streak.inputs[1].default_value=(1,1,0.0)
g.L(loc,streak.inputs[0]); g.L(streak.outputs[0],ang.inputs['Vector'])
irisc=g.ramp(g.maprange(rad,0.0,0.0058,0,1),[(0,lin("#8a6a3a")),(0.45,lin("#5a7f9a")),(1,lin("#1f3a52"))])
irisc2=g.mix(irisc.outputs['Color'],lin("#2c4a63"),g.math('MULTIPLY',g.maprange(ang.outputs['Fac'],0.4,0.7,0,1),0.6))
sclera=g.mix(lin("#e9e2dc"),lin("#c9806f"),g.math('MULTIPLY',g.maprange(g.noise(loc,300,3,0.7).outputs['Fac'],0.55,0.75,0,1),0.45))
col=g.mix(sclera,irisc2,iris_m); col=g.mix(col,(0.0,0.0,0.0),pup_m)
g.L(col,p.inputs['Base Color']); p.inputs['Roughness'].default_value=0.16; p.inputs['Coat Weight'].default_value=1.0; p.inputs['Coat Roughness'].default_value=0.0
p.inputs['Specular IOR Level'].default_value=0.6
# cornea branch: transparent + glossy, chosen via object alpha
tr=g.n('ShaderNodeBsdfTransparent'); gl=g.n('ShaderNodeBsdfGlossy',inputs={'Roughness':0.0}); fr=g.n('ShaderNodeFresnel',inputs={'IOR':1.4})
mixg=g.n('ShaderNodeMixShader'); g.L(fr.outputs[0],mixg.inputs[0]); g.L(tr.outputs[0],mixg.inputs[1]); g.L(gl.outputs[0],mixg.inputs[2])
sel=g.n('ShaderNodeMixShader'); g.L(oi.outputs['Alpha'],sel.inputs[0]); g.L(p.outputs[0],sel.inputs[1]); g.L(mixg.outputs[0],sel.inputs[2])
for l in list(g.nt.links):
    if l.to_node.type=='OUTPUT_MATERIAL': g.nt.links.remove(l)
g.L(sel.outputs[0],o.inputs[0]); g.m.blend_method='BLEND' if hasattr(g.m,'blend_method') else None
eye_mat=g.m
# ================= MOUTH (teeth/tongue) =================
g=M("CAP_mouth"); p,o=g.princ(); oi=g.objinfo(); rp=g.rp()
g.L(oi.outputs['Color'],p.inputs['Base Color']); p.inputs['Roughness'].default_value=0.28
p.inputs['Subsurface Weight'].default_value=0.2; p.inputs['Subsurface Scale'].default_value=0.004; p.inputs['Subsurface Radius'].default_value=(1,.4,.3)
p.inputs['Coat Weight'].default_value=0.5; p.inputs['Coat Roughness'].default_value=0.05
g.L(g.bump(g.noise(rp,700,2,0.5).outputs['Fac'],0.1,0.001),p.inputs['Normal'])
mouth_mat=g.m
# ================= HAIR =================
g=M("CAP_hair"); p,o=g.princ(); hi=g.n('ShaderNodeHairInfo')
c=g.ramp(hi.outputs['Intercept'],[(0,lin("#1a120c")),(1,lin("#3a2a1c"))])
c2=g.mix(c.outputs['Color'],lin("#524030"),g.math('MULTIPLY',hi.outputs['Random'],0.5))
g.L(c2,p.inputs['Base Color']); p.inputs['Roughness'].default_value=0.38; p.inputs['Anisotropic'].default_value=0.0
p.inputs['Coat Weight'].default_value=0.2; p.inputs['Specular IOR Level'].default_value=0.7
hair_mat=g.m
# ================= SUIT =================
g=M("CAP_suit"); p,o=g.princ(); rp=g.rp()
nA=g.noise(rp,4,2,0.5); var=g.maprange(nA.outputs['Fac'],0.35,0.65,0,1)
navy=lin("#1b2742"); navy2=lin("#14203a")
col=g.mix(navy2,navy,var)
chk=g.n('ShaderNodeTexChecker',inputs={'Scale':1400}); g.L(rp,chk.inputs['Vector'])
fine=g.noise(rp,2600,1,0.5)
weave=g.math('ADD',g.math('MULTIPLY',chk.outputs['Fac'],0.5),g.math('MULTIPLY',fine.outputs['Fac'],0.7))
col=g.mix(col,lin("#2a3a63"),g.math('MULTIPLY',weave,0.35))
# seams: centre lines
sx=g.sep(rp)
ax=g.math('ABSOLUTE',sx.outputs['X'])
seam=g.maprange(ax,0.0012,0.0004,0,1)      # centre seam groove
seam=g.math('MULTIPLY',seam,g.maprange(sx.outputs['Z'],1.0,1.1,0,1))
# thigh seams
legz=0
for zc in (0.66,0.78,0.34):
    legz=g.math('MAXIMUM',legz if legz else 0.0,g.maprange(g.math('ABSOLUTE',g.math('SUBTRACT',sx.outputs['Z'],zc)),0.0012,0.0004,0,1))
legz=g.math('MULTIPLY',legz,g.maprange(sx.outputs['Z'],0.9,0.8,0,1))
seams=g.math('MAXIMUM',seam,legz)
# joint folds
folds=0.0; 
def fold(J,r,axis,freq):
    global folds
    m=g.blob(rp,J,r)
    d=g.vmath('DOT_PRODUCT',rp,tuple(Vector(axis).normalized())).outputs['Value']
    nn=g.noise(rp,30,2,0.5).outputs['Fac']
    w=g.math('SINE',g.math('ADD',g.math('MULTIPLY',d,freq),g.math('MULTIPLY',nn,5.0)))
    f=g.math('MULTIPLY',m,g.math('ADD',g.math('MULTIPLY',w,0.5),0.5))
    folds=g.math('ADD',folds,f) if folds else f
for sg in (1,-1):
    fold((sg*0.325,-0.035,1.20),0.075,(sg*0.35,0,-0.9),620)     # elbow inner
    fold((sg*0.322,0.03,1.20),0.05,(sg*0.35,0,-0.9),700)
    fold((sg*0.15,-0.045,0.50),0.085,(sg*0.1,0,-1),560)  # knee front
    fold((sg*0.15,0.06,0.50),0.085,(sg*0.1,0,-1),480)    # knee back
    fold((sg*0.19,0.0,1.38),0.075,(sg*0.2,0,-1),560)      # armpit
    fold((sg*0.2,0.0,1.12),0.11,(0,0,1),520)              # waist side
    fold((sg*0.11,-0.105,0.93),0.09,(0.2,0.4,1),500)      # hip crease
    fold((sg*0.4,-0.02,1.0),0.04,(sg*0.2,0,-1),800)       # wrist
folds=g.math('MULTIPLY',folds,0.9)
height=g.math('ADD',g.math('ADD',g.math('MULTIPLY',weave,0.35),g.math('MULTIPLY',folds,0.9)),g.math('MULTIPLY',seams,-0.9))
g.L(g.bump(height,0.5,0.004),p.inputs['Normal'])
col=g.mix(col,lin("#0e1628"),g.math('MULTIPLY',seams,0.8))
col=g.mix(col,lin("#101a30"),g.math('MULTIPLY',folds,0.5))
g.L(col,p.inputs['Base Color']); p.inputs['Roughness'].default_value=0.56
p.inputs['Sheen Weight'].default_value=0.55; p.inputs['Sheen Roughness'].default_value=0.4; p.inputs['Sheen Tint'].default_value=lin("#4a64a8")
p.inputs['Specular IOR Level'].default_value=0.4
suit_mat=g.m
# ================= STEEL (brushed anisotropic, scratches, edge wear) =================
def metal(name, base_hex, rough0, aniso, tint_scale=1.0, radial=False, wear_hex=None):
    g=M(name); p,o=g.princ(); rp=g.rp()
    st=g.n('ShaderNodeTexNoise',inputs={'Scale':250,'Detail':6,'Roughness':0.6}); 
    sv=g.vmath('MULTIPLY',rp,(1,1,60)) if not radial else g.vmath('MULTIPLY',rp,(1,1,1))
    streak=g.vmath('MULTIPLY',rp,(60,60,2500) if not radial else (900,900,30))
    n1=g.n('ShaderNodeTexNoise',inputs={'Scale':1.0,'Detail':5,'Roughness':0.65}); g.L(streak.outputs[0],n1.inputs['Vector'])
    brush=n1.outputs['Fac']
    sc=g.n('ShaderNodeTexNoise',inputs={'Scale':40,'Detail':4,'Roughness':0.5}); g.L(rp,sc.inputs['Vector'])
    scr=g.n('ShaderNodeTexVoronoi',inputs={'Scale':60,'Randomness':1.0}); scr.feature='DISTANCE_TO_EDGE'; g.L(g.vmath('MULTIPLY',rp,(1,1,0.15) if not radial else (1,1,1)).outputs[0],scr.inputs['Vector'])
    scratch=g.maprange(scr.outputs['Distance'],0.0,0.012,1,0)
    scratch=g.math('MULTIPLY',scratch,g.maprange(sc.outputs['Fac'],0.5,0.62,0,1))
    ao=g.n('ShaderNodeAmbientOcclusion',inside=True,only_local=True,inputs={'Distance':0.006}); 
    wear=g.maprange(ao.outputs['AO'],0.8,0.45,0,1)
    wearn=g.math('MULTIPLY',wear,g.maprange(g.noise(rp,25,4,0.6).outputs['Fac'],0.35,0.6,0.3,1))
    col=g.mix(lin(base_hex),lin(wear_hex or "#b8bcc2"),wearn)
    col=g.mix(col,lin("#8d9199"),g.math('MULTIPLY',scratch,0.5))
    col=g.mix(col,lin("#16181b" ) if False else (0.0,0.0,0.0), g.math('MULTIPLY',g.maprange(sc.outputs['Fac'],0.0,0.4,0.1,0),0.0))
    g.L(col,p.inputs['Base Color']); p.inputs['Metallic'].default_value=1.0
    r=g.maprange(brush,0.3,0.7,rough0-0.1,rough0+0.1); r=g.math('ADD',r,g.math('MULTIPLY',scratch,0.15))
    g.L(r,p.inputs['Roughness'])
    p.inputs['Anisotropic'].default_value=aniso
    tg=g.n('ShaderNodeTangent',direction_type='RADIAL',axis='Z'); g.L(tg.outputs[0],p.inputs['Tangent'])
    h=g.math('ADD',g.math('MULTIPLY',brush,0.4),g.math('MULTIPLY',scratch,-0.8))
    g.L(g.bump(h,0.12,0.002),p.inputs['Normal'])
    return g.m
steel_mat=metal("CAP_steel","#8f949b",0.34,0.65)
graphite_mat=metal("CAP_graphite","#2b2e34",0.38,0.55,radial=True,wear_hex="#7b808a")
# ================= LEATHER (+thread, +sole via object colour/alpha) =================
g=M("CAP_leather"); p,o=g.princ(); rp=g.rp(); oi=g.objinfo()
vo=g.n('ShaderNodeTexVoronoi',inputs={'Scale':650,'Randomness':1.0}); g.L(rp,vo.inputs['Vector'])
grain=g.maprange(vo.outputs['Distance'],0.15,0.55,1,0)
bign=g.noise(rp,12,4,0.55).outputs['Fac']
ao=g.n('ShaderNodeAmbientOcclusion',inside=True,only_local=True,inputs={'Distance':0.005}); wear=g.maprange(ao.outputs['AO'],0.85,0.5,0,1)
wearm=g.math('MULTIPLY',wear,g.maprange(g.noise(rp,35,4,0.6).outputs['Fac'],0.4,0.6,0.2,1))
oc=oi.outputs['Color']
base=g.mix(oc,g.mix(oc,(0.5,0.4,0.3),0.6),wearm)
base=g.mix(base,(0.0,0.0,0.0),g.math('MULTIPLY',g.maprange(bign,0.4,0.7,0,0.35),1))
isthread=g.maprange(oi.outputs['Alpha'],0.3,0.4,0,1)*1 if False else g.maprange(oi.outputs['Alpha'],0.3,0.4,0,1)
issole=g.maprange(oi.outputs['Alpha'],0.8,0.9,0,1)
sz=g.sep(rp).outputs['Z']
solem=g.math('MULTIPLY',issole,g.maprange(sz,0.034,0.026,0,1))
base=g.mix(base,lin("#0d0d0e"),solem)
g.L(base,p.inputs['Base Color'])
rr=g.math('ADD',g.maprange(bign,0.3,0.7,0.42,0.62),g.math('MULTIPLY',wearm,-0.12))
rr=g.math('ADD',rr,g.math('MULTIPLY',solem,0.2)); 
g.L(rr,p.inputs['Roughness'])
g.L(g.bump(g.math('ADD',g.math('MULTIPLY',grain,0.8),g.math('MULTIPLY',bign,0.2)),0.35,0.0012),p.inputs['Normal'])
p.inputs['Specular IOR Level'].default_value=0.5; p.inputs['Coat Weight'].default_value=0.08
leather_mat=g.m
# ================= BLUE accent =================
g=M("CAP_blue"); p,o=g.princ(); rp=g.rp()
g.L(g.mix(lin("#4f86f0"),lin("#6a9bff"),g.noise(rp,50,2,0.5).outputs['Fac']),p.inputs['Base Color'])
p.inputs['Roughness'].default_value=0.3; p.inputs['Emission Color'].default_value=lin("#4f86f0"); p.inputs['Emission Strength'].default_value=1.2
p.inputs['Metallic'].default_value=0.2
blue_mat=g.m
# ---------- assign ----------
role_mat={"suit":suit_mat,"steel":steel_mat,"leather":leather_mat,"thread":leather_mat,"blue":blue_mat,"graphite":graphite_mat,"plate":graphite_mat}
colors={"leather":(0.30,0.15,0.065,1.0)}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith("GEO_"): continue
    if o==body: continue
    n=o.name
    if "eye_" in n: 
        o.data.materials.clear(); o.data.materials.append(eye_mat); o.color=(1,1,1,1.0 if False else 0.0); continue
    if "cornea" in n:
        o.data.materials.clear(); o.data.materials.append(eye_mat); o.color=(1,1,1,1.0); continue
    if "teeth" in n: o.data.materials.clear(); o.data.materials.append(mouth_mat); o.color=(0.78,0.74,0.62,1); continue
    if "tongue" in n: o.data.materials.clear(); o.data.materials.append(mouth_mat); o.color=(0.48,0.14,0.15,1); continue
    role=o.get("cap_role")
    if "shield" in n:
        rm={"PH_graphite":graphite_mat,"PH_plate":graphite_mat,"PH_blue":blue_mat,"PH_steel":steel_mat,"PH_leather":leather_mat}
        for i,sl in enumerate(o.material_slots):
            o.data.materials[i]=rm[sl.material.name]
        o.color=(0.30,0.15,0.065,1.0); continue
    if role is None: continue
    o.data.materials.clear(); o.data.materials.append(role_mat[role])
    if role=="leather":
        if "gloves" in n: o.color=(0.045,0.04,0.035,1.0)
        elif "boots" in n: o.color=(0.09,0.06,0.04,0.95)
        elif "boom" in n: o.color=(0.02,0.02,0.022,1)
        else: o.color=(0.30,0.15,0.065,1.0)
    if role=="thread": o.color=(0.62,0.5,0.32,0.35)
# hair curves materials
for n,m in (("hair",hair_mat),("brows",hair_mat),("stubble",hair_mat)):
    o=bpy.data.objects["GEO_captain_america_"+n]; o.data.materials.append(m)
# the single shield object: build multi-material from role props before join? (joined). Handle by face material via z-parts:
print("materials", [m.name for m in bpy.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/cap_v04.blend")
