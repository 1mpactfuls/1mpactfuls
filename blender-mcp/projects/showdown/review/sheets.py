from PIL import Image, ImageDraw, ImageFont
import os, time
S='/tmp/blender-projects/showdown/'; V=S+'stage1_v2/'; D=V+'dev/'; F=S+'stage1_final/'; W='/tmp/claude-0/s/364142722363/scratchpad/vr/'
OUT='/home/user/1mpactfuls/blender-mcp/projects/showdown/review/2026-12-04_progress/'
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15); big=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
except: font=big=ImageFont.load_default()
COL={'FINAL':(90,220,120),'DEV':(250,200,60),'TEST':(110,170,255),'OLD':(230,110,110),'GEO':(200,160,255)}
def mtime(p): return time.strftime('%H:%M',time.localtime(os.path.getmtime(p)))
def tile(path,label,status,crop=None,tw=640,th=360):
    im=Image.open(path).convert('RGB')
    if crop:
        w,h=im.size; im=im.crop((int(crop[0]*w),int(crop[1]*h),int(crop[2]*w),int(crop[3]*h)))
    im.thumbnail((tw,th-26)); t=Image.new('RGB',(tw,th),(22,22,24)); t.paste(im,((tw-im.width)//2,26))
    d=ImageDraw.Draw(t); d.rectangle((0,0,tw,25),fill=(0,0,0))
    d.text((6,4),f'[{status}] {label}',fill=COL[status],font=font)
    d.text((6,th-20),f'{os.path.basename(path)} @{mtime(path)}'+(' (crop)' if crop else ''),fill=(200,200,200),font=font)
    name=f"{status}_{os.path.basename(path).rsplit('.',1)[0]}{'_crop' if crop else ''}.jpg"
    t.save(OUT+'tiles/'+name,quality=85); return t
def sheet(name,title,tiles,cols):
    tw,th=tiles[0].size; rows=(len(tiles)+cols-1)//cols
    s=Image.new('RGB',(tw*cols,th*rows+44),(12,12,14)); d=ImageDraw.Draw(s)
    d.text((10,8),title,fill=(255,255,255),font=big)
    for i,t in enumerate(tiles): s.paste(t,((i%cols)*tw,44+(i//cols)*th))
    s.save(OUT+name,quality=85); print(name,s.size,os.path.getsize(OUT+name)//1024,'KB')
C=V+'char/'
sheet('A_cap_v09_model.jpg','Captain America cap_v09 - model, materials, close-ups (green=final render, yellow=dev preview)',[
 tile(C+'studio_front.png','front | Eevee 1280x720 | cap_v09','FINAL'),
 tile(C+'studio_side.png','side | cap_v09','FINAL'),
 tile(C+'studio_back.png','back | cap_v09','FINAL'),
 tile(C+'studio_q3.png','3/4 | cap_v09','FINAL'),
 tile(D+'g1_face.png','face close-up | cap_v09','DEV'),
 tile(D+'g2_faceU.png','face up-angle | cap_v09','DEV'),
 tile(C+'studio_front.png','armour/chest close-up | cap_v09','FINAL',crop=(.36,.12,.64,.52)),
 tile(C+'studio_q3.png','shield close-up | cap_v09','FINAL',crop=(.42,.18,.78,.80)),
 tile(D+'f1_boot.png','boot close-up | pre-v09 dev build','DEV'),
 tile(D+'b1_bootQ.png','boot 3/4 | early boot build (w1)','DEV'),
 tile(D+'c1_handF.png','glove front | early glove build (w1)','DEV'),
 tile(D+'fist_fA.png','glove fist curl | cap_w3/v09','TEST'),
],4)
fk=['neutral','blink_L','blink_R','brow_down','brow_up','jaw_open','smile','grit_teeth']
sheet('B_cap_v09_face_controls.jpg','cap_v09 facial controls at 1.0 (preview renders, not yet reviewed)',[tile(D+f'fk_{k}_face.png',f'shape key: {k}','TEST') for k in fk],4)
dp=['1arms','2squat','3punch','4block','5fist','6head']
sheet('C_cap_rig_deformation.jpg','RIG_captain_america deformation regression (preview, pre-v09 dev build 11:55)',[tile(D+f'deform/d_{k}_{v}.png',f'{k[1:]} | {"front" if v=="F" else "3/4"}','TEST') for k in dp for v in 'FQ'],4)
A=V+'arena_dev/'
sheet('D_arena_v08.jpg','Arena arena_v08 (green=final 1280x720, yellow=640x360 dev preview, purple=geometry-only Workbench)',[
 tile(V+'arena_hero_low.png','CAM_hero_low (gameplay cam) | arena_v08','FINAL'),
 tile(V+'arena_aerial.png','CAM_aerial overview | arena_v08','FINAL'),
 tile(V+'arena_char_hero_low.png','Cap v09 in arena @hero_low | v08','FINAL'),
 tile(A+'ar_avenue.png','CAM_avenue street level | arena_v08','DEV'),
 tile(A+'ar_puddle.png','CAM_puddle reflections | arena_v08','DEV'),
 tile(A+'ar_avenue.png','cars detail | arena_v08','DEV',crop=(.25,.45,.85,.95)),
 tile(W+'dest_DEST_slab.png','DEST_slab 26 road chunks | v08','GEO'),
 tile(W+'dest_DEST_glass.png','DEST_glass 31 shards (hidden) | v08','GEO'),
 tile(W+'dest_DEST_car.png','DEST_car wreck parts 10 (hidden) | v08','GEO'),
 tile(W+'dest_DEST_lamp.png','DEST_lamp 4 pieces (hidden) | v08','GEO'),
],4)
sheet('E_before_after.jpg','Before (red = previous version) vs after',[
 tile(F+'char_front.png','BEFORE cap_v08 front','OLD'), tile(C+'studio_front.png','AFTER cap_v09 front','FINAL'),
 tile(F+'char_q3.png','BEFORE cap_v08 3/4','OLD'), tile(C+'studio_q3.png','AFTER cap_v09 3/4','FINAL'),
 tile(F+'arena_aerial.png','BEFORE arena_v07 aerial','OLD'), tile(V+'arena_aerial.png','AFTER arena_v08 aerial','FINAL'),
 tile(F+'arena_hero_low.png','BEFORE arena_v07 hero_low','OLD'), tile(V+'arena_hero_low.png','AFTER arena_v08 hero_low','FINAL'),
],4)
