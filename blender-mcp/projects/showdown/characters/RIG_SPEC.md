# RIG_SPEC — SUPERPOWER SHOWDOWN deform skeleton (A1 → A3)

Owner: A1. Consistent with `STANDARDS.md` (bone names are binding there; this file adds positions, axes and extras).
Built by `characters/pipeline/rig.py`; every character rig comes out of the same code, so these rules hold for all of them.

## 1. Object and naming

- Armature object `RIG_<slug>`, armature data `RIG_<slug>`, in collection `CH_<slug>`.
- Object transform is identity (location 0, rotation 0, **scale 1**) for every character, giants included.
  Size differences are in the bone lengths, never in object scale.
- Meshes `GEO_<slug>_*` are parented to the rig (parent type OBJECT) with an `Armature` modifier
  (`use_deform_preserve_volume = True`), and weights live in vertex groups named exactly like the deform bones.
- All bones listed in §2 are deform bones (`use_deform = True`). There are no control bones and no constraints in
  the delivered rig. A3 may add an animation control layer in their own files; keyframes must end up on these bones.
- Custom properties on the rig object (read them, do not hard-code sizes):

| property | meaning |
|---|---|
| `sd_slug` | character slug |
| `sd_height_m` | standing height of the character (top of head/headgear excluded) |
| `sd_scale` | `sd_height_m / 1.80` (1.80 m = reference human) |
| `sd_hip_height_m` | rest height of the `hips` bone head above the ground |
| `sd_rig_template` | `humanoid_std`, `humanoid_giant`, ... (see `CATEGORIES.md`) |
| `sd_rig_spec` | version of this spec (`1`) |

## 2. Bones (core, every humanoid)

Hierarchy (parent → children). `.L` = character's left = **world +X** (character faces −Y).

```
root
└─ hips
   ├─ spine ─ spine1 ─ chest
   │                    ├─ neck ─ head ─ jaw
   │                    │                ├─ eye.L
   │                    │                └─ eye.R
   │                    ├─ shoulder.L ─ upperarm.L ─ forearm.L ─ hand.L ─ (fingers.L)
   │                    └─ shoulder.R ─ upperarm.R ─ forearm.R ─ hand.R ─ (fingers.R)
   ├─ thigh.L ─ shin.L ─ foot.L ─ toe.L
   └─ thigh.R ─ shin.R ─ foot.R ─ toe.R
fingers (per side): hand ─ thumb1 ─ thumb2 ─ thumb3
                    hand ─ index1 ─ index2 ─ index3   (same for middle, ring, pinky)
```

Exact names: `root, hips, spine, spine1, chest, neck, head, jaw, eye.L, eye.R`, and per side
`shoulder, upperarm, forearm, hand, thumb1-3, index1-3, middle1-3, ring1-3, pinky1-3, thigh, shin, foot, toe` with `.L`/`.R`.
That is 10 + 2 × 30 = **70 core bones**.

All connected chains are `use_connect = True` (upperarm→forearm→hand, thigh→shin→foot→toe, spine→spine1→chest→neck→head,
finger segments). `hips`, `shoulder.*`, `thigh.*`, `jaw`, `eye.*`, finger roots and `upperarm.*` are not connected to their parent
(their heads sit at the anatomical joint, not at the parent tail).

## 3. Rest pose

- Rest pose = the Human Base Meshes **A-pose**: arms about 45° down from horizontal, palms facing the thighs, legs straight,
  feet slightly apart, looking along −Y. Every character shares it, whatever the body proportions, so rotation keys transfer by name.
- Joint positions are computed from the character's own (morphed) body: hip/knee/ankle, shoulder/elbow/wrist and the finger joints are
  centroids of fixed vertex rings of the base mesh topology, so they stay inside the limbs after proportion morphs.
- `root` sits on the ground at the character's origin: head (0, 0, 0), tail (0, 0.25·sd_scale, 0), roll 0.
  Its local axes are therefore **identical to world axes**: root location X/Y/Z = world X/Y/Z. Put root motion here.
- `hips` head is at the pelvis centre (between the hip joints, a little above them), tail points straight up to the base of `spine`.

## 4. Bone axes (roll convention)

Blender bones point along local +Y. We fix every roll so that **positive rotation about local X is the anatomical flexion**
(the natural "bend" of that joint). Left and right are mirror-symmetric, so Blender's *Paste Pose Flipped* and X-mirror work.

| bones | local Y points | local Z points (towards) | +X rotation means |
|---|---|---|---|
| hips, spine, spine1, chest, neck, head | up | forward (−Y) | bend forward |
| jaw | forward/down to the chin | down | open mouth |
| eye.L/R | forward (−Y) | up (+Z) | look up |
| shoulder (clavicle) | outward | up (+Z) | shrug up |
| upperarm | down-outward (A-pose) | forward (−Y) | raise arm forward (shoulder flexion) |
| forearm | down-outward | forward (−Y) | bend elbow |
| hand | along the hand | palm normal | wrist flexion (towards palm) |
| finger 1-3, thumb 1-3 | along the segment | palm side | curl |
| thigh | down | forward (−Y) | lift leg forward (hip flexion) |
| shin | down | back (+Y) | bend knee |
| foot | forward/down to the ball | up (+Z) | toes up (dorsiflexion) |
| toe | forward | down (−Z) | curl toes down |

Local Y rotation = twist along the bone. Local Z rotation = the remaining (abduction/side) axis.
Use quaternion rotation mode for all bones except `root` (XYZ Euler is fine there).

## 5. Optional `x_` extras (only present when a character needs them)

All extras are deform bones unless stated, parented as listed, and follow the same `+X = natural swing` idea where it applies.

| bone(s) | parent | used for |
|---|---|---|
| `x_cape_1` … `x_cape_6` (or `x_cape_<side>_n` for split capes) | `chest` | capes, long coat tails; chain hangs down the back |
| `x_hair_1` … `x_hair_3` | `head` | long hair, ponytails |
| `x_tail_1` … `x_tail_5` | `hips` | tails |
| `x_prop.R`, `x_prop.L` | `hand.R`, `hand.L` | hand-held props; bone head at the grip centre, Y along the handle |
| `x_shield.L` | `forearm.L` | forearm-strapped shields; Y along the forearm, Z out of the shield face |
| `x_artifact.R` | `forearm.R` | power artefacts mounted on the forearm (energy VFX origin) |
| `x_pauldron.L/R` | `chest` | big shoulder armour on giants/brutes; animator can lift it as the arm rises |
| `x_weapon_back` | `chest` | weapon stowed on the back (switch parent to `x_prop.R` for draws) |
| `x_vfx_<name>` (non-deform) | any | VFX anchor points (A3/A3-VFX attach effects here) |

## 6. Scale handling (giants, small creatures)

- Giants (e.g. `thanos`, 2.75 m) are built at **real size** with object scale 1. Rotations transfer 1:1.
- Translation channels (`root` location, `hips` location) of shared `A_<style>_*` actions are authored on the 1.80 m reference
  rig. When applying them to another rig, multiply those location curves by `sd_hip_height_m(target) / sd_hip_height_m(reference)`
  (≈ `sd_scale`). Rotations need no change.
- Timing for giants: we suggest playing shared actions about `sqrt(sd_scale)` slower (≈ 1.24× for 2.75 m) so mass reads; that is A3's call.
- Reference rig for authoring shared moves: `/tmp/blender-projects/showdown/characters/_rig_ref/rig_ref.blend`
  (`RIG_ref`, 1.80 m male, plus a low-poly skinned mannequin `GEO_ref_body`). Same names and rolls as every character rig.

## 7. What A1 guarantees per delivered character

- The 70 core bones exist with these names, parents, rolls and the A-pose rest.
- Every vertex of every deforming mesh is weighted (no zero-weight vertices); rigid armour plates are weighted to one bone so they
  do not bend; capes/coats follow their `x_cape_*` chain.
- A test pose action `A_<slug>_testpose` (single frame) is stored in the file for QA; it is not assigned in the rest file.
