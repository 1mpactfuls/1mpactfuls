# SUPERPOWER SHOWDOWN: quality bar (owner: A4 Cinematics + QA)

This is the measurable standard that every one of the 223 roster characters, the city environment and the VFX
must meet before they are "approved for roster". It expands the short quality bar in `../STANDARDS.md`.
Where the two disagree, `STANDARDS.md` wins and A4 updates this file.

Automated tools (all headless, never save the file they inspect):

| Tool | What it checks | Output |
|---|---|---|
| `qa/check_character.py <blend> <slug>` | naming, skeleton, budgets, PBR values, textures, mesh hygiene, transforms, texel density | JSON in `/tmp/blender-projects/showdown/qa/<slug>/check.json`, exit code 0 = no S1/S2 |
| `qa/turnaround.py <blend> <slug>` | front, ¾, side, back + action pose, in grey studio and city HDRI; black-on-white silhouettes; silhouette overlap against every other checked character | PNGs and `contact_sheet.png` in `/tmp/blender-projects/showdown/qa/<slug>/` |
| `qa/check_env.py <blend>` | object/tri counts, heavy objects, missing images, lights, naming, render settings | JSON in `/tmp/blender-projects/showdown/qa/env/` |

Severities used everywhere below are defined in section 10 (S1 blocker, S2 major, S3 minor, S4 note).

---

## 1. Approval workflow

1. A1 saves `/tmp/blender-projects/showdown/characters/<slug>/<slug>.blend` and lists it in `characters/STATUS.md`.
2. A4 runs `check_character.py`. Any S1 means the turnaround is not rendered; the file goes back to A1.
3. A4 runs `turnaround.py` (holds the render lock; about 6 to 9 minutes per character at 1280×720).
4. A4 looks at every image in the contact sheet and logs a dated entry in `qa/REVIEW_LOG.md`
   (severity, owner, suggested fix).
5. Deformation poses (section 6) and the VFX readability check (section 7) are reviewed once animation and VFX exist for that slot.
6. Status becomes **APPROVED FOR ROSTER** only when section 11 is met. The approval is a log entry with the file's
   modification time, so any later change to the file voids it.

---

## 2. Character turnaround spec

| Item | Value |
|---|---|
| Engine | Eevee (5.3), 1280×720, 32 samples, raytracing on, AgX, look "AgX - Base Contrast", exposure 0 |
| Views | **front** (camera on −Y looking +Y; the character faces −Y), **¾** (camera 45° between front and the character's left, +X), **side** (camera on +X, the character's left profile), **back** (camera on +Y) and **action** (¾ view of an action pose) |
| Lens | 85 mm, camera at chest height (0.55 × character height); framing puts the full body in 85% of frame height |
| Grey studio | world colour linear 0.18 grey (strength 1), grey floor (albedo 0.18, roughness 0.6), 3-point lights: key 45° left-front 1000 W area 2 m, fill right 300 W, rim behind 800 W |
| City HDRI | `the_sky_is_on_fire_2k.hdr` (strength 1, rotation 200°), wet-asphalt floor disc, no extra lights |
| Action pose | first keyed frame of an `A_<slug>_*` or `A_<style>_*` action with the highest pose extent if one is assigned to the rig; otherwise a scripted "fighting stance" on the standard bones (guard arms, lunge, torso twist) |
| Silhouette | Workbench, flat, character black on pure white, same 5 cameras, 640×360 |
| Contact sheet | 3 rows: studio (5 views), HDRI (5 views), silhouette (5 views); every tile is labelled; header shows slug, tri count, file date and check summary |

What to look for in a turnaround (each of these is a review question with a yes/no answer):

- The character reads from every angle: the back is designed (not an empty mirror of the front), and the side profile is not paper-thin.
- No floating parts, no gaps at seams (neck, wrists, boots), no clipping in the A-pose.
- Materials separate clearly in the grey studio (at least 3 distinct value groups: dark, mid, light), and hold up under the warm city HDRI (no colour turns to mush).
- Emissive parts make sense with the costume and don't clip to flat white in either lighting.
- It is an **original** design: no Marvel/Disney costume, emblem, logo, mask, face or likeness (STANDARDS, "Character design policy"). A copy is an S1.

---

## 3. Silhouette test (black fill on white)

The roster holds 223 characters, many of them sharing base bodies, so silhouettes must be told apart.

| Metric | How it is measured (turnaround.py) | Pass |
|---|---|---|
| Readability | the front and action silhouettes are recognisable at 64 px tall (review by eye: the thumbnail row on the contact sheet) | key features (headgear, cape, weapon, bulk) visible |
| Distinctness | **IoU** of the height-normalised front and side masks against every other character already checked (`/tmp/blender-projects/showdown/qa/silhouettes/`) | max IoU < **0.90** (S2 if ≥ 0.90, i.e. a recolour), with a warning (S3) at ≥ 0.85 |
| Negative space | in the action pose, the arms and legs separate from the torso: the mask contains at least one enclosed or open gap between limb and body | yes (S3 if no) |
| Mass | silhouette fill = mask area / bounding box area, front view | between 0.25 and 0.75; outside that, check for a thin "stick" or a "block" design (S4 note) |

---

## 4. PBR value ranges

Values are the linear values in the Principled BSDF (what Blender stores). sRGB equivalents are given for painters.

| Channel | Pass range | Notes and severities |
|---|---|---|
| Albedo, non-metal | linear **0.02 – 0.85** (sRGB ≈ 40–240) per channel max | pure black (max < 0.01) or pure white (min > 0.95) is S2 (STANDARDS). 0.01–0.02 or 0.85–0.95 is S3 |
| Albedo, charcoal / black fabric / rubber | ≥ 0.02 linear (sRGB ≥ 40) | "black" costume parts: use 0.02–0.05 and let roughness carry the read |
| Albedo, metal (metallic = 1) | linear **0.45 – 1.0** (F0 of real metals) | dark metal below 0.3 looks like plastic; S3 |
| Albedo, skin | linear 0.05 – 0.65 with a red > green > blue order | S3 outside |
| Metallic | **0 or 1** | constant values between 0.1 and 0.9 are S3 (allowed only via a mask texture, for dirt or paint edges) |
| Metal roughness | **linked** to a texture or noise (STANDARDS: never flat) | constant roughness on a metal is S2 |
| Roughness, any | 0.05 – 0.95 | below 0.05 is a mirror (S3 unless it is glass or a visor); a constant value on a non-metal larger than 10% of the surface is S4 |
| Skin | Subsurface Weight > 0, radius red > green > blue, scale 0.005 – 0.05 m | no SSS on skin is S2 (STANDARDS) |
| Emission | strength 1 – 30 for costume lights; colour never pure white | emission > 50 is S3 (blows out under AgX and bloom) |
| Normal maps | colour space Non-Color, through a Normal Map node, strength 0.3 – 1.5 | normal maps in sRGB are S2 |
| Roughness / metal / AO maps | Non-Color | sRGB is S2 |
| Albedo maps | sRGB | Non-Color is S3 |

Material count: ≤ 8 materials per character (S3 above 8, S2 above 12), because every material is a shader
that Eevee has to compile for every render job.

---

## 5. Geometry budgets, topology and texel density

### Triangles (evaluated render mesh, all modifiers at render level)

| Class | Render mesh | Hard cap (S2 above) |
|---|---|---|
| Hero prototype / cinematic cast | ≤ 250k | 300k |
| Roster standard humanoid | ≤ 150k | 250k |
| Giant / non-humanoid (`x_` bones, wings, tails) | ≤ 300k | 350k, with lead approval |
| Head (inside the body budget) | ≤ 30k | |
| Each hand | ≤ 8k | |
| Single prop | ≤ 20k | |
| City environment, full scene | ≤ 6M | 10M |
| Single environment object | ≤ 300k | 1M (S3 "heavy object", reported by check_env) |

### Topology and hygiene

| Check | Pass | Severity if failed |
|---|---|---|
| Non-manifold edges on deforming body meshes | 0 (open edges allowed only on cloth panels, hair cards and eyes, named `GEO_<slug>_cloth*/hair*/eye*`) | S2 |
| Inconsistent or inward normals (signed volume < 0 on a closed mesh) | none | S2 |
| Zero-area faces / loose vertices | 0 | S3 |
| Unapplied object scale on meshes and the armature | scale = (1,1,1) ± 0.001 | S2 on the armature or a skinned mesh, S3 on a rigid prop |
| Negative scale | none | S2 |
| N-gons with more than 4 sides on deforming meshes | ≤ 1% of faces | S3 |
| Rest pose height | humanoid: 1.5 – 2.3 m; giant: up to 4.0 m (stated in the character JSON) | S2 outside |
| Feet on the floor | lowest vertex z between −0.02 and +0.03 m | S3 |
| Facing | front is −Y (the head's nose/visor centroid at y < head-bone y) | S2 |

### Texel density

Measured as √(UV area × texture pixels ÷ world surface area), on each textured mesh with its largest image.

| Area | Target | Tolerance |
|---|---|---|
| Body, costume | 1024 px/m (2K map for about 2 m² of surface) | ±35% |
| Face, hands, hero props | 2048 px/m | ±35% |
| Environment hero surfaces (street, near facades) | 512 px/m | ±50% |
| Background buildings | ≥ 128 px/m | |

Ratio between parts of the same character: the highest density ÷ the lowest ≤ 3 (S3 if higher, except face and hands).
Stretched UVs: per-face UV-area ÷ world-area ratio relative to the mesh median outside 0.25 – 4 on more than 5% of
visible faces is S2 (STANDARDS: no stretched UVs). Procedural (non-UV) materials are exempt.

---

## 6. Deformation checks in extreme poses

A1 or A3 poses the standard bones; A4 renders a 640×360 ¾ view and a close-up of each joint.
Pose set (rotations in degrees, relative to the rest A-pose):

| # | Pose | Main bones |
|---|---|---|
| D1 | Arms up overhead | upperarm +150 abduction, shoulder +20 |
| D2 | Arms forward, hands together (punch extension) | upperarm 90 flexion, forearm 0 |
| D3 | Full elbow and knee bend | forearm 140, shin 140 |
| D4 | Deep squat | thigh 110 flexion, shin 130, foot 30 |
| D5 | High kick | thigh 100 flexion, other leg straight |
| D6 | Torso twist and side bend | spine, spine1, chest: 15 each twist, 10 each bend |
| D7 | Head turn and tilt | neck 30 + head 40 turn, 25 tilt |
| D8 | Fists | all finger bones 1-3 at 90, thumb 1-3 at 40 |
| D9 | Forearm twist | hand ±90 roll |
| D10 | Character's signature action pose | from the A3 library |

| Check | Pass | Severity |
|---|---|---|
| Volume at elbows and knees | no visible collapse ("candy wrapper" or a pinched crease that loses more than about 20% of the limb width) | S2 |
| Interpenetration | no costume layer pokes through another, no body through costume, in D1–D10 | S2 if visible in frame, S3 if only from a hidden angle |
| Edge stretch | evaluated edge length ÷ rest length between 0.5 and 1.8 for 99% of edges | S3, or S2 above 2.5 |
| Rigid parts | armour plates and props stay rigid (single-bone weights or child-of), no bending | S2 |
| Weight hygiene | every vertex of a skinned mesh has a weight sum > 0 on a deform bone; ≤ 4 influences | S1 if a vertex is left at the origin when posed, else S3 |

---

## 7. VFX readability check

Run on each `vfx/presets/<slug>.json` preview and in every shot where the effect appears.

| Check | Pass |
|---|---|
| Greyscale read | the effect is still readable as a shape in a 320×180 greyscale thumbnail (value contrast, not hue alone) |
| Character occlusion | the effect never covers more than 50% of the caster's or the target's silhouette for more than 6 consecutive frames (0.25 s) |
| Clipping | white-clipped pixels (all channels ≥ 250 in the 8-bit output) cover ≤ 3% of the frame, except for a flash of ≤ 2 frames |
| Colour identity | each character's effect hue sits at least 30° (HSV hue) away from the effects of the characters on the other side in the same shot: Arc Sentinel cyan, Tempest pale blue-white, Magmaw orange-red, Vesper gold and violet |
| Timing | anticipation ≥ 3 frames before a release, and impact frames hold ≥ 2 frames; dissipation ≥ 8 frames (no pops) |
| Source and target | the beginning (the hand, staff or portal) and the end (the impact point) of every beam or projectile are both visible in at least one frame of the shot |
| Lighting | an effect brighter than its surroundings lights them (an emissive mesh plus a point or area light, or Eevee raytraced emission), so the scene reacts |
| Cost | at most +30% render time per frame against the same shot without the effect, at the final preset (measured with `qa/bench_render.py`-style timing) |

---

## 8. Lighting and exposure targets (AgX)

All final images: AgX view transform, look "AgX - Punchy" for shots or "AgX - Base Contrast" for turnarounds, exposure
between −0.5 and +0.5 (anything outside is a sign the lighting itself is wrong). Measured on the 8-bit output:

| Metric | Dusk city shot | Grey studio turnaround |
|---|---|---|
| Mean luminance (Rec.709 Y, 0–1) | 0.18 – 0.40 | 0.30 – 0.50 |
| Clipped (Y ≥ 0.98) | ≤ 2% of pixels, outside emitters and the sun | ≤ 0.5% |
| Crushed (Y ≤ 0.02) | ≤ 8% | ≤ 2% |
| Character vs background | the character's mean luminance differs from a 30 px ring around it by ≥ 0.08, **or** a rim light outlines it | n/a (studio is fixed) |
| Faces / visors | key side of the head between 0.25 and 0.75 Y | same |
| Practical lights | street lights and windows read as sources (bloom allowed), without flat white blocks larger than about 2% of the frame | |

The colour script per character in PLAN.md (cyan, storm white-blue, magma orange, gold-violet) must stay
recognisable after AgX: hues are checked on the turnaround HDRI row.

---

## 9. Environment bar (city.blend)

| Check | Pass |
|---|---|
| Collections | `ENV` and `LIGHTS` exist; nothing at the scene root except cameras |
| Total triangles (evaluated) | ≤ 6M (S3 above, S2 above 10M) |
| Heavy objects | none above 1M tris; objects above 300k listed and justified |
| Missing images | 0 (S1: pink textures in a render) |
| Lights | street lights ≤ 40 shadowed lights in total; each light has a sensible energy (spot/point 50–5000 W; sun 0.5–6) |
| Scale | the road surface is z = 0, sidewalks at z = 0.15, lanes ±8 m (STANDARDS) |
| World | the HDRI is loaded and the world volume is off for final Eevee (haze in the compositor), see RENDER_STRATEGY.md |
| Render time | the A2 test camera renders at ≤ 20 s/frame with the `anim_final` preset at 1280×720 |
| Visual | no flat white blown-out storefronts or windows (clipping rule from section 8), wet road reflections show the sky and lights, the far skyline has no visible gaps at the shot angles in PLAN.md |

---

## 10. Defect taxonomy

| Severity | Meaning | Examples | Effect |
|---|---|---|---|
| **S1 Blocker** | breaks the pipeline, or must never ship | file won't open; missing `CH_<slug>` collection or `RIG_<slug>`; missing standard deform bones; missing textures (pink); a vertex flies off when posed; a copied Marvel/Disney costume, emblem, mask or likeness | rejected immediately, no turnaround |
| **S2 Major** | visible in a normal shot | flipped normals, interpenetration, stretched UVs, pure black/white albedo, flat metal roughness, skin without SSS, over the hard triangle cap, unapplied scale on the rig, silhouette IoU ≥ 0.90 against another character (a recolour), wrong height or facing | must be fixed before approval |
| **S3 Minor** | visible to a trained eye or costly | naming slips on non-pipeline objects, texel mismatch, emission > 50, metallic in-between values, > 8 materials, n-gons on deforming meshes, feet slightly off the floor | ≤ 5 allowed at approval; each one logged with an owner |
| **S4 Note** | suggestion | silhouette fill ratio outside 0.25–0.75, extra polish ideas | no effect on approval |

---

## 11. "Approved for roster": pass/fail

A character is **APPROVED FOR ROSTER** when all of these hold:

1. `check_character.py` reports **0 S1 and 0 S2** (exit code 0).
2. A turnaround contact sheet exists for the current file and A4 has looked at all 15 tiles and logged the review.
3. The silhouette is distinct: max IoU < 0.90 against every other checked character.
4. The PBR values (section 4) and the triangle budget (section 5) pass.
5. Deformation poses D1–D10 have no S1/S2 (section 6). Until A3's rig tests exist, a character can be
   **APPROVED (static)**, which is enough for posters but not for animation.
6. If the character has VFX, the readability checks in section 7 pass.
7. At most 5 open S3 defects, each logged in `qa/REVIEW_LOG.md` with an owner.
8. It is an original design (section 2).

A character fails approval with any single S1 or S2. The environment is approved by the same rule, using section 9 and `check_env.py`.
