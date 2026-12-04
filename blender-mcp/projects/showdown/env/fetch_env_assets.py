"""Download the extra CC0 Poly Haven assets used by the env build into assets/env/ (idempotent).

  python3 env/fetch_env_assets.py

Models: 1k .blend + their texture includes -> assets/env/models/<id>/
Textures: 2k jpg (Diffuse, Rough, nor_gl, AO) -> assets/env/tex/<id>_<map>.jpg  (same naming as assets/tex/)
All Poly Haven assets are CC0. See env/ASSETS.md for why each one is used.
"""
import json, os, subprocess, sys

DST = "/tmp/blender-projects/showdown/assets/env"
UA = "Mozilla/5.0 blender-asset-fetch"
MODELS = ["concrete_road_barrier", "concrete_road_barrier_02", "fire_hydrant", "metal_trash_can", "water_manhole_cover",
          "utility_box_02", "trashbag", "cardboard_box_01", "modular_street_seating", "rollershutter_door",
          "modular_fire_escape"]
TEXTURES = ["concrete_tile_facade", "rectangular_facade_tiles_02", "granite_tile", "plastered_wall_04", "bitumen",
            "dry_decay_leaves", "concrete_panels", "gravel_concrete"]
MAPS = {"Diffuse": "Diffuse", "Rough": "Rough", "nor_gl": "nor_gl", "AO": "AO"}


def curl(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["curl", "-sSfL", "-A", UA, "-o", out, url], check=True)


def api(path):
    r = subprocess.run(["curl", "-sSfL", "-A", UA, "https://api.polyhaven.com/" + path], check=True, capture_output=True)
    return json.loads(r.stdout)


for m in MODELS:
    f = api("files/" + m)["blend"]["1k"]["blend"]
    d = os.path.join(DST, "models", m)
    curl(f["url"], os.path.join(d, os.path.basename(f["url"])))
    for rel, inc in f.get("include", {}).items():
        curl(inc["url"], os.path.join(d, rel))
    print("model", m, flush=True)

for t in TEXTURES:
    files = api("files/" + t)
    for k, name in MAPS.items():
        if k in files and "2k" in files[k]:
            curl(files[k]["2k"]["jpg"]["url"], os.path.join(DST, "tex", f"{t}_{name}.jpg"))
    print("tex", t, flush=True)
print("done")
