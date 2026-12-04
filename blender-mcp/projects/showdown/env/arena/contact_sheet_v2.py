"""Stage 1 v2 contact sheet (PIL): labelled tiles, 2400 px wide, JPEG q85. python3 contact_sheet_v2.py"""
import json, os
from PIL import Image, ImageDraw, ImageFont
D = "/tmp/blender-projects/showdown/stage1_v2"; W = 2400; PAD = 6
def tm(f):
    try: return json.load(open(f))
    except Exception: return {}
ct = tm(D + "/char/studio_timings.json"); at = tm(D + "/arena_timings.json"); ct2 = tm(D + "/char/close_timings.json"); ca = tm(D + "/char/dusk_timings.json")
def tile(path, label, w, t=None):
    im = Image.open(path).convert("RGB"); h = int(im.size[1] * w / im.size[0]); im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im); txt = label + (("  %ds" % t) if t else "")
    d.rectangle((0, 0, 8 * len(txt) + 10, 18), fill=(0, 0, 0)); d.text((5, 3), txt, fill=(255, 235, 120)); return im
def row(items, w_each):
    ims = [tile(p, l, w_each, t) for p, l, t in items]; H = max(i.size[1] for i in ims)
    r = Image.new("RGB", (W, H), (12, 12, 14)); x = 0
    for im in ims: r.paste(im, (x, 0)); x += im.size[0] + PAD
    return r
rows = []
cw = (W - 3 * PAD) // 4
g = lambda k, d: d.get(k)
rows.append(row([(D + "/char/studio_front.png", "CHAR studio front 1280x720", g("front", ct)), (D + "/char/studio_side.png", "side", g("side", ct)), (D + "/char/studio_back.png", "back", g("back", ct)), (D + "/char/studio_q3.png", "3/4", g("q3", ct))], cw))
rows.append(row([(D + "/char/dusk_hero.png", "CHAR dusk HDRI 1280x720", g("hero", ca)), (D + "/char/close_face2.png", "face close-up 640x360", g("face2", ct2)), (D + "/char/close_fist.png", "glove fist close-up", g("fist", ct2)), (D + "/char/close_boot.png", "boot close-up", g("boot", ct2))], cw))
r3 = row([(D + "/dev/facecontrols.jpg", "FACE CONTROLS neutral/blink_L/blink_R/brow_down | brow_up/jaw_open/smile/grit_teeth (each 1.0)", None), (D + "/dev/deform_sheet.jpg", "DEFORM regression: arms overhead, squat, punch, shield block, fist curl, head turn", None)], (W - PAD) // 2)
rows.append(r3)
rows.append(row([(D + "/arena_aerial.png", "ARENA aerial 960x540", g("arena_aerial.png", at)), (D + "/arena_avenue.png", "avenue", g("arena_avenue.png", at)), (D + "/arena_hero_low.png", "hero_low", g("arena_hero_low.png", at)), (D + "/arena_puddle.png", "puddle", g("arena_puddle.png", at))], cw))
rows.append(row([(D + "/arena_char_hero_low.png", "CHARACTER in arena @ CAM_hero_low", g("arena_char_hero_low.png", at))], (W - PAD) // 2 if False else 1200))
Hh = sum(r.size[1] for r in rows) + PAD * len(rows)
S = Image.new("RGB", (W, Hh), (12, 12, 14)); y = 0
for r in rows: S.paste(r, (0, y)); y += r.size[1] + PAD
S.save(D + "/contact_sheet.jpg", quality=85); print(S.size, os.path.getsize(D + "/contact_sheet.jpg"))
