#!/usr/bin/env bash
# Start Blender (GUI build) on a private virtual display so the MCP add-on's timers run.
# --online-mode: the add-on refuses to start its local socket without Blender's online-access flag.
# The add-on bridge auto-starts on 127.0.0.1:9876 (see configure_prefs.py).
set -euo pipefail
LOG=${BLMCP_LOG:-/tmp/blender-mcp.log}
listening(){ lsof -nP -iTCP:9876 -sTCP:LISTEN 2>/dev/null | grep -q '127.0.0.1:9876'; }
if listening; then echo "already listening on 127.0.0.1:9876"; exit 0; fi
# -nolisten tcp: the X display itself is not reachable over the network.
nohup xvfb-run -a -s "-screen 0 1600x1000x24 -nolisten tcp" env -u WAYLAND_DISPLAY XDG_RUNTIME_DIR=/tmp blender --gpu-backend opengl --online-mode "$@" >"$LOG" 2>&1 &
for i in $(seq 1 60); do
  if listening; then echo "Blender MCP bridge listening on 127.0.0.1:9876 (log: $LOG)"; exit 0; fi
  sleep 1
done
echo "bridge did not start; see $LOG" >&2; tail -20 "$LOG" >&2; exit 1
