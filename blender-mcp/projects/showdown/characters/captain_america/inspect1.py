import bpy, bmesh
from mathutils import Vector
c=bpy.data.collections['CH_captain_america']
print("COLL objs", len(c.all_objects))
tot=0
nomat=[];far=[]
for o in c.all_objects:
    if o.type=='MESH':
        me=o.data; t=sum(len(p.vertices)-2 for p in me.polygons); tot+=t
        mats=[s.material.name if s.material else None for s in o.material_slots]
        if not any(mats): nomat.append((o.name,t,len(o.modifiers)))
        bm=bmesh.new(); bm.from_mesh(me)
        loose=sum(1 for e in bm.edges if not e.link_faces)
        lv=sum(1 for v in bm.verts if not v.link_edges)
        zf=sum(1 for f in bm.faces if f.calc_area()<1e-10)
        if loose or lv or zf: print("LOOSE",o.name,loose,lv,zf)
        bm.free()
        bb=[o.matrix_world@Vector(v) for v in o.bound_box]
        mx=max(abs(v.x) for v in bb); my=max(abs(v.y) for v in bb); mz=max(v.z for v in bb)
        if mx>1.2 or my>1.2 or mz>2.3: far.append((o.name,round(mx,2),round(my,2),round(mz,2)))
print("tris",tot); print("NOMAT",nomat); print("FAR",far)
print("mats",[m.name for m in bpy.data.materials])
for o in c.all_objects:
    print(o.name,o.type,o.parent.name if o.parent else '-',[m.type for m in o.modifiers] if o.modifiers else '', [s.material.name if s.material else None for s in o.material_slots][:2], (len(o.data.polygons) if o.type=='MESH' else ''))
print("scene objs outside coll",[o.name for o in bpy.context.scene.objects if o.name not in c.all_objects])
