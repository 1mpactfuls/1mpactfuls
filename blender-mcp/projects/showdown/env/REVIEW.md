# ENV review: city_v0 vs "modern AAA open-world city at dusk after rain"

Baseline file: `/tmp/blender-projects/showdown/env/city_v0.blend` (lead's `build_env.py` + `build_lights.py`, untouched).
Renders: Eevee, 640×360, 16 samples, made with `env/render_views.py` under the render lock.

| View | File | Time |
|---|---|---|
| street_s (eye level, looking north up the avenue) | `/tmp/blender-projects/showdown/env/renders/v0_street_s.png` | 21.1 s |
| corner (SE corner across the intersection) | `/tmp/blender-projects/showdown/env/renders/v0_corner.png` | 17.4 s |
| puddle_low (35 cm above the road) | `/tmp/blender-projects/showdown/env/renders/v0_puddle_low.png` | 18.4 s |
| aerial (bad camera: inside a tower) | `/tmp/blender-projects/showdown/env/renders/v0_aerial.png` | 15.3 s |
| drone (shot-1 style glide) | `/tmp/blender-projects/showdown/env/renders/v0_drone.png` | 19.3 s |

## Verdict

v0 reads as "night-time placeholder grey-box": it has layout and scale, not a dusk city. In order of impact:

### 1. Lighting and atmosphere (biggest gap)
- **The sky and every wall are black.** The world has a Principled Volume for haze. In Eevee (4.2 and later), a world volume
  absorbs all distant/world lighting, so the HDRI contributes almost nothing: no dusk sky in frame or in reflections,
  and no sky fill on facades. The scene is lit only by window emission and a few spot lights. It looks like 2 a.m., not dusk.
- No dusk colour script: no warm horizon glow down the avenue, no blue-hour fill, no contrast between warm interiors and the cool sky.
- Streetlights produce almost no visible pools on the road, and there's no glow or bloom around the light sources.
- The haze isn't visible as depth haze; it only darkens. It is also the most expensive part of the frame (see the benchmark).

### 2. Buildings
- **Facades are a flat procedural grid.** Every window is a flat, evenly emissive rectangle; about 35% are lit at the same
  brightness, so towers read as pixel-art LED walls. There's no window depth, mullions, sills, slabs, spandrels or reflections.
- Walls have no visible texture because they are black (see 1). Even when lit, the tri-planar texture at the v0 scale would tile.
- **Ground floors** are one uniform blown-out white or blue light-box band. There are no storefront frames, doors,
  interiors, signage, awnings or entrances, and no granite or stone base.
- No glass towers with real reflections; "facade_glass" is a metal-plate texture with emissive cells.
- Rooftops: a few random boxes. No parapets, water tanks, railings, penthouses or antennas.
- All buildings are plain extruded boxes with no modularity. About 350 unique meshes and no instancing.
- The "aerial" review camera landed inside a building: streets are fully walled in, with no setback plazas or gaps.

### 3. Street
- **Puddles** are large hard-edged mirror blobs from one noise threshold, on sidewalks as much as on the road.
  This reads as a flooded street, not "after rain". There's no damp gradient, no gutter water and no wheel-path drying.
- Lane markings are separate floating planes, clean and uniform, not worn into the asphalt.
- Asphalt: a single texture with visible tiling and no macro variation, patches, sealed cracks, manholes or drains.
- Kerbs are plain boxes. There's no gutter, no dropped kerbs at crossings and no kerb wear.
- The sidewalk has no furniture density: few bins and hydrants, no benches, newspaper boxes, signs, bollards, meters,
  construction, scaffolding or litter.

### 4. Props and vehicles
- Streetlights: a cylinder plus a box arm. Traffic signals: spheres on a box, with no visors, backplates or ped signals.
- Cars: one extruded side profile. Wheels stick out of a slab body, with no wheel arches, bumpers, mirrors, plates or panel lines.
  They're readable at distance but obviously procedural up close (`puddle_low`).
- Trees: dark displaced blobs.

### 5. Missing for the shot list
- No destructible set pieces: the road slab (shots 2 and 9), the car to flip (shot 9), a shattering storefront or shelter,
  or a lamp post that snaps.
- No rooftop ledge treatment for shot 3 (Tempest on a ledge).

### 6. Performance (good news)
At 640×360 with 16 samples, v0 renders in 15–21 s. Most of that is the world volume and 20 shadowed spot lights.
There's headroom to spend on geometry detail if the volume is removed and shadowed lights are limited.

## Plan (Phase 1, implemented in the `build_city*.py` scripts)
1. Remove the world volume. Use the HDRI as sky and fill, rotated so the sunset glow is down the avenue. Haze via a
   compositor mist pass plus glare (cheap), with a measured comparison against a local volume.
2. A modular facade kit, instanced with geometry nodes on hero buildings: inset windows with sills and mullions,
   slab ledges, curtain-wall glass towers, storefronts with parallax interiors, awnings and signage. Shader-only facades with
   parallax interiors for mid-distance blocks. Low-poly emissive impostor skyline beyond.
3. One road shader: anti-tiled asphalt, wheel paths, repair patches, sealed cracks, worn painted markings, gutter water,
   damp gradient and puddles in low spots. Real kerbs, gutters, drains and manholes.
4. A props kit (linked duplicates): LED streetlights, mast-arm signals, benches, bins, boxes, barriers, scaffolding,
   litter and leaves, plus Poly Haven CC0 props.
5. Lofted procedural vehicles with arches, bumpers, mirrors and panel lines; colour per object, shared meshes.
6. DEST_* set pieces: a pre-fractured, rigid-body-ready slab, car, shelter and lamp post, intact by default.
