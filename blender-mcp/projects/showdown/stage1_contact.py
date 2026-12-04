"""Combine the Stage-1 finals into stage1_final/contact_sheet.jpg (labelled tiles, with render times)."""
import json, os
from PIL import Image, ImageDraw
D = "/tmp/blender-projects/showdown/stage1_final/"
tm = {}
for f in ("char_timings.json", "arena_timings.json"):
    if os.path.exists(D + f): tm.update(json.load(open(D + f)))
tiles = [("char_front", "Cap turnaround: front (Eevee studio)"), ("char_side", "side"), ("char_back", "back"), ("char_q3", "3/4"), ("char_dusk", "dusk HDRI (Eevee)"), ("char_hero_cycles", "Cycles hero"),
         ("arena_aerial", "arena CAM_aerial"), ("arena_avenue", "CAM_avenue"), ("arena_hero_low", "CAM_hero_low"), ("arena_puddle", "CAM_puddle"), ("arena_char_hero_low", "Cap in arena @hero_low")]
W, H = 640, 360
cols = 3; rows = (len(tiles) + cols - 1) // cols
S = Image.new("RGB", (W * cols, H * rows), (20, 20, 20))
for i, (n, lab) in enumerate(tiles):
    p = D + n + ".png"
    if not os.path.exists(p): continue
    im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS); x, y = (i % cols) * W, (i // cols) * H
    S.paste(im, (x, y)); d = ImageDraw.Draw(S)
    t = tm.get(n + ".png", tm.get(n.replace("char_", ""), None))
    d.rectangle((x, y, x + W, y + 18), fill=(0, 0, 0)); d.text((x + 6, y + 3), "%s  [%s]" % (lab, ("%.0f s" % t) if t else "n/a"), fill=(255, 255, 0))
S.save(D + "contact_sheet.jpg", quality=90); print("saved")
