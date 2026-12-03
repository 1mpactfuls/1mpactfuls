#!/usr/bin/env bash
# Rebuild Draft Duel's Blender assets and stage them next to the game (git-ignored there).
# Usage: build_assets.sh [--skip-arenas]   (arenas take ~2 min each at 2048px on 4 CPUs)
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); GAME="$D/../../../draft-duel"; OUT=/tmp/blender-projects/draft-duel
blender -b --factory-startup --python "$D/fighter_parts.py" 2>&1 | grep PARTS_OK
[ "${1:-}" = "--skip-arenas" ] || blender -b --factory-startup --python "$D/arenas.py" -- 2048 40 2>&1 | grep ARENA_OK
python3 - "$OUT/fighter_parts.glb" "$GAME/fighters.js" <<'P'
import base64, sys
open(sys.argv[2], "w").write('export default"' + base64.b64encode(open(sys.argv[1], "rb").read()).decode() + '"\n')
P
cp "$OUT"/arena_*.jpg "$GAME"/
ls -la "$GAME"/fighters.js "$GAME"/arena_*.jpg
