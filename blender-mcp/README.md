# Blender MCP in Claude Code cloud sessions

Blender 5.3.0 controlled by Claude Code through the **official Blender Lab MCP** server and add-on.
Everything here is free: Blender from download.blender.org, the MCP server and add-on from projects.blender.org.

```
Claude Code ─ MCP over stdio ─> blender-mcp 1.0.2 (/opt/blmcp/venv) ─ TCP 127.0.0.1:9876 ─> MCP add-on 1.0.0 in Blender 5.3.0 (Xvfb)
```

## What was verified (2026-12-03, this container)

| Check | Result |
|---|---|
| Add-on and server come from one repo, `lab/blender_mcp` @ `dbbf836`, GPL-3.0-or-later | yes |
| Add-on needs Blender ≥ 5.1.0; it installs and runs on 5.3.0 | yes |
| Protocol: server ↔ add-on JSON over TCP, null-terminated; MCP protocol `2025-11-25`, MCP SDK 1.30.0 | yes |
| Bridge listens on `127.0.0.1:9876` only; refused on the container IP and on `::1` | yes |
| Claude Code (`claude -p`) loads `.mcp.json` and calls the Blender tools | yes |
| Objects, bmesh edits, modifiers, materials, 3-point lights, camera, keyframes | yes |
| Save `.blend`, export `.glb` and `.fbx`, re-import each in a separate Blender | yes |
| Cycles CPU, 960×540, 64 samples + denoise | 9.3 s |
| Eevee (software OpenGL, llvmpipe), 960×540, 32 samples | 19.8 s first run (shader compile), 6.8 s after |
| Window screenshot, viewport render, thumbnail render tools | yes |

Run `tests/smoke_test.sh` to repeat all of this (about 30 s).

## Use

```bash
blender-mcp/install.sh          # first time in a fresh container (≈1 min); skips steps already done
blender-mcp/start-blender.sh    # starts Blender on a private virtual display; bridge on 127.0.0.1:9876
blender-mcp/tests/smoke_test.sh # end-to-end check
```

`.mcp.json` (repo root) registers the server as `blender`; `.claude/settings.json` pre-approves it.
Claude Code reads MCP config at session start, so a session that starts before Blender is installed
needs Blender started (and, if the tools are missing, a new session).

## Rules for the agent writing Blender code

Code runs from a timer on Blender's main thread, without a window context:

- `bpy.context.object` / `active_object` do not exist. Use `bpy.context.view_layer.objects.active` or keep references.
- Operators that need a window (glTF/FBX export, `modifier_apply`, …) need an override:
  ```python
  win = bpy.context.window_manager.windows[0]
  area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
  with bpy.context.temp_override(window=win, screen=win.screen, area=area, active_object=obj, object=obj, selected_objects=objs):
      bpy.ops.export_scene.gltf(filepath=..., export_format="GLB", export_lights=True, export_cameras=True)
  ```
- glTF cannot carry area lights (only point/spot/sun). Blender's glTF importer puts extra actions on the NLA; they are still in the file.
- Prefer data-API calls (`mesh.shade_smooth()`, `bmesh`) over `bpy.ops`.
- `render_viewport_to_path` / `render_thumbnail_to_path` write into Blender's temp folder; the returned `filepath` is the real location.
- Long renders block Blender; the server times out after 300 s per call. Render animations frame by frame or in short batches.

## Storage

- **GitHub:** scripts only. A project is a Python build script that recreates the `.blend` and its exports.
  `.gitignore` here blocks `.blend`, `.glb`, `.fbx` and renders.
- **Binary outputs:** written to `/tmp/blender-projects/` (temporary) and delivered to the phone through the Claude app.
  The container is deleted after inactivity, so anything not delivered or re-buildable from a script is lost.
- **Installation:** `env-setup.sh` is the setup script for a cloud environment, so new sessions start with Blender installed.

## Security

- Both the add-on and `execute_blender_code` run arbitrary Python inside Blender; that is how this MCP works.
- The bridge has no authentication, so it is bound to `127.0.0.1` only (`configure_prefs.py`), never `localhost`/`0.0.0.0`.
- Xvfb runs with `-nolisten tcp`. Nothing is tunnelled or forwarded; cloud sessions accept no inbound connections.
- `--online-mode` is passed at launch only because the add-on refuses to open even its local socket without it.
- The third-party `mcp-for-blender` is deliberately not installed. Its PyPI name `blender-mcp` collides with the
  official server's package name, so the official server is installed from source, never via `uvx blender-mcp`.

## Limits

- 4 CPU cores, 15 GB RAM, no GPU: Cycles runs on CPU, Eevee on software OpenGL. Fine for previews and small scenes; heavy scenes are slow.
- No display you can open: you see renders and screenshots sent by Claude, not the live Blender UI.
- Containers are temporary. Without the environment setup script, re-run `install.sh` each session.
- GitHub Codespaces (not used here): free personal quota is about 120 core-hours and 15 GB storage per month, no GPU,
  idle stop after about 30 minutes, ports private unless made public. Check GitHub billing settings for current numbers.

## Projects

`projects/draft-duel/` builds the Draft Duel game's 3D assets from scripts (no binaries in git):

- `fighter_parts.py` — original armored-fighter kit (torso, pelvis, 3 helmets, limbs, shield/hammer/blade props), Draco `.glb`. `--preview` renders a Cycles preview.
- `arenas.py` — 360° Cycles panoramas (cosmic, city, temple, lab, inferno) used as backdrop and reflections in the game's cutscene.
- `build_assets.sh` — runs both and stages `fighters.js` + `arena_*.jpg` beside the game (git-ignored; published as artifact files).
