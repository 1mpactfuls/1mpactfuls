#!/usr/bin/env bash
# Reproducible install of Blender + the OFFICIAL Blender Lab MCP add-on and server.
# Free sources only: download.blender.org and projects.blender.org. Idempotent.
set -euo pipefail
BLENDER_VER=5.3.0
BLENDER_SHA256=dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05
BLMCP_COMMIT=dbbf836ad4b1025f14a2b3b504c43903f39e0b04   # lab/blender_mcp: add-on 1.0.0, server 1.0.2
HERE=$(cd "$(dirname "$0")" && pwd)

if ! /opt/blender/blender --version 2>/dev/null | grep -q "Blender $BLENDER_VER"; then
  echo "== Blender $BLENDER_VER"
  tmp=$(mktemp -d)
  curl -sSfL -o "$tmp/b.tar.xz" "https://download.blender.org/release/Blender${BLENDER_VER%.*}/blender-$BLENDER_VER-linux-x64.tar.xz"
  echo "$BLENDER_SHA256  $tmp/b.tar.xz" | sha256sum -c -
  rm -rf /opt/blender && mkdir -p /opt/blender && tar -xJf "$tmp/b.tar.xz" -C /opt/blender --strip-components=1 && rm -rf "$tmp"
fi
ln -sf /opt/blender/blender /usr/local/bin/blender

echo "== official Blender Lab MCP @ $BLMCP_COMMIT"
mkdir -p /opt/blmcp
if [ "$(git -C /opt/blmcp/src rev-parse HEAD 2>/dev/null)" != "$BLMCP_COMMIT" ]; then
  rm -rf /opt/blmcp/src && git init -q /opt/blmcp/src
  git -C /opt/blmcp/src fetch -q --depth 1 https://projects.blender.org/lab/blender_mcp.git "$BLMCP_COMMIT"
  git -C /opt/blmcp/src checkout -q FETCH_HEAD
fi
blender --background --factory-startup --command extension build \
  --source-dir /opt/blmcp/src/addon/blender_mcp_addon --output-dir /opt/blmcp >/dev/null
blender --background --command extension install-file -r user_default -e /opt/blmcp/mcp-1.0.0.zip >/dev/null
[ -x /opt/blmcp/venv/bin/python ] || uv venv -q /opt/blmcp/venv --python 3.12
VIRTUAL_ENV=/opt/blmcp/venv uv pip install -q /opt/blmcp/src/mcp
blender --background --python "$HERE/configure_prefs.py" 2>&1 | grep BLMCP-PREFS
/opt/blmcp/venv/bin/python -c "import importlib.metadata as m; print('server blender-mcp', m.version('blender-mcp'), '| mcp sdk', m.version('mcp'))"
echo "Installed. Start Blender with: $HERE/start-blender.sh"
