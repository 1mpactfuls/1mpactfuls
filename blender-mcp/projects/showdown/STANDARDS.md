# SUPERPOWER SHOWDOWN — team standards (owned by the lead; agents propose changes in their STATUS.md)

## Team and ownership

Each agent writes only inside the directories it owns.

| Agent | Repo directory (scripts, docs) | Output directory (binaries, never in git) |
|---|---|---|
| Lead | `PLAN.md`, `STANDARDS.md`, `lib.py`, `fetch_assets.sh`, `integrate/` | `/tmp/blender-projects/showdown/integrate/` |
| A1 Character | `characters/` | `/tmp/blender-projects/showdown/characters/` |
| A2 Environment | `env/` | `/tmp/blender-projects/showdown/env/` |
| A3 Animation + VFX | `anim/`, `vfx/` | `/tmp/blender-projects/showdown/anim/`, `/tmp/blender-projects/showdown/vfx/` |
| A4 Cinematics + QA | `cinema/`, `qa/` | `/tmp/blender-projects/showdown/renders/`, `/tmp/blender-projects/showdown/qa/` |

- Repo root for scripts: `/home/user/1mpactfuls/blender-mcp/projects/showdown/`. "Repo directory" paths are relative to it.
- **Read-only for everyone:**
  - `lib.py` (the lead changes it; ask in your STATUS.md);
  - `/home/user/1mpactfuls/draft-duel/*` (the game);
  - `/tmp/blender-projects/showdown/assets/` (shared CC0 assets);
  - other agents' directories.
- **Git:** agents never commit, push or switch branches. The lead integrates and commits.
- **Binaries** (`.blend`, `.png`, `.jpg`, `.exr`, `.mp4`, `.glb`, `.fbx`) are never written inside the repo.

## Blender use and CPU budget (4 cores, 15 GB RAM)

- **The MCP Blender instance belongs to the lead.** Agents never call `mcp__blender__*` tools.
  Agents run Blender headless: `blender -b [file.blend] --factory-startup --python script.py -- args`.
- **Building or saving scenes** (light work): add `-t 1` (one thread).
- **Anything that renders** (other than a ≤ 320 px thumbnail) must hold the shared render lock, and so only one render runs at a time:
  `flock /tmp/blender-projects/showdown/locks/render.lock blender -b ... -t 3 ...`
  Eevee needs a display: `flock ... xvfb-run -a -s "-nolisten tcp" blender -b ... --gpu-backend opengl ...`
- **Render sizes:**
  - Previews: 640×360 or smaller, Eevee.
  - Approval turnarounds: 1280×720 Eevee.
  - Anything bigger or longer than 60 frames needs the lead's approval.
- **Memory:** keep one Blender process per agent at a time. No fluid or cloth bakes above ~2 GB RAM.

## Shared assets (CC0, already downloaded — do not re-download or duplicate)

All paths below are under `/tmp/blender-projects/showdown/assets/`.

- Human Base Meshes v1.4.1: `hb/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend`. Collections include:
  - `Body Male - Realistic`, `Body Female - Realistic`, `Body Male - Stylized`, `Body Female - Stylized`;
  - `Head (Animation) - Realistic`.
  - The realistic bodies are A-pose, about 1.8 m tall, have a multires modifier and separate eye meshes.
- HDRIs: `hdri/the_sky_is_on_fire_2k.hdr` (dusk city) and `hdri/shanghai_bund_2k.hdr` (night city).
- PBR texture sets (2K jpg) in `tex/<set>_{Diffuse,Rough,nor_gl,Displacement,AO[,Metal]}.jpg`. Sets:
  asphalt_02, road_damaged, concrete_pavement, metal_plate, brick_wall_001, concrete_floor_worn_001, painted_metal_shutter.
- If you need more CC0 assets, add them only from Poly Haven / blender.org with curl, into `assets/` subfolders named after
  your agent (e.g. `assets/tex/`, `assets/a1/`). Record what and why in your STATUS.md.
  For Poly Haven, send a User-Agent: `curl -A "Mozilla/5.0 blender-asset-fetch"`.

## World and scale conventions

- Units are metres, Z up. Characters face −Y in their rest pose. Rest pose is the base mesh's A-pose.
- **Arena:**
  - the intersection centre is (0,0,0) and the road surface is z = 0;
  - the avenue runs along ±Y and the cross street along ±X;
  - sidewalks are at z = 0.15 for |x| or |y| from 8 to 12.5.
- Frame rate is 24 fps. Colour management is AgX. The working engine is Eevee; Cycles is for hero stills.

## Naming

- **Character slug:** the game roster name in lowercase snake_case, ASCII only. Examples: `captain_america`, `thanos`, `spider_man`, `doctor_doom`.
- **Character file:** `/tmp/blender-projects/showdown/characters/<slug>/<slug>.blend`. It contains:
  - collection `CH_<slug>`;
  - armature `RIG_<slug>`;
  - meshes `GEO_<slug>_<part>`;
  - materials `M_<slug>_<name>`.
  - Shared materials are `M_<name>`; a library is maintained by A1.
- **Standard skeleton** (every humanoid rig uses these deform-bone names, so animations retarget by name):
  `root, hips, spine, spine1, chest, neck, head, jaw, eye.L/R`, then for each side `.L` and `.R`:
  - arm: `shoulder, upperarm, forearm, hand`;
  - fingers: `thumb1-3, index1-3, middle1-3, ring1-3, pinky1-3`;
  - leg: `thigh, shin, foot, toe`.
  - Optional extras use a prefix: `x_<name>` (capes, tails, wings, hair, props: `x_prop.R`).
  - Non-humanoid or giant characters keep this core and add `x_` bones.
- **Animation actions:** `A_<style>_<move>` for shared moves (e.g. `A_brawler_punch_heavy`) and `A_<slug>_<move>` for signature moves.
  They live in `/tmp/blender-projects/showdown/anim/`.
- **VFX:**
  - geometry-node groups `GN_VFX_<system>`, materials `M_VFX_<system>`, collections `VFX_<system>`;
  - the library file is `/tmp/blender-projects/showdown/vfx/vfx_library.blend`;
  - each character's preset is `vfx/presets/<slug>.json`.
- **Environment:** `/tmp/blender-projects/showdown/env/city.blend` with collections `ENV` and `LIGHTS`.
- **Cameras:** collection `CAMERAS`, cameras `CAM_<shot#>_<name>`, with timeline markers bound to the cameras.

## Character design policy (important)

- Roster names, stats and power descriptions come from the game's own data (`draft-duel/game.html`). Never invent roster facts.
  When information is missing, record it as `"unknown"` / `null`.
- **Every 3D design is ORIGINAL.**
  - Each roster slot gets its own silhouette, costume, colours and signature effects, derived from that slot's
    power system, role, body type and fighting style as described in the game data.
  - Do not reproduce Marvel/Disney costumes, logos, chest emblems, insignia, masks, faces or likenesses.
  - The game already works this way: its 2D and 3D art is original, themed per character.
- **No recolours.** Two characters may share a base body and skeleton, but each must have a distinct silhouette
  (proportions, head shape or headgear, costume layers, props) that reads in a black-fill silhouette test.

## Quality bar (A4 maintains the detailed version in `qa/QUALITY_BAR.md`)

- **Character approval turnaround:** front, ¾, side and back views plus one action pose, rendered in Eevee at 1280×720, both on a neutral grey studio background and lit by the city HDRI.
- **PBR checks:**
  - no pure black or pure white albedo;
  - metals are metallic 1 with roughness from a texture or noise, never flat;
  - skin uses subsurface.
- **Mesh checks:** no visible interpenetration at rest or in key poses; no stretched UVs on visible textured areas; normals face outward.
- **Budget:** a hero character's render mesh stays at or under 250k triangles.

## Communication

- Each agent keeps `<own dir>/STATUS.md` up to date with:
  - Done, In progress, Next;
  - Blockers and requests to other agents (name the agent);
  - files produced, each with its full path.
- The lead reads these files and relays requests between agents. Agents may read other agents' STATUS.md files but never edit them.
