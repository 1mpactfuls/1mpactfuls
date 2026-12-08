# Claude Code token optimisation — 1mpactfuls

Session of 8 Dec 2026, branch `claude/plugin-marketplace-ponytail-ev4suk`. This builds on
`plugin-token-report.md` (scratchpad, same session). **M** = measured from usage records, logs or hook output;
**E** = estimate. Context reductions are not billing savings: most re-sent context is cached and billed at a reduced
rate, and nothing here was measured in dollars, except the two probe runs that report their own cost.

## 1. What changed

| # | Change | Where it lives | Persists in a fresh cloud session? |
|---|---|---|---|
| 1 | Claude-Mem observer off (`CLAUDE_MEM_OBSERVER_ENABLED=false`) | `.claude/settings.json` → `env`, copied to `~/.claude-mem/settings.json` by the startup hook | Yes (Git + hook) |
| 2 | Claude-Mem limits: 15 observations, 3 sessions, no subagent capture, 40,000-char observer cap | same | Yes |
| 3 | Claude-Mem off: telemetry (`telemetry.json` `enabled:false` + `DO_NOT_TRACK=1`), welcome/advert hint, scheduled work-view refresh, Chroma vector database, file-read gate | same | Yes |
| 4 | Claude-Mem work-state to-do instructions and tools off (`CLAUDE_MEM_WORK_STATE_ENABLED=false`); the built-in task tools are now the only to-do system | same | Yes |
| 5 | Graphify: reminder cap 5 → 2 per agent (`GRAPHIFY_HOOK_NUDGE_CAP=2`); empty `graphify-out/` deleted so no reminders fire until a real graph exists | `env`; `graphify-out/` stays gitignored | Yes |
| 6 | Ponytail ruleset injected only into code-writing subagents (`PONYTAIL_SUBAGENT_MATCHER`) | `env` | Yes |
| 7 | New `.claude/hooks/claude-mem-sync.js`, run by the existing project startup hook before the package repair | Git | Yes |

Unchanged on purpose: GateGuard and every other ECC hook, all synced plugins and connectors, `OTHERS`, and the cloud
setup script (it still installs Graphify).

**Why a sync script instead of only `env`.** Claude-Mem's worker is a daemon that does not inherit Claude Code's
environment (M: after a restart its `/proc/<pid>/environ` held none of the variables and `/api/settings` still showed
the defaults). It reliably reads only `~/.claude-mem/settings.json`, which the container wipes. The script copies the
`CLAUDE_MEM_*` values from the Git-tracked `env` block into that file at every session start. One source of truth, and
the running worker picks the changes up live (M).

## 2. Before and after

| Metric | Before | After | Source |
|---|---|---|---|
| **Background model (Claude-Mem observer)** | 48 haiku turns in ~21 min: 763,898 input (178 uncached · 161,532 cache write · 602,188 cache read), 34,724 output | **0 turns** over 43+ min of continued work; no haiku or Chroma process running | M, `~/.claude-mem/logs` |
| Startup context, cloud session (first call) | 111,894 (2 uncached · 54,711 cache write · 57,181 cache read), 362 output | Not re-measurable inside this session (see §6) | M, transcript |
| Startup context, headless probe (haiku, prompt "OK") | 51,369 (2 / 37,409 write / 13,958 read), 4 output, $0.0076 | 52,950 (2 / 36,673 write / 16,275 read), 4 output, $0.0075 | M, `claude -p --output-format json` |
| `/context` total, headless, no model call | 24.3k | 24.3k (no plugin changes approved) | M |
| Claude-Mem startup injection | 100 chars (no memories) | 1,918 chars ≈ 524 tokens with 15 observations; identical at 50 because fewer than 15 exist yet | M |
| Graphify reminders | 5 per agent per session (default cap), ~92 tokens each, re-read on later turns | 0 while there's no graph; at most 2 per agent once a graph exists | M (hook run) |
| Ponytail per subagent | 2,988 chars ≈ 816 tokens for every subagent | 0 for Explore, Plan, web-fetch and reviewers; unchanged for general-purpose, claude and build resolvers | M (hook run) |
| Project startup hook | — | 31 ms; skips the package install when packages are already present | M |
| Tool-execution overhead (ECC) | ~6 hooks per Bash call, ~240 ms per call | Unchanged | M (earlier report) |

**Probe caveat.** The +1,581 in the "after" probe is not caused by these changes. The repo now has stored memories,
so Claude-Mem injects them (≈524 tokens), while the "before" copy ran in a scratch folder with none. The two probes
otherwise had identical skill (1,018), agent and MCP listings.

## 3. Corrections to the earlier report

- **Graphify** was said to fire on every Bash, Grep or Read call. It's capped at 5 per agent per session, and exactly 5 were observed: about 460 tokens per session, not unbounded.
- **Claude-Mem's observer** was projected at about 1M tokens per 50-tool-call session. The measured rate was higher: 528,086 input tokens in the first 4 minutes after resume, and 763,898 over 48 turns.
- **ECC's `minimal` profile** turns GateGuard off entirely (it runs only in `standard` and `strict`), so it isn't a "keep GateGuard but lighter" option.
- **GateGuard** caused **8** forced retries this session, not 3: 1 routine Bash check, 4 on `rm -rf` of scratch folders, and 3 on creating new files (one of them this report). The first 7 re-read 1,637,065 context tokens in total (mostly cached) and produced 9,317 output tokens (M); the 8th added about 343k (E).
- **`skillOverrides`** is a real setting in this build, but it had no effect on plugin skills. With 942 entries the listing still held all 1,018 skills (M, probe transcript), so I removed it rather than commit settings that do nothing.
- **Unused connector tool names** (small-business: QuickBooks and Shopify) currently don't load in cloud sessions at all, because the "1mpactfuls" environment's network blocks those hosts.
- **Indexing `OTHERS`** works through a symlink `OTHERS.lua → OTHERS` (Graphify follows in-repo symlinks), but it yields only 2 nodes and 1 edge (M, scratch test). Not worth it until there's more code.

## 4. Functionality checked after the change

- **JSON and scripts:** `.claude/settings.json` parses; `node --check` passes on the sync script; `bash -n` passes on the hook command.
- **Sync script self-test:** run against a fresh empty folder, it writes 10 keys plus `telemetry.json` `{"enabled":false}`.
- **Claude-Mem:** worker running with the new settings; memory search (SQLite, without Chroma) returns results; the startup memory injection works; `smart_outline` and the other MCP tools are still offered; only `work_state_*` is gone, as intended.
- **Graphify:** CLI 0.9.128 and MCP server running; its hook outputs nothing when there's no graph.
- **ECC:** hooks active (GateGuard kept firing throughout).
- **Ponytail:** startup ruleset injected on resume; subagent filter verified per agent type.
- **MCP tools:** none disappeared apart from Claude-Mem's `work_state_*`.

## 5. Needs your approval (not applied — the approval dialog was declined)

| Option | Effect | Security / capability trade-off |
|---|---|---|
| **GateGuard narrowing**: `GATEGUARD_BASH_ROUTINE_DISABLED=1` and `GATEGUARD_EXEMPT_GLOBS=/tmp/**` | Removes the once-per-session routine retry (~112k–310k re-read tokens each, M) and retries on new scratch files | The routine check never inspects danger. Destructive-command and in-repo new-file checks stay on. |
| GateGuard fully off (`ECC_GATEGUARD=off`) | Removes all of the retries above | Loses the fact-forcing check before destructive commands. Not recommended. |
| **Turn off 15 non-dev synced plugins for this repo only** (`enabledPlugins` … `false` in project settings; verified to work for `@synced` plugins) | `/context` 24.3k → 22.2k (Skills −2.4k, Agents −1.9k, MCP instructions −165), M | Those skills and agents are unavailable in this repo only; other projects are untouched. |
| Turn off 41 plugins (all but dev) | 24.3k → 22.0k, M; barely more because the skill listing is capped | As above, broader. |
| Account-wide connectors (Supermetrics 4,921 · Artifacts 9,006 · PosterMyWall 1,217 · Canva 349 tokens of tool schemas, from the earlier report) | Up to ~6,500 per turn without Artifacts, E | Only you can change these, in claude.ai → Settings → Connectors. Affects every project. |

The 15: small-business, education-agent-skills, sales, ghost-writer, seo-aeo-geo-ultimate, adobe-for-creativity,
zocks-advisor, beckett, brand-voice, finance, finance-tutor, superme, ampup-mcp-plugin, cv-builder, presenton.

## 6. Biggest remaining opportunities, ranked by impact

1. **Long sessions.** This session grew from 111,894 to 341,160 context tokens per call (M). Every turn re-reads that. Starting fresh sessions per task, or `/compact`, outweighs every plugin setting combined. (It's also why the startup "after" figure can only be taken in a new session.)
2. **GateGuard retries.** 8 retries re-read ~2M tokens this session (M + E). Narrowing it (§5) removes the routine and scratch-file ones; avoiding `rm -rf` in commands removes most of the rest.
3. **Cloud-harness tools** (`claude-code-remote`, ~39k per turn, earlier report). Not configurable.
4. **Account connectors** (~16.8k per turn, earlier report). Your claude.ai settings.
5. **Unused synced plugins** for this repo (~2.1k per turn, M via `/context`). Needs approval (§5).
6. **ECC's agent listing** (~5.4k per turn). It can only shrink by turning ECC off for the repo, and ECC is worth keeping.
7. **Claude-Mem startup cost.** Still ~960 tokens of MCP instructions plus 30 skill descriptions (E); there's no setting to trim the skill descriptions.

Memory between cloud sessions: `~/.claude-mem` is deleted with the container, and the only supported sync is the paid
cmem.ai Pro, which I didn't enable. A free workaround would be committing a memory export, but there's no
documented export/import flow in 17.3.0 I could verify, so nothing is set up.

## 7. Persistence

| Setting | Persists via |
|---|---|
| All `env` values, the startup hook, the sync script, `.gitignore` | Git, on this branch. Merge to `main` for sessions that start from `main`. |
| Graphify CLI install | Cloud environment "1mpactfuls" setup script (unchanged) |
| `~/.claude-mem/settings.json`, `telemetry.json`, Claude-Mem packages | Rebuilt at every session start by the project hook |
| Claude-Mem memories | Not persisted in the cloud (see §6) |

Nothing secret is committed: the `env` values are all non-secret switches.

## 8. Rollback

```bash
git revert <this commit>   # restores settings.json, removes the sync script and this report
# restore the machine-level Claude-Mem files in the current container (fresh containers need nothing):
cp /tmp/claude-0/s/177853208487/scratchpad/backup-150132/claude-mem-settings.json ~/.claude-mem/settings.json
python3 -c "import json;f='/root/.claude-mem/telemetry.json';d=json.load(open(f));d.pop('enabled',None);json.dump(d,open(f,'w'))"
graphify update .          # only if you want the (empty) graph back
```
Backups of every file before modification: `/tmp/claude-0/s/177853208487/scratchpad/backup-150132/` (scratchpad, not
persistent; Git history is the durable backup).
