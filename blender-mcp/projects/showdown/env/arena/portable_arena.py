"""(Run on the WORKING /tmp copy; writes the repo copy.) Make the REPO copy of an arena checkpoint self-contained: copy every used image into checkpoints/assets/<subfolders>, re-encode non-hero textures to
<=1K JPG q90 when the set exceeds ~150 MB, point images at //assets/... and save.  Run on the repo copy:
blender -b /tmp/blender-projects/showdown/env/arena/arena_v08.blend --factory-startup --python portable_arena.py -- arena_v08.blend"""
import bpy, os, shutil, sys
import numpy as np
sys.path.append("/usr/local/lib/python3.13/site-packages")
from PIL import Image
NAME = sys.argv[sys.argv.index("--") + 1]
CK = "/home/user/1mpactfuls/blender-mcp/projects/showdown/checkpoints"; AR = CK + "/assets"
ROOT = "/tmp/blender-projects/showdown/assets"
HERO = ("asphalt_02", "asphalt_04", "concrete_pavement", "brushed_concrete_03")
KEEP_EXT = (".hdr",)
os.makedirs(AR, exist_ok=True)
def real(p): return os.path.normpath(os.path.realpath(bpy.path.abspath(p)))
used = [i for i in bpy.data.images if (i.users > 0 or i.use_fake_user) and i.source in ('FILE', 'SEQUENCE', 'TILED')]
plan = []; total = 0
for i in used:
    p = real(i.filepath)
    if not os.path.exists(p): print("MISSING SOURCE", i.name, p); continue
    rel = os.path.relpath(p, ROOT) if p.startswith(ROOT) else "misc/" + os.path.basename(p)
    plan.append((i, p, rel)); total += os.path.getsize(p)
print("source total MB", round(total / 1e6, 1), "images", len(plan))
shrink = total > 150e6
done = {}
for i, p, rel in plan:
    ext = os.path.splitext(rel)[1].lower(); hero = any(h in rel for h in HERO)
    dst_rel = rel
    if shrink and not hero and ext not in KEEP_EXT:
        dst_rel = os.path.splitext(rel)[0] + ".jpg"
        dst = AR + "/" + dst_rel; os.makedirs(os.path.dirname(dst), exist_ok=True)
        if dst not in done:
            if ext == ".exr":
                src_img = bpy.data.images.load(p, check_existing=False); w, h = src_img.size; ch = src_img.channels
                a = np.empty(w * h * 4, dtype=np.float32); src_img.pixels.foreach_get(a); a = np.clip(a.reshape(h, w, 4)[:, :, :3], 0, 1)
                im = Image.fromarray((a[::-1] * 255 + 0.5).astype(np.uint8)); bpy.data.images.remove(src_img)
            else:
                im = Image.open(p).convert("RGB")
            if max(im.size) > 1024: im = im.resize((1024, 1024) if im.size[0] == im.size[1] else (1024, max(1, int(im.size[1] * 1024 / im.size[0]))), Image.LANCZOS)
            im.save(dst, quality=90); done[dst] = 1
    else:
        dst = AR + "/" + dst_rel; os.makedirs(os.path.dirname(dst), exist_ok=True)
        if dst not in done: shutil.copy2(p, dst); done[dst] = 1
    i.filepath = "//assets/" + dst_rel
    if dst_rel.endswith(".jpg") and ext != ".jpg": i.file_format = 'JPEG'
tot2 = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(AR) for f in fs)
print("assets MB", round(tot2 / 1e6, 1), "max single MB", round(max(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(AR) for f in fs) / 1e6, 1))
bpy.ops.wm.save_as_mainfile(filepath=CK + "/" + NAME, relative_remap=False)
print("SAVED portable")
