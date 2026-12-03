# SUPERPOWER SHOWDOWN — production plan

A ~40-second cinematic city fight: 2 heroes vs 2 villains, built and rendered in Blender 5.3.0 through the
official Blender MCP add-on on a 4-core CPU container (15 GB RAM, no GPU).

## Cast (original characters)

The cast is original. Each one is built around a classic superpower archetype and is not a copy of an
existing Marvel character, name or costume. Each one has a different body, silhouette, colour script,
way of moving and power effect.

| Character | Side | Body / look | Fighting style | Signature effects |
|---|---|---|---|---|
| **ARC SENTINEL** | hero | Athletic male; segmented gunmetal armour with cyan light seams; faceted visor helmet | Aerial and precise: hovers, strafes, fires from range, clean economical strikes | Palm thrusters, cyan beam lances, heat shimmer, landing crater |
| **TEMPEST** | hero | Lean female; storm-grey coat with a cloth-simulated hem, braided hair, face visible | Acrobatic close range with a short staff: spins, vaults, sliding kicks | Branching lightning, electric arcs on the staff, rain, flash-lit frames |
| **MAGMAW** | villain | Huge brute (scaled male base); cracked basalt plates over glowing magma; no visible mouth | Slow, heavy, momentum-driven: charges, ground pounds, throws a car | Fire, smoke, molten cracks, shockwaves, rigid-body debris |
| **VESPER** | villain | Tall female sorcerer; hooded layered cloak (cloth sim); gold and violet | Floats, barely moves, redirects attacks: portals, shields, then a big release | Geometric gold sigils, portal rings, violet shockwave spheres |

## Environment

A modern downtown intersection at dusk after rain:

- **Street:** wet asphalt with puddle reflections; Poly Haven scanned asphalt, damaged road, pavement and concrete (CC0).
- **Buildings:** procedural towers with glass and concrete facades, lit windows and storefronts.
- **Props:** street lights, traffic signals, cars, a bus stop and barriers.
- **Sky and light:** the dusk HDRI `the_sky_is_on_fire` (CC0) for sky and reflections, a low sun and practical street lights.
- **Atmosphere:** depth fog/haze and rain streaks.
- **Destruction:** pre-fractured road slabs and car parts on rigid-body simulation.

## Shot list (24 fps, ~41 s, ≈980 frames)

| # | Shot | Camera | Length |
|---|---|---|---|
| 1 | Establishing: drone glide down the avenue at dusk, traffic lights blinking | 24 mm crane/dolly | 4.0 s |
| 2 | Arc Sentinel descends on thrusters and lands; the road cracks under him | low 35 mm push-in | 3.0 s |
| 3 | A lightning strike reveals Tempest on a rooftop ledge, coat whipping | 85 mm, then whip-pan | 3.0 s |
| 4 | Magmaw walks out of smoke and kicks a burning car aside | low 24 mm with handheld shake | 3.0 s |
| 5 | A portal ring opens; Vesper floats through it as sigils orbit her | slow 50 mm orbit | 3.0 s |
| 6 | Standoff: four-shot across the intersection | wide 28 mm | 2.0 s |
| 7 | First clash: Magmaw charges, Arc Sentinel meets him; impact shockwave and dust | tracking 35 mm, speed ramp | 3.0 s |
| 8 | Tempest's lightning chain hits Vesper's sigil shield | 50 mm over the shoulder | 3.0 s |
| 9 | Magmaw's ground pound throws up slabs and flips a car (physics) | wide low angle | 3.0 s |
| 10 | Vesper portals Arc's beam back; Tempest vaults through the debris | 35 mm orbit | 3.0 s |
| 11 | Power clash: cyan beam plus lightning against fire plus violet; a light sphere at the centre | wide, then slow push | 4.0 s |
| 12 | Finisher: combined strike; a slow-motion shockwave ring sends both villains flying | 24 mm, speed ramp | 3.0 s |
| 13 | Final shot: the heroes in the settling smoke; crane up to reveal the street | 24 mm crane | 4.0 s |

## Pipeline

1. **Assets** (`fetch_assets.sh`): Blender Human Base Meshes v1.4.1 (CC0) and Poly Haven HDRIs and 2K PBR textures (CC0). Not stored in git.
2. **Build scripts** in this folder, run in the live Blender through MCP. Each one is re-runnable and creates its own collection:
   - `lib.py`: shared materials (PBR loader, armour, emissive, skin, cloth, glass) and helpers.
   - `build_env.py` → `ENV`: street, buildings, props, fracture pieces.
   - `build_characters.py` → `CHARACTERS/<name>`: body from the base mesh, armour and costume, Rigify-style armature, skinning.
   - `animate.py`: a pose library for each character plus keyframed fight choreography, with anticipation, overshoot and follow-through. Root motion is driven by velocity curves so weight reads.
   - `build_vfx.py` → `VFX`: beams, lightning (procedural branching curves), fire and smoke, sigils, shockwaves, debris and dust particles.
   - `build_lights.py` → `LIGHTS`, and `build_cameras.py` → `CAMERAS`, with timeline markers bound to cameras for the cuts.
3. **Preview → check → fix loop:** Eevee 640×360 stills at each shot's key frames, checked by eye and fixed before any final render.
4. **Final render** in background `blender -b` batches (≤ 2 h each, resumable with no overwrite and placeholders), then encoded to MP4.

## Render budget (measured 2026-12-03 on this container)

| Test (1280×720, human base mesh + PBR asphalt + HDRI + volume fog) | Time per frame |
|---|---|
| Cycles CPU, 64 spp adaptive + OIDN | 100 s |
| Eevee (llvmpipe software GL), 32 samples, raytracing on | 72 s |

980 frames × 100 s ≈ 27 h in Cycles, which is not practical in one session. The plan:

- **Final animation:** Eevee at 1280×720. Haze comes from the mist pass in the compositor, plus small local volumes only where smoke and fire need them. Target is ≤ 20 s/frame, measured on the real scene before committing.
- **Hero stills:** Cycles at 1920×1080 for 4–6 key frames (posters).
- If the real scene runs slower than the target, cut the resolution before cutting scene detail, and say so.

## Honest limits

- AAA studios use scanned actors, motion capture and GPU farms. Here everything is modelled, rigged and keyframed by script on a CPU, so this is a high-effort cinematic, not a GTA VI equivalent.
- **Faces:** Tempest's face is visible, with eye, brow and jaw shape keys for expressions. The other three are masked, hooded or rock-faced, which is in character and avoids uncanny keyframed faces.
- **Cloth:** Tempest's coat and Vesper's cloak use Blender cloth simulation if the test bakes in reasonable time; otherwise they use keyframed secondary motion.
- **Fire and smoke:** rendered as shader volumes and particles, not a full fluid simulation. A Mantaflow test decides whether one hero shot gets real smoke.

## Storage

- **Git:** these scripts and this plan only.
- **Project files and renders:** `.blend`, renders and video in `/tmp/blender-projects/showdown/`, which is temporary. They are delivered through the Claude app; the final `.blend` has its textures packed so it opens anywhere.
