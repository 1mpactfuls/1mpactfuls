# Stage 1 result: Captain America roster slot + arena
Branch claude/tiktok-filter-game-ios-v3t987. Renders: /tmp/blender-projects/showdown/stage1_final/ (contact_sheet.jpg; not committed).

## Checkpoints (checkpoints/)
- cap_v05.blend repaired (1902559) | cap_v06.blend rigged (c2b278c) | cap_v07 look-dev, cap_v08 FINAL (8df8d20)
- arena_v07.blend FINAL (70d0773); v06 was a discarded draft (not committed)
- Scripts: characters/captain_america/build_05..08, deform_test.py, render.py; env/arena/build_06_improve.py, render_final.py

## Triangles
- Character cap_v08: 271k (v04: 337k). Arena v07: 466k (v05: 448k).

## Rig
- RIG_captain_america: 66 bones (53 deform): root, hips, spine x3, neck, head, jaw, eye.L/R, clavicles, arms, 5 fingers x3 per hand, legs, toes, prop.L (shield), IK controls + poles. FK/IK switch via root props ik_arm_L/R, ik_leg_L/R (default FK).
- Heat weighting failed on the mesh, so weights are custom distance-based + smoothing; costume transferred from the body; plates rigid per bone (flank/scap/clav/lame/knee flexible).
- Shape keys: blink_L/R, brow_down/up, jaw_open (drives jaw bone via driver), smile, grit_teeth.
- Deformation test (Workbench, 12 views):
  - PASS: arms overhead (shoulders hold; some flank plates lag), deep squat via leg IK, punch, shield block via arm IK, fist curl (all fingers curl), head turn.
  - FAIL/weak: skin pokes through gloves at curled knuckles; jaw_open leaves a bulky under-chin and stubble/brows (hair curves) do not follow face keys; blink_L/R, smile, grit_teeth and brow_up not visually tested.

## Render times (Eevee 1280x720 unless noted; 4 CPU, software GL)
- Char studio front 154s, side 137s, back 154s, 3/4 139s; dusk HDRI 95s; Cycles hero 200s (adaptive, denoised, 256 spp cap).
- Arena (final preset, 12 spp, light culling): aerial 193s, avenue 391s, hero_low 395s, puddle 317s; char in arena at hero_low 960x540 8spp 408s.

## Fixed / done
- Armour meshes materialed (gunmetal CAP_armor, blue edge piping); stray boot spikes and long-edge faces removed; flat conforming harness/thigh/belt/boot/arm straps rebuilt; hex-tile radial shield with chevron-in-hexagon crest; suit seams/stitching/panel piping; navy suit.
- Arena: the dark rectangle was the empty DEST_slab hole in the road, now filled with 25 Voronoi chunks; aerial re-placed; haze volumes; 4 hero cars (1 damaged) + taxi; debris, glass, litter, puddles, skid marks; DEST_slab (visible), DEST_glass/DEST_lamp/DEST_car_wreck (hidden variants).

## Remaining problems
- Boots/gloves read as dark bare feet/hands with toe spikes; boot geometry needs rebuild. Skin tone dark in dusk. Eyes plain at distance. Armour slightly too light.
- Face is stylised-plain; hair thin on temples.
- Cars are low-poly procedural. Haze heavy in hero_low. Arena renders are 12 spp (noisy). Char-in-arena is small and low-res.
- DEST pieces are geometry only (no rigid-body setup).

## Completion
- Character model/materials 70% | Rig 75% | Face keys 55% | Arena 75% | Destructibles 40% | Finals 90%

## Lead review (Opus)
- Verified headless: cap_v08 opens, 114 objects, 269,823 render tris, RIG_captain_america 66 bones, 0 meshes without material, 0 missing images.
- arena_v07 opens, 717 objects, 461,832 tris. Repo copies of arena_v05/v07 had relative texture paths that broke outside /tmp; rewritten to absolute paths (0 missing while /tmp/blender-projects/showdown/assets exists; otherwise re-run fetch scripts per checkpoints/README.md).
- Contact sheet committed as checkpoints/stage1_contact_sheet.jpg (390 KB).
- Visual verdict from the contact sheet: shield and costume layout now read as one designed suit; NOT approvable as final yet because of bare clawed feet/hands, chest/arm plates reading near-white, an aerial shot still blocked by a foreground building, heavy purple haze and blocky cars.
