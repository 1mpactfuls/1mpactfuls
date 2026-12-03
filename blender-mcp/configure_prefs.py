"""Run with: blender --background --python configure_prefs.py
Enables the official Blender Lab MCP extension and pins its bridge to 127.0.0.1:9876."""
import bpy, addon_utils
PKG = "bl_ext.user_default.mcp"
addon_utils.enable(PKG, default_set=True, persistent=True)
p = bpy.context.preferences.addons[PKG].preferences
p.host = "127.0.0.1"   # never "localhost"/"0.0.0.0": loopback IPv4 only
p.port = 9876
p.use_autostart = True
bpy.context.preferences.use_preferences_save = True
bpy.ops.wm.save_userpref()
print("BLMCP-PREFS", p.host, p.port, p.use_autostart)
