"""python3 contact_sheet.py OUT.jpg img1 img2 ... (2 columns)"""
import sys
from PIL import Image
out, files = sys.argv[1], sys.argv[2:]
ims = [Image.open(f).convert("RGB") for f in files]
w, h = ims[0].size; rows = (len(ims) + 1) // 2
sh = Image.new("RGB", (w * 2, h * rows))
for i, im in enumerate(ims): sh.paste(im.resize((w, h)), ((i % 2) * w, (i // 2) * h))
sh.save(out, quality=90)
