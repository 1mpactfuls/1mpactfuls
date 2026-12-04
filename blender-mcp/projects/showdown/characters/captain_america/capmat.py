"""Shared shader-node helper G (extracted from build_04) + colour utils."""
import bpy, math
from mathutils import Vector
def lin(h):
    h=h.lstrip("#"); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+0.055)/1.055)**2.4 if x>0.04045 else x/12.92 for x in c)+(1,)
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
def M(name):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); return G(m)
