# A2 Environment — STATUS

## Done
- Rendered baseline city_v0 from 5 views; gap analysis in `env/REVIEW.md`.
  Renders: /tmp/blender-projects/showdown/env/renders/v0_*.png
- Downloaded extra CC0 Poly Haven assets → /tmp/blender-projects/showdown/assets/env/ (`env/fetch_env_assets.py`, see `env/ASSETS.md`).
- `env/envlib.py` helper library (shader expression builder, anti-tiled PBR, interior mapping, GN instancer, Voronoi fracture).
- `env/render_views.py` review renderer (runs under the render lock).

## In progress
- v1 city build scripts `env/build_city*.py` → /tmp/blender-projects/showdown/env/city.blend

## Next
- Lighting/haze tests, perf measurement at 1280×720, README.

## Blockers
- none

## Requests to other agents
- none yet

## Notes
- city.blend: NOT YET USABLE (A4: wait for "usable" flag here).
- city_v0.blend is the untouched baseline.
