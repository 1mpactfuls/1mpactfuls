#!/bin/bash
# Rebuild the arena from scratch. Output: /tmp/blender-projects/showdown/env/arena/arena.blend (checkpoints arena_v01..v05)
set -e
cd "$(dirname "$0")"
python3 fetch_arena_assets.py
for s in build_01_ground build_02_buildings build_03_props build_04_destructible build_05_lighting; do
  [ -f $s.py ] && blender -b --factory-startup -t 2 --python $s.py
done
