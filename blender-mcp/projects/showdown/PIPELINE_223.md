# Scaling to 223 characters: audit and production system (2026-12-04)

## 1. What Captain America actually cost

| Measure | Value |
|---|---|
| Agent time | about 7–9 h of agent wall-clock time from v01 to v09 |
| Session time | about 2 overnight sessions |
| Completion | still **not approved**, about 65–70% |
| Script code | 4,100 lines in `characters/captain_america/*.py` |
| Of which reusable as-is | about 900 lines |

Time by phase:

| Phase | Agent time |
|---|---|
| v01–v04 build | ≈3–4 h |
| v05–v08 repair and rig | 1.75 h (364k subagent tokens) |
| v09–v10 polish | ≈2.5–3 h, still running |

The time did not go into "modelling". It went into discovering and fixing defects:
- white unmaterialed plates;
- straps crossing the legs;
- stray edges;
- clawed feet;
- broken blink keys;
- a muzzle-shaped jaw_open.

About half of Cap's code is repair code (`build_05_repair.py`, `build_08_fix.py`, and parts of `build_11_look.py`). That is the cost a pipeline must remove.

## 2. Audit: what is reusable

| Component | Status | Evidence |
|---|---|---|
| Base body (Human Base Meshes v1.4.1, realistic male and female, CC0) | **Reusable directly.** Same topology per sex, A-pose, about 1.8 m | `assets/hb/...` |
| Roster database and categorisation (223 entries, anatomy/rig/style/power classes) | **Reusable directly.** Automated from game.html | `characters/roster_db.json`, `categorize.py`, `CATEGORIES.md` |
| Rig generator (66 bones, IK/poles, fingers, prop bone, distance-based weights, rigid plate parenting) | **Adaptable.** The algorithm is generic, but bone heads are absolute coordinates for Cap's body | `build_06_rig.py` (332 lines) |
| Surface-conforming costume generator (extract a body region → offset → solidify → bevel; ribbons for straps) | **Adaptable.** The method is generic, but the masks are hard-coded metre heights (e.g. abs plates `z 1.115–1.295`, shins `z 0.14–0.445`) | `build_03_suit.py`, `capgeo.py` |
| Materials (navy weave, gunmetal, leather, rubber, skin with subsurface and pores, eyes) | **Reusable** as a library, with recolour/roughness parameters | `capmat.py`, `build_04_materials.py`, `build_11_look.py` |
| Boots and gloves (v09) | **Reusable** as kit parts for most of the 170 standard humanoids, with variants | `build_09_boots.py`, `build_10_gloves.py` |
| Hair / brows / stubble (hair curves on the head surface) | **Reusable system.** Styles must be authored per character | `build_02_head.py`, `build_11_look.py` |
| Face shape keys (7) | **Not reusable yet.** Procedural functions of raw coordinates, which is why blink/jaw broke. Needs a landmark-based rebuild **once** on the base head, then transfer | `build_06_rig.py` `key()/blink()` |
| Deformation test, review renders, contact sheets | **Reusable directly** | `deform_test.py`, `render.py`, `review/sheets.py` |
| Shield, harness, chest emblem | **Character-specific** | — |
| Arena | **Shared** by all characters | `env/arena/` |

## 3. Can the topology and rig be adapted?

**Yes, for 194 of 223 characters** (humanoid_std 170 + humanoid_float 24), provided three refactors are done first. They are a one-time cost of about 8–12 agent-hours:

1. **Landmark table.** About 40 named body landmarks (neck base, sternum, navel, hip, knee, ankle, wrist, knuckles, eye corners, jaw hinge…) are stored as vertex indices on the base mesh. Because they are vertex indices, they follow any proportion morph.
   - The rig, the costume masks and the face keys are then expressed relative to the landmarks instead of in metres.
2. **Proportion morphs.** Shape keys on the base body (height, shoulder width, chest, waist, limb length, muscle, weight, age) are driven from the roster `body_type`.
3. **Face-key template.** The 7 expression keys are sculpted once on the base head, then transferred to each character head (same topology) with Surface Deform / Data Transfer.

**Needs a different rig template** (all keep the core bone names from `RIG_SPEC.md`):

| Template | Count | Extra work |
|---|---|---|
| humanoid_brute | 17 | wider joint spacing, pauldron bones, 2.1–2.35 m |
| humanoid_giant / colossal | 6 | real scale, root-motion scaling |
| creature_small | 2 | digitigrade legs, tail and ears |
| tentacle_mass | 1 | non-humanoid chains |
| hover_chair | 1 | seated rig plus prop |
| special | 2 | need a concept decision first |

**Still manual for every character:**
- the original head and face design;
- the signature silhouette pieces (helmets, capes, wings, horns, weapons and other props);
- colour and material art direction;
- one review pass with fixes.

This is where identity lives, and it should not be automated away.

## 4. Character families (production groups)

Counts come from `CATEGORIES.md`. Families share the body, rig template, costume construction method and test suite. They do **not** share a look: each character still gets its own head, silhouette kit and props.

| # | Family | Count | Base / rig | Costume construction | Per-character manual work |
|---|---|---|---|---|---|
| F1 | Athletic human male (soldiers, archers, martial artists, spies) | ≈70 | male base + athletic morph / std | Suit panels + plates + straps from the kit; Cap's v09 boots/gloves as starters | head, hair, signature gear |
| F2 | Average/heavy human male (scientists, kings, robed figures, older men) | ≈38 | male base + weight/age morphs / std | Cloth layers: robes, coats, suits (cloth-sim baked to a static shape) | head, robe silhouette |
| F3 | Human female (athletic/slight) | 33 | female base / std | Same kit, female-fitted | head, hair, gear |
| F4 | Armoured / robotic (suits of armour, androids) | ≈19 | male base as a proxy / std, rigid parts | Hard-surface plates over a hidden body; no skin | panel design (heavier modelling) |
| F5 | Energy, elemental and cosmic floaters | 24 | base + float pose / float | Emissive and volumetric shaders, few costume parts | VFX shader identity |
| F6 | Brutes and monsters | ≈17 | brute morph / brute | Sculpt-style displacement plus a minimal costume | body sculpt |
| F7 | Non-human aliens (humanoid) | ≈17 | base + head/hand replacement / std | Skin pattern shaders, alien heads | alien head |
| F8 | Giants and titans | 6 | giant template | Armour kit scaled, plus unique crowns and helmets | mostly unique |
| F9 | Small creatures, animal hybrids, specials | ≈7 | bespoke | bespoke | fully manual |

**Masked or helmeted characters** (spread across F1–F4) skip face realism and face keys. That is a real saving: about −30% per character.

## 5. Proposed pipeline

1. **Spec sheet** (automatic from `roster_db.json` plus a one-paragraph original design brief per character, approved by you): family, body morph values, palette, silhouette kit list, props.
2. **Body:** base mesh + proportion morphs + landmark table. Automated, minutes.
3. **Head:** pick from a head bank, or sculpt a new one on the shared head topology; a hair-curve style preset. This is the main manual step: 30–90 min.
4. **Costume:** a kit assembler places parts by landmarks:
   - suit panels and seams;
   - armour plates;
   - straps and harness;
   - boots and gloves;
   - belts and pouches;
   - capes;
   - per-character unique pieces.

   The kit grows with every character built; that growth is where the speed comes from.
5. **Materials:** library presets plus palette parameters.
6. **Rig:** family template generator + landmark placement + weights + face-key transfer. Automated.
7. **Quality-assurance gate (automatic):**
   - no unmaterialed meshes;
   - no loose or far-out geometry;
   - triangle budget met;
   - six deformation poses plus eight face-key frames rendered into ONE contact sheet in Workbench;
   - only then Eevee turnarounds.
8. **Review:** one human/Opus look at the contact sheet, then fix.
9. **Game export:** a separate game LOD (about 30–60k triangles, baked textures, glTF) for the browser game.
   The 270k-triangle hero mesh is for cinematics only; three.js cannot hold many of those at once.

## 6. Realistic time estimates (agent wall-clock, this 4-core CPU container)

Basis: Cap took about 8 h to reach about 70%, and most of that was discovering and fixing defects. Estimates assume the Cap quality bar (premium indie, not AAA) and that the pipeline refactor is done first.

| Milestone | Estimate | Why |
|---|---|---|
| Pipeline refactor (one-time) | **8–12 h** | landmarks, morphs, face-key template, kit assembler, automated QA gate |
| Character #2 (F1, e.g. a soldier-type) | **5–7 h** | first real use of the pipeline; new head, new kit parts, pipeline bugs surface |
| Character #10 | **3–4 h** | kit has about 40 parts; QA gate catches defects early |
| Character #50 | **2–3 h** (F1–F3); 4–6 h (F4, F6) | mature kit; the head and the signature pieces dominate |
| Each new family's first character (F4–F9) | **+6–12 h** | new template and new kit |
| **All 223** | **≈600–750 agent-hours** | 194 std/float × ~2.5 h + 23 brute/giant × ~5 h + 6 bespoke × ~10 h + about 60 h of family templates + about 55 h of renders |

- **Speed-up after the pipeline: about 2.5–3× per character**, not 10×. The face, the silhouette and the review cannot be automated without losing identity.
- **Calendar:** at about 6 productive agent-hours per overnight session, that is about 100–125 sessions.
- **Faster honest alternative (recommended): tiers.**

| Tier | Characters | Quality | Time each |
|---|---|---|---|
| Hero | about 20 main characters | Cap's bar | ~3 h |
| Standard | about 80 | the same pipeline with fewer unique pieces and no face keys when masked | ~1.5–2 h |
| Roster | about 120 background or joke entries | kit-only assembly, one turnaround, game LOD only | ~0.75–1 h |

  The tiered total is **≈330–420 agent-hours**, about 55–70 sessions.

## 7. Recommendation

1. Finish and approve Cap (v10 face fixes are in progress).
2. Spend one session on the pipeline refactor, using Cap as the regression test: the rebuilt Cap must match v10.
3. Build character #2 from family F1. Measure its real time before committing to the 223 plan.
