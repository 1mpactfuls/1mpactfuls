"""Download extra CC0 Poly Haven assets to /tmp/blender-projects/showdown/assets/arena/ (idempotent)."""
import json, os, subprocess
DST = "/tmp/blender-projects/showdown/assets/arena"
UA = "Mozilla/5.0 blender-asset-fetch"
MODELS = ["street_lamp_01", "street_lamp_02", "Barrel_01", "plastic_crate_01", "WetFloorSign_01", "painted_wooden_bench"]
TEXTURES = ["asphalt_04", "brushed_concrete_03", "beige_wall_001", "brick_wall_006", "brick_4"]
def curl(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0: return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["curl", "-sSfL", "-A", UA, "-o", out, url], check=True)
def api(p):
    return json.loads(subprocess.run(["curl", "-sSfL", "-A", UA, "https://api.polyhaven.com/" + p], check=True, capture_output=True).stdout)
for m in MODELS:
    try:
        f = api("files/" + m)["blend"]["1k"]["blend"]
        d = os.path.join(DST, "models", m)
        curl(f["url"], os.path.join(d, os.path.basename(f["url"])))
        for rel, inc in f.get("include", {}).items(): curl(inc["url"], os.path.join(d, rel))
        print("model", m, flush=True)
    except Exception as e: print("FAIL", m, e)
for t in TEXTURES:
    try:
        files = api("files/" + t)
        for k, name in {"Diffuse": "Diffuse", "Rough": "Rough", "nor_gl": "nor_gl", "AO": "AO"}.items():
            if k in files and "2k" in files[k]:
                curl(files[k]["2k"]["jpg"]["url"], os.path.join(DST, "tex", f"{t}_{name}.jpg"))
        print("tex", t, flush=True)
    except Exception as e: print("FAIL", t, e)
