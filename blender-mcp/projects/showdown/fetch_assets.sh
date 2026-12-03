#!/usr/bin/env bash
# Download the free CC0 assets SUPERPOWER SHOWDOWN builds on (not stored in git).
#   Blender Human Base Meshes bundle (CC0, blender.org) and Poly Haven HDRIs/textures (CC0).
set -euo pipefail
A=${SHOWDOWN_ASSETS:-/tmp/blender-projects/showdown/assets}; UA="Mozilla/5.0 (X11; Linux x86_64) blender-asset-fetch"
mkdir -p "$A"/{hb,hdri,tex}; cd "$A"
if [ ! -f hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend ]; then
  curl -sfL -o hb.zip https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
  echo "811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515  hb.zip" | sha256sum -c -
  (cd hb && unzip -oq ../hb.zip) && rm hb.zip
fi
api(){ curl -sfA "$UA" "https://api.polyhaven.com/files/$1"; }
for h in the_sky_is_on_fire shanghai_bund; do
  [ -f hdri/${h}_2k.hdr ] || curl -sfA "$UA" -o hdri/${h}_2k.hdr "$(api $h | python3 -c "import json,sys;print(json.load(sys.stdin)['hdri']['2k']['hdr']['url'])")"
done
for t in asphalt_02 road_damaged concrete_pavement metal_plate brick_wall_001 concrete_floor_worn_001 painted_metal_shutter; do
  api $t | python3 -c "
import json,sys
d=json.load(sys.stdin)
for m in ['Diffuse','nor_gl','Rough','Displacement','AO','Metal']:
    if m in d: print(m, d[m]['2k']['jpg']['url'])" | while read m u; do
    f=tex/${t}_${m}.jpg; [ -f "$f" ] || curl -sfA "$UA" -o "$f" "$u"; done
done
du -sh "$A"/*
