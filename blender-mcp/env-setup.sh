# Cloud-environment setup script: installs Blender 5.3.0 + official Blender Lab MCP (pinned).
set -e
V=5.3.0; SHA=dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05
C=dbbf836ad4b1025f14a2b3b504c43903f39e0b04
U=https://download.blender.org/release/Blender5.3/blender-$V-linux-x64.tar.xz
curl -sSfL -o /tmp/b.tar.xz "$U" && echo "$SHA  /tmp/b.tar.xz" | sha256sum -c -
rm -rf /opt/blender && mkdir -p /opt/blender
tar -xJf /tmp/b.tar.xz -C /opt/blender --strip-components=1 && rm /tmp/b.tar.xz
ln -sf /opt/blender/blender /usr/local/bin/blender
rm -rf /opt/blmcp && mkdir -p /opt/blmcp && git init -q /opt/blmcp/src
git -C /opt/blmcp/src fetch -q --depth 1 https://projects.blender.org/lab/blender_mcp.git $C
git -C /opt/blmcp/src checkout -q FETCH_HEAD
A=/opt/blmcp/src/addon/blender_mcp_addon
blender -b --factory-startup --command extension build --source-dir $A --output-dir /opt/blmcp
blender -b --command extension install-file -r user_default -e /opt/blmcp/mcp-1.0.0.zip
P="import bpy,addon_utils;k='bl_ext.user_default.mcp';addon_utils.enable(k,default_set=True,persistent=True)"
P="$P;p=bpy.context.preferences.addons[k].preferences;p.host='127.0.0.1';p.port=9876"
P="$P;p.use_autostart=True;bpy.ops.wm.save_userpref()"
blender -b --python-expr "$P"
uv venv -q /opt/blmcp/venv --python 3.12
VIRTUAL_ENV=/opt/blmcp/venv uv pip install -q /opt/blmcp/src/mcp
