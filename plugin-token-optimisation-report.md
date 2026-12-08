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
| 8 | ECC GateGuard: once-per-session routine Bash check off (`GATEGUARD_BASH_ROUTINE_DISABLED=1`); new files in the session scratchpad exempt from the first-touch check (`GATEGUARD_EXEMPT_GLOBS=/tmp/claude-0/s/*/scratchpad/**`). Approved by you on 8 Dec. | `env` | Yes |
| 9 | 15 non-development synced plugins turned off for this repository only (`"<name>@synced": false` in `enabledPlugins`; list and reasons in §6). Approved by you on 8 Dec. | `.claude/settings.json` | Yes (synced plugins are present in every container) |

Unchanged on purpose: GateGuard's destructive-command and repository file checks, every other ECC hook, all synced plugins and connectors, `OTHERS`, and the cloud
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
| Startup context, cloud session (first call) | 111,894 (2 uncached · 54,711 cache write · 57,181 cache read), 362 output | Not re-measurable inside this session (see §7) | M, transcript |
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
- **ECC:** hooks active (GateGuard kept firing throughout). GateGuard after change 8: see §5.
- **Ponytail:** startup ruleset injected on resume; subagent filter verified per agent type.
- **MCP tools:** none disappeared apart from Claude-Mem's `work_state_*`.

## 5. GateGuard change (applied)

**What the routine check did.** Once per session, GateGuard blocked the first ordinary Bash command (for example
`mkdir`, `npm install`) until the model restated facts about it, then let the identical command through. It never looks
at what the command does, so it doesn't stop anything dangerous. Each block forced a retry that re-read the whole
context (~112k–310k tokens each this session, M).

**Verified with GateGuard's own script** (`gateguard-fact-force.js`, fed the same hook input Claude Code sends; harness
in the scratchpad, `ggtest.js`), with a fresh state per case:

| Case | Before | After |
|---|---|---|
| Read-only Bash (`ls`) | allowed | allowed |
| Routine Bash: `npm install`, `mkdir`/`touch`, `python3 build.py` | **blocked** (once per session) | allowed |
| `rm -rf build` | **blocked** | **blocked** |
| `git reset --hard` | **blocked** | **blocked** |
| New file inside the repository | **blocked** | **blocked** |
| New file in the session scratchpad | **blocked** | allowed |
| New file elsewhere in `/tmp` | **blocked** | **blocked** |

Both variables are read only by `gateguard-fact-force.js` (searched across the ECC plugin), so `block-no-verify`,
config protection and the other ECC hooks behave exactly as before.

**Security implications.** You lose one pause before the first harmless Bash command of a session. Destructive
commands still get the full fact-forcing check, and so does the first edit of every repository file. The exemption
covers only `/tmp/claude-0/s/<session>/scratchpad/`: a per-session temporary folder outside the repository that is
deleted with the container. It's narrower than the `/tmp/**` I first proposed. If a future session used a different
scratchpad path, the glob would simply stop matching and those files would be gated again (fails safe). Rollback:
delete the two `env` lines.

## 6. Needs your approval (not applied)

| Option | Effect | Security / capability trade-off |
|---|---|---|
| GateGuard fully off (`ECC_GATEGUARD=off`) | Removes the remaining retries | Loses the fact-forcing check before destructive commands. Not recommended. |
| ~~Turn off 15 non-dev synced plugins for this repo only~~ **Applied (change 9, commit `9a9a4df`)** | `/context` 24.3k → 22.2k (Skills −2.4k, Agents −1.9k, MCP instructions −165, deferred MCP tool schemas 71.9k → 19.2k), M | Those skills, agents and their MCP servers are unavailable in this repo only. Nothing is uninstalled; other projects and the account are untouched. |
| Turn off 41 plugins (all but dev) | 24.3k → 22.0k, M; barely more because the skill listing is capped | As above, broader. Not recommended. |
| Account-wide connectors (Supermetrics 4,921 · Artifacts 9,006 · PosterMyWall 1,217 · Canva 349 tokens of tool schemas, from the earlier report) | Up to ~6,500 per turn without Artifacts, E | Left alone, as you asked. Only you can change these, in claude.ai → Settings → Connectors. |

### The 15 plugins recommended for turning off in this repository

This repository holds one Roblox Lua UI script (`OTHERS`) plus Claude Code configuration. None of these plugins work on
code, and none is used by ECC, Graphify, Claude-Mem or Ponytail. Descriptions come from each plugin's own
`plugin.json`; skill and agent counts are from its folder. "MCP" means it also starts remote servers. In this
container those either need a sign-in that hasn't been done or are blocked by the network policy, so they're
unusable here anyway (M: the session's connection report).

| Plugin | What it does | Contents | Why it's unnecessary here |
|---|---|---|---|
| small-business | Small-business workflows: invoices, payroll, CRM, inbox, ads, tax prep | 44 skills, MCP (Gmail, Calendar, Drive, QuickBooks, Shopify) | Business operations; and its Gmail/Drive tools would act on your real accounts |
| education-agent-skills | 165 teaching skills: curriculum, assessment, learning science | 20 skill groups (~165 skills) | Teacher tooling; it's the largest single skill listing |
| sales | CRM, call prep, pipeline and forecasting | 36 skills, MCP (Salesforce, Gong, Outreach, …) | Sales work, no code |
| ghost-writer | Book and long-form ghost-writing | 30 skills | Prose writing |
| seo-aeo-geo-ultimate | SEO / AI-search audits and routing | 27 skills | Web SEO; this repo has no website. ECC's `seo` skill stays available if needed |
| adobe-for-creativity | Adobe Creative Cloud image, video and design edits | 27 skills, MCP (Adobe) | Creative asset work, unsigned-in here |
| zocks-advisor | Tools for financial advisors built on Zocks meeting data | 7 skills, MCP (Zocks) | Financial-advisor CRM; MCP blocked here |
| beckett | Personal notes, reminders, groceries, recipes, habits | 16 skills, MCP (Beckett) | Personal organiser |
| brand-voice | Builds and enforces brand-voice guidelines | 3 skills, 5 agents, MCP (Box, Figma, Granola, …) | Marketing copy; its 5 agents add to every agent listing |
| finance | Accounting: journal entries, reconciliation, SOX | 8 skills, MCP (BigQuery) | Accounting |
| finance-tutor | Finance Q&A, educational | 1 skill | Finance learning |
| superme | Advice from product/growth operator profiles | 9 skills, MCP | Startup strategy, not code |
| ampup-mcp-plugin | Authors AmpUp role-play scripts and courses | 5 skills, MCP (AmpUp) | Course authoring |
| cv-builder | Drafts and tailors CVs | 4 skills, MCP (blocked here) | CV writing |
| presenton | Generates PowerPoint/PDF slides via Presenton | 1 skill, MCP (blocked here) | Slide generation; `anthropic-skills:pptx` covers decks if ever needed |

Kept on: ECC, Ponytail, Graphify, Claude-Mem, engineering, design, data, figma, zizi-skills (dev skills), productivity,
operations, and the study/learning/PDF plugins (small, and you may use them from any project).

**Exact configuration diff (applied unchanged in commit `9a9a4df`):**

```diff
--- .claude/settings.json
+++ .claude/settings.json (proposed)
@@ -2,7 +2,22 @@
   "enabledPlugins": {
     "ponytail@ponytail": true,
     "graphify@graphify": true,
-    "claude-mem@thedotmack": true
+    "claude-mem@thedotmack": true,
+    "small-business@synced": false,
+    "education-agent-skills@synced": false,
+    "sales@synced": false,
+    "ghost-writer@synced": false,
+    "seo-aeo-geo-ultimate@synced": false,
+    "adobe-for-creativity@synced": false,
+    "zocks-advisor@synced": false,
+    "beckett@synced": false,
+    "brand-voice@synced": false,
+    "finance@synced": false,
+    "finance-tutor@synced": false,
+    "superme@synced": false,
+    "ampup-mcp-plugin@synced": false,
+    "cv-builder@synced": false,
+    "presenton@synced": false
   },
```

Nothing else in the file changes. To undo, delete those 15 lines.

## 6a. After applying change 9: verification

- **Scope (M, `claude plugin list`):** inside the repository all 15 show `× disabled`; run from a folder outside it,
  all 15 show `√ loaded`. No other plugin changed status. There is no user-level `~/.claude/settings.json`, and no
  account connector or global file was touched.
- **Context (M, `claude -p "/context"`, no model call):** every category matches the earlier projection: Skills 9.8k,
  Custom agents 6.8k, MCP instructions 666, deferred MCP tools 19.2k. Total 25.3k, because this run also counts 3.1k of
  real start-up messages (Ponytail rules, Claude-Mem context) that the earlier scratch-copy probe didn't have.
- **Core plugins in this container (M):**
  - ECC: 412 skills, 30 browser-tools MCP tools, hooks registered.
  - Claude-Mem: 30 skills, 19 MCP tools, `work_state` absent as intended. The worker is running with observer, Chroma
    and to-do tools off and telemetry off. **Memory search works:** a `search` for "GateGuard" returned 9 results from
    SQLite.
  - Graphify: skill, 13 MCP tools, hooks registered.
  - Ponytail: 6 skills, hooks registered; the startup ruleset was injected.

## 6b. Fresh cloud session: why the Claude-Mem worker didn't start

A brand-new session on this branch (commit `9be2a03`, Haiku, read-only checks, ~$0.09 in total) found:

| Check | Result |
|---|---|
| `~/.claude-mem/settings.json` written by the project hook: observer, Chroma, to-do tools off | yes |
| `telemetry.json` `enabled: false` | yes |
| GateGuard routine check gone (first `mkdir` not blocked) | yes |
| Observer / Chroma processes, observer log lines | none |
| Claude-Mem worker answering on port 37700 | **no**, for 25+ minutes |
| Claude-Mem plugin files (`~/.claude/plugins/cache/thedotmack/claude-mem`), `claude-mem` command | **absent** |
| Ponytail startup rules, Graphify and Claude-Mem MCP tools in that session | **absent** |
| Bun (`/root/.bun/bin/bun`) | present (part of the container image) |

**Cause.** The three project-scoped plugins (Ponytail, Graphify, Claude-Mem) were never installed in the new
container. Git carries only the settings that *name* them (`enabledPlugins`, `extraKnownMarketplaces`). The plugin
files and the install record (`~/.claude/plugins/installed_plugins.json`) live in the home folder, which every new
container starts without. In this cloud session Claude Code did not install them on its own. Claude-Mem's worker is
started by its own hooks through a `claude-mem` command that its start-up script compiles with Bun. With no plugin,
there were no hooks, no command and no worker. The observer settings had nothing to do with it, and they were
correct. Synced plugins such as ECC are unaffected because claude.ai provides them in every container.

**Correction to §1 and §8.** The settings for Ponytail, Graphify and Claude-Mem persist, but in a fresh container the
plugins themselves don't load until they are installed again. My earlier "Yes" in the persistence column was true only
for the settings.

**Tested fix (not applied: it changes your cloud environment's setup script, which needs your approval).** Run in an
isolated fake home folder and a copy of the repository (M):
1. `claude plugin marketplace add <repo> --scope project` for the 3 marketplaces, then `claude plugin install <plugin>
   --scope project` for the 3 plugins. All succeeded, picking up the marketplaces already declared in project settings.
   The CLI rewrote `.claude/settings.json` with keys reordered. The content was identical (checked by parsing both),
   so the script restores the file afterwards to keep the working tree clean.
2. Claude-Mem's packages weren't installed by step 1. The project hook's existing
   `bun install --frozen-lockfile --production` installs them (exit 0).
3. Claude-Mem's own start-up script `scripts/ensure-launcher.cjs` then built the `claude-mem` command (protocol 7).

Proposed lines to append to the environment setup script (each step guarded so that a failure can't stop sessions
starting):

```bash
# Project plugins for 1mpactfuls: their files live in ~/.claude, which a new container lacks
if [ -d 1mpactfuls ] && command -v claude >/dev/null 2>&1; then (cd 1mpactfuls && \
  for m in DietrichGebert/ponytail Graphify-Labs/graphify thedotmack/claude-mem; do claude plugin marketplace add "$m" --scope project || true; done; \
  for p in ponytail@ponytail graphify@graphify claude-mem@thedotmack; do claude plugin install "$p" --scope project || true; done; \
  git checkout -- .claude/settings.json); fi
for P in "$HOME"/.claude/plugins/cache/thedotmack/claude-mem/*/; do [ -f "$P/bun.lock" ] || continue; \
  (cd "$P" && PATH="$HOME/.bun/bin:$PATH" bun install --frozen-lockfile --production && \
   CLAUDE_PLUGIN_ROOT="${P%/}" PATH="$HOME/.bun/bin:$PATH" node scripts/ensure-launcher.cjs) || true; done
```

Not yet verified: that the `claude` command is on the PATH while the setup script runs, and that the worker then
starts at the first session start. Both need one more fresh session after the change. None of this enables the
observer, Chroma, telemetry or the to-do tools: the project hook still writes those settings as off.

## 7. Biggest remaining opportunities, ranked by impact

1. **Long sessions.** This session grew from 111,894 to 341,160 context tokens per call (M). Every turn re-reads that. Starting fresh sessions per task, or `/compact`, outweighs every plugin setting combined. (It's also why the startup "after" figure can only be taken in a new session.)
2. **GateGuard retries.** 8 retries re-read ~2M tokens this session (M + E). Change 8 (§5) removes the routine and scratch-file ones; avoiding `rm -rf` in commands removes most of the rest.
3. **Cloud-harness tools** (`claude-code-remote`, ~39k per turn, earlier report). Not configurable.
4. **Account connectors** (~16.8k per turn, earlier report). Your claude.ai settings.
5. **Unused synced plugins** for this repo (~2.1k per turn, M via `/context`). Done (change 9).
6. **ECC's agent listing** (~5.4k per turn). It can only shrink by turning ECC off for the repo, and ECC is worth keeping.
7. **Claude-Mem startup cost.** Still ~960 tokens of MCP instructions plus 30 skill descriptions (E); there's no setting to trim the skill descriptions.

Memory between cloud sessions: `~/.claude-mem` is deleted with the container, and the only supported sync is the paid
cmem.ai Pro, which I didn't enable. A free workaround would be committing a memory export, but there's no
documented export/import flow in 17.3.0 I could verify, so nothing is set up.

## 8. Persistence

| Setting | Persists via |
|---|---|
| All `env` values, the startup hook, the sync script, `.gitignore` | Git, on this branch. Merge to `main` for sessions that start from `main`. |
| Graphify CLI install | Cloud environment "1mpactfuls" setup script (unchanged) |
| Ponytail, Graphify, Claude-Mem plugin files (`~/.claude/plugins`) | **Nothing yet**: a fresh container doesn't have them, so the plugins don't load there (§6b). Fix proposed, awaiting approval |
| `~/.claude-mem/settings.json`, `telemetry.json`, Claude-Mem packages (packages only when the plugin is installed) | Rebuilt at every session start by the project hook |
| Claude-Mem memories | Not persisted in the cloud (see §7) |

Nothing secret is committed: the `env` values are all non-secret switches.

## 9. Rollback

```bash
git revert <this commit>   # restores settings.json, removes the sync script and this report
# restore the machine-level Claude-Mem files in the current container (fresh containers need nothing):
cp /tmp/claude-0/s/177853208487/scratchpad/backup-150132/claude-mem-settings.json ~/.claude-mem/settings.json
python3 -c "import json;f='/root/.claude-mem/telemetry.json';d=json.load(open(f));d.pop('enabled',None);json.dump(d,open(f,'w'))"
graphify update .          # only if you want the (empty) graph back
```
Backups of every file before modification: `/tmp/claude-0/s/177853208487/scratchpad/backup-150132/` (scratchpad, not
persistent; Git history is the durable backup).
