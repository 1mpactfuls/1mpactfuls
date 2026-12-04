"""High-quality hero vehicles: rounded subdivided body with real wheel arches (boolean), arch flares + liners, lathe tyres,
spoked rims with hub/lugs/brake discs, lens headlights/tail lights, bumpers, mirrors, door seams, clearcoat wet-dirt paint, reflective glass."""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix
from arena_cars import KINDS, build_body, crumple
from arena_lib import *
from arena_mats import simple_mat

def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def _n(nt, t, **k):
    n = nt.nodes.new(t)
    for a, b in k.items():
        if a == 'i':
            for kk, vv in b.items(): n.inputs[kk].default_value = vv
        else: setattr(n, a, b)
    return n
def paint_hq(name, color, wet=True):
    m, nt = _mat(name); L = nt.links.new; out = _n(nt, 'ShaderNodeOutputMaterial'); p = _n(nt, 'ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs[0])
    tc = _n(nt, 'ShaderNodeTexCoord'); sep = _n(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    sc = _n(nt, 'ShaderNodeVectorMath', operation='MULTIPLY'); sc.inputs[1].default_value = (7.0, 7.0, 0.9); L(tc.outputs['Object'], sc.inputs[0])
    nz = _n(nt, 'ShaderNodeTexNoise', i={'Scale': 1.0, 'Detail': 5, 'Roughness': 0.6}); L(sc.outputs[0], nz.inputs['Vector'])
    low = _n(nt, 'ShaderNodeMapRange', i={1: 0.62, 2: 0.08, 3: 0.0, 4: 1.0}); L(sep.outputs['Z'], low.inputs[0])
    nm = _n(nt, 'ShaderNodeMapRange', i={1: 0.38, 2: 0.7, 3: 0.35, 4: 1.0}); L(nz.outputs['Fac'], nm.inputs[0])
    dirt = _n(nt, 'ShaderNodeMath', operation='MULTIPLY', use_clamp=True); L(low.outputs[0], dirt.inputs[0]); L(nm.outputs[0], dirt.inputs[1])
    mx = _n(nt, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = (*color[:3], 1); mx.inputs[7].default_value = (0.045, 0.038, 0.03, 1)
    d2 = _n(nt, 'ShaderNodeMath', operation='MULTIPLY'); d2.inputs[1].default_value = 0.88; L(dirt.outputs[0], d2.inputs[0]); L(d2.outputs[0], mx.inputs[0]); L(mx.outputs[2], p.inputs['Base Color'])
    rr = _n(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); rr.inputs[1].default_value = 0.45; rr.inputs[2].default_value = 0.2; L(dirt.outputs[0], rr.inputs[0]); L(rr.outputs[0], p.inputs['Roughness'])
    vr = _n(nt, 'ShaderNodeTexVoronoi', i={'Scale': 110.0}); L(tc.outputs['Object'], vr.inputs['Vector'])
    bm_ = _n(nt, 'ShaderNodeMapRange', i={1: 0.3, 2: 0.2, 3: 0.0, 4: 1.0}); L(vr.outputs['Distance'], bm_.inputs[0])
    bu = _n(nt, 'ShaderNodeBump', i={'Strength': 0.2, 'Distance': 0.002}); L(bm_.outputs[0], bu.inputs['Height']); L(bu.outputs[0], p.inputs['Normal'])
    p.inputs['Metallic'].default_value = 0.45; p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.02; p.inputs['Specular IOR Level'].default_value = 0.7
    return m
def glass_hq():
    m, nt = _mat("car_glass_hq"); out = _n(nt, 'ShaderNodeOutputMaterial'); p = _n(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], out.inputs[0])
    p.inputs['Base Color'].default_value = (0.012, 0.016, 0.02, 1); p.inputs['Roughness'].default_value = 0.02; p.inputs['Specular IOR Level'].default_value = 1.0; p.inputs['IOR'].default_value = 1.5
    p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.0; return m
class HQMats:
    def __init__(s, cm):
        s.glass = glass_hq(); s.trim = cm.trim; s.head = cm.head; s.tail = cm.tail; s.tail_on = cm.tail_on; s.plate = cm.plate; s.tyre = cm.tyre; s.rim = cm.rim
        s.iron = simple_mat("car_brake", (.08, .075, .07), rough=.5, metal=.9); s.black = simple_mat("car_black", (.006, .006, .007), rough=.8)
        s.chrome = simple_mat("car_chrome", (.7, .7, .72), rough=.12, metal=1.0); s.sign = cm.sign
def _cyl_x(bm, cx, cy, cz, r, x0, x1, seg, mat, cap=True, flip=False):
    a = []; b = []
    for i in range(seg):
        t = 2 * math.pi * i / seg; y = cy + r * math.cos(t); z = cz + r * math.sin(t)
        a.append(bm.verts.new((x0, y, z))); b.append(bm.verts.new((x1, y, z)))
    fs = []
    for i in range(seg):
        j = (i + 1) % seg; q = (a[i], a[j], b[j], b[i]); fs.append(bm.faces.new(q[::-1] if flip else q))
    if cap: fs.append(bm.faces.new(a[::-1])); fs.append(bm.faces.new(b))
    for f in fs: f.material_index = mat
    return fs
def _bbox(bm, c, s, mat, bev=0.0):
    vs = bm_box(bm, c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2, mat)
    if bev:
        vset = set(vs); es = {e for v in vs for e in v.link_edges if e.verts[0] in vset and e.verts[1] in vset}
        bmesh.ops.bevel(bm, geom=list(es), offset=bev, segments=2, affect='EDGES')
    return vs
def _ell(bm, c, s, mat, seg=12):
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 1, radius=1.0)
    for v in res['verts']: v.co = V((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mat
def wheel_hq(kind, M):
    K = KINDS[kind]; r = K["wr"]; tw = .26 if kind != "bus" else .32; bm = bmesh.new()
    prof = [(r * .62, -tw / 2), (r * .93, -tw / 2), (r * .985, -tw * .4), (r, -tw * .2), (r, tw * .2), (r * .985, tw * .4), (r * .93, tw / 2), (r * .62, tw / 2)]
    vs = [bm.verts.new((x, 0, rr)) for rr, x in prof]; es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(1, 0, 0), angle=2 * math.pi, steps=28, use_merge=True)
    for f in bm.faces: f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # rim barrel + lip
    prof = [(r * .66, -tw * .5), (r * .6, -tw * .47), (r * .6, tw * .3), (r * .5, tw * .3)]
    vs = [bm.verts.new((x, 0, rr)) for rr, x in prof]; es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    before = set(bm.faces); bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(1, 0, 0), angle=2 * math.pi, steps=20, use_merge=True)
    for f in set(bm.faces) - before: f.material_index = 1
    # spokes (10) + hub + lugs
    for k in range(10):
        a = k * math.tau / 10; ox = -tw * .38
        sv = bm_box(bm, ox - .012, ox + .012, -.018, .018, r * .12, r * .6, 1)
        bmesh.ops.rotate(bm, verts=sv, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "X"))
    _cyl_x(bm, 0, 0, 0, r * .16, -tw * .42, -tw * .3, 16, 1)
    for k in range(5):
        a = k * math.tau / 5; _cyl_x(bm, 0, math.cos(a) * r * .13, math.sin(a) * r * .13, .012, -tw * .46, -tw * .4, 6, 3)
    # brake disc + caliper
    _cyl_x(bm, 0, 0, 0, r * .52, -tw * .1, -tw * .06, 24, 3)
    cv = bm_box(bm, -tw * .2, 0.0, -.05, .05, r * .36, r * .62, 3)
    me = bm_to_mesh(bm, "wheelhq_" + kind)
    for m in (M.tyre, M.rim, M.rim, M.iron): me.materials.append(m)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35)); return me
def make_car_hq(kind, name, C, M, paint, loc, heading, brake=False, dent=0.0, dent_zone="front", seed=1, lvl=1):
    K = KINDS[kind]; bm = bmesh.new(); build_body(bm, kind, dict(paint=0, glass=1, trim=2), sub=6)
    me = bm_to_mesh(bm, name + "_base")
    for s_ in (paint, M.glass, M.trim): me.materials.append(s_)
    if dent: crumple(me, kind, dent, seed, dent_zone)
    o = obj(name, me, C, loc, (0, 0, heading))
    wr = K["wr"]; track = K["track"]; st = K["st"]
    # wheel-arch cutters
    cutters = []
    for y in K["wheel_y"]:
        for sx in (-1, 1):
            cb = bmesh.new(); _cyl_x(cb, 0, 0, 0, wr + .075, sx * (track - .3), sx * (track + .55), 24, 0); cme = bm_to_mesh(cb, name + "_cut")
            co = bpy.data.objects.new(name + "_cutter", cme); C.objects.link(co); co.location = (0, y, wr); co.parent = o; co.hide_render = True; co.hide_viewport = True; co.display_type = 'WIRE'
            m_ = o.modifiers.new("arch", 'BOOLEAN'); m_.operation = 'DIFFERENCE'; m_.solver = 'EXACT'; m_.object = co; cutters.append(co)
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = lvl; sub.render_levels = lvl
    dg = bpy.context.evaluated_depsgraph_get(); ev = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    for co in cutters: bpy.data.objects.remove(co, do_unlink=True)
    o.modifiers.clear(); old = o.data; o.data = ev; bpy.data.meshes.remove(old)
    ev.shade_smooth(); ev.set_sharp_from_angle(angle=math.radians(42))
    # details (not subdivided)
    d = bmesh.new(); yF, yR = st[-1][0], st[0][0]
    zf = {"sedan": .64, "suv": .8, "van": .8, "bus": 1.0}[kind]; ww = {"sedan": .62, "suv": .66, "van": .65, "bus": 1.0}[kind]; w = st[-1][3]
    for sx in (-1, 1):
        _bbox(d, (sx * ww, yF - .005, zf), (.4, .1, .13), 2, .02); _ell(d, (sx * ww, yF + .012, zf), (.17, .045, .045), 3)         # housing + lens
        _bbox(d, (sx * ww, yR + .005, zf + .06), (.38, .08, .1), 2, .02); _ell(d, (sx * ww, yR - .008, zf + .06), (.17, .03, .04), 5 if brake else 4)
        for y in K["wheel_y"]:
            _cyl_x(d, 0, y, wr, wr + .06, sx * (track - .22), sx * (track + .02), 24, 2, cap=False, flip=(sx > 0))      # arch liner (black trim)
            # flare ring around the arch
            sidex = sx * (K["st"][len(st) // 2][3] + .005)
            pts = [(sidex, y + (wr + .09) * math.cos(a), wr + (wr + .09) * math.sin(a)) for a in [math.radians(10 + 160 * i / 14) for i in range(15)]]
            rings = []
            for (px, py, pz) in pts:
                n_ = V((0, py - y, pz - wr)).normalized()
                rings.append([d.verts.new(V((px, py, pz)) + n_ * o_ + V((sx * dx, 0, 0))) for o_, dx in ((0.0, -.02), (.035, -.02), (.035, .028), (0.0, .028))])
            for a_, b_ in zip(rings[:-1], rings[1:]):
                for k in range(4):
                    f = d.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k])); f.material_index = 2
        _bbox(d, (sx * (K["st"][len(st) // 2][3] + .08), {"sedan": .72, "suv": .95, "van": 1.55, "bus": 5.0}[kind], {"sedan": 1.04, "suv": 1.14, "van": 1.5, "bus": 2.0}[kind]), (.13, .2, .1), 2, .025)   # mirror
        for yy in (K["wheel_y"][0] + .55, K["wheel_y"][1] - .55):   # door handles
            _bbox(d, (sx * (K["st"][len(st) // 2][3] + .008), yy, .84 if kind == "sedan" else .98), (.02, .16, .03), 2, .006)
    _bbox(d, (0, yF + .02, .42), (1.1, .1, .24), 2, .03)                                   # grille
    for k in range(5): _bbox(d, (0, yF + .075, .35 + k * .04), (.95, .01, .012), 6)
    _bbox(d, (0, yF + .07, .29), (w * 1.78, .2, .17), 2, .05); _bbox(d, (0, yR - .07, .31), (w * 1.78, .2, .19), 2, .05)
    _bbox(d, (0, yF + .13, .36), (.5, .02, .12), 6); _bbox(d, (0, yR - .17, .46), (.5, .02, .12), 6)
    me2 = bm_to_mesh(d, name + "_detail")
    for m in (paint, M.trim, M.trim, M.head, M.tail, M.tail_on, M.plate): pass
    for m in (M.chrome, M.trim, M.black, M.head, M.tail, M.tail_on, M.plate): me2.materials.append(m)
    # slot map: 0 chrome,1 trim,2 black trim,3 head,4 tail,5 tail_on,6 plate -> remap used indices: housing=2->black, lens=3->head, tail 4/5, grille 2, slats 6->plate? keep
    me2.shade_smooth(); me2.set_sharp_from_angle(angle=math.radians(45))
    od = obj(name + "_detail", me2, C, (0, 0, 0)); od.parent = o
    wm = wheel_hq(kind, M); wheels = []
    for i, y in enumerate(K["wheel_y"]):
        for sx in (-1, 1):
            wo = bpy.data.objects.new(f"{name}_wheel_{i}{'R' if sx > 0 else 'L'}", wm); C.objects.link(wo)
            wo.parent = o; wo.location = (sx * (K["track"] + .0), y, wr)
            if sx > 0: wo.rotation_euler = (0, 0, math.pi)
            wheels.append(wo)
    return o, wheels
