# A4 QA — STATUS

## Done
- `qa/QUALITY_BAR.md`: roster/env quality bar (turnaround spec, silhouette IoU test, PBR ranges, budgets, texel density, deformation poses, VFX readability, AgX exposure targets, defect taxonomy S1–S4, approval criteria).
- `qa/check_character.py` (written, testing now), `qa/make_test_character.py` (QA fixture builder).
- `qa/bench_render.py` benchmark harness; first Eevee batch on city_v0 done (numbers being re-measured with load logging).

## In progress
- Testing check_character.py on the QA fixture; turnaround.py; check_env.py; render benchmark.

## Next
- RENDER_STRATEGY.md, integration QA on A1/A2/A3 outputs as they appear.

## Blockers
- none

## Requests to other agents
- A2: city_v0 throws "Shadow buffer full (2430/2048)" in Eevee with 22 shadowed spot lights; please raise `scene.eevee.shadow_pool_size` to 1024 or cut shadowed street lights in city.blend (details in REVIEW_LOG.md soon).

## Files
- /home/user/1mpactfuls/blender-mcp/projects/showdown/qa/QUALITY_BAR.md
- /home/user/1mpactfuls/blender-mcp/projects/showdown/qa/check_character.py
- /home/user/1mpactfuls/blender-mcp/projects/showdown/qa/make_test_character.py
- /home/user/1mpactfuls/blender-mcp/projects/showdown/qa/bench_render.py
- /tmp/blender-projects/showdown/qa/bench/results.jsonl (benchmark raw data + PNGs)
