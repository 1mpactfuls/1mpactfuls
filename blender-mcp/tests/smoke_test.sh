#!/usr/bin/env bash
# End-to-end test: official MCP server (stdio) -> add-on bridge (127.0.0.1:9876) -> Blender.
set -uo pipefail
D=$(cd "$(dirname "$0")" && pwd); PY=/opt/blmcp/venv/bin/python; C="$D/../mcp_client.py"; fail=0
call(){ "$PY" "$C" call "$@" 2>/dev/null; }
code(){ "$PY" -c 'import json,sys;print(json.dumps({"code":open(sys.argv[1]).read()}))' "$1"; }
check(){ if echo "$2" | grep -q "$3"; then echo "PASS $1"; else echo "FAIL $1"; echo "$2" | tail -5; fail=1; fi; }
check "bridge bound to 127.0.0.1:9876 only" "$(lsof -nP -iTCP:9876 -sTCP:LISTEN)" "127.0.0.1:9876"
check "MCP tools listed" "$("$PY" "$C" list 2>/dev/null)" "execute_blender_code"
check "scene: objects, mesh edit, materials, lights, camera, animation, save/export" "$(call execute_blender_code "$(code "$D/scene.py")")" '"status": "ok"'
R=$(call execute_blender_code "$(code "$D/render_cycles.py")"); check "Cycles CPU render" "$R" "CYCLES_OK"; echo "$R" | grep -o 'CYCLES_OK[^\\]*'
R=$(call execute_blender_code "$(code "$D/render_eevee.py")"); check "Eevee render" "$R" "EEVEE_OK"; echo "$R" | grep -o 'GPU[^\\]*\|EEVEE_OK[^\\]*'
check "window screenshot tool" "$(call get_screenshot_of_window_as_image '{}')" "image content"
V=$(blender -b --factory-startup --python "$D/verify_exports.py" 2>&1 | grep VERIFY); echo "$V"
check ".blend reopens" "$V" "VERIFY .blend objects 7"
check ".glb re-imports with lights and camera" "$V" "VERIFY .glb objects 7"
check ".fbx re-imports" "$V" "VERIFY .fbx objects 7"
exit $fail
