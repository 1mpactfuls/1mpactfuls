import bpy, mathutils, sys, os
out=sys.argv[sys.argv.index('--')+1]
sc=bpy.context.scene
names=sorted(o.name for o in bpy.data.objects if o.name.startswith('DEST'))
groups={}
for n in names:
    k='_'.join(n.split('_')[:2]) if not n.startswith('DEST_car') else 'DEST_car'
    groups.setdefault(k,[]).append(bpy.data.objects[n])
print("DESTGROUPS",{k:len(v) for k,v in groups.items()})
for o in bpy.data.objects: o.hide_render=True
for lc in bpy.context.view_layer.layer_collection.children:
    pass
def unexclude(lc):
    lc.exclude=False; lc.hide_viewport=False
    for c in lc.children: unexclude(c)
unexclude(bpy.context.view_layer.layer_collection)
sh=sc.display.shading
sc.render.engine='BLENDER_WORKBENCH'; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1; sc.render.film_transparent=False; sc.render.use_compositing=False; sc.render.use_sequencer=False
sh=sc.display.shading; sh.background_type='VIEWPORT'; sh.background_color=(0.08,0.08,0.09); sh.light='STUDIO'; sh.color_type='RANDOM'; sh.show_cavity=True; sh.show_shadows=True
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=640,360,100
cam=bpy.data.objects.new('CAMdest',bpy.data.cameras.new('CAMdest')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=35
for k,objs in groups.items():
    for o in bpy.data.objects: o.hide_render=True
    pts=[]
    for o in objs:
        if o.type!='MESH': continue
        o.hide_render=False; o.hide_viewport=False; o.hide_set(False)
        pts+= [o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
    if not pts: continue
    c=sum(pts,mathutils.Vector())/len(pts); ds=sorted((p-c).length for p in pts); r=ds[int(len(ds)*0.9)]
    d=mathutils.Vector((0.8,-1.0,0.7)).normalized()
    cam.location=c+d*r*2.6
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_end=r*20
    sc.render.filepath=os.path.join(out,'dest_%s.png'%k)
    bpy.ops.render.render(write_still=True)
    print("DESTRENDER",k,len(objs))
