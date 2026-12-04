#!/bin/bash
# Rebuild Captain America end to end. Usage: ./build_all.sh [from_stage]
D=$(dirname "$(readlink -f "$0")"); cd /tmp
for s in 01_body 02_head 03_suit 04_materials 05_rig 06_shapekeys 07_final; do
  [ -f "$D/build_$s.py" ] || continue
  blender -b --factory-startup -t 2 --python "$D/build_$s.py" || exit 1
done
