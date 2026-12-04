# Draft Duel character DB audit (game.html, read-only)

Method: parsed RAW, INFO, PROFILE and every name-keyed table from the source and compared exact strings. Scripts: /tmp/dd/db/audit.js, pw.js, more.js.

## Counts
| Table | Entries | Missing vs RAW | Not in RAW | Duplicates | Bad field count |
|---|---|---|---|---|---|
| RAW | 223 | - | - | 0 | 0 (all 4 fields, 7 numeric stats, 0-100) |
| INFO (origin/powers/weaknesses) | 223 | 0 | 0 | 0 | 0 |
| PROFILE (overall/level/code/bio/feats/debate) | 223 | 0 | 0 | 0 | 0 |
| PW power map (regex) | 218 matched by a rule, 5 use the stat default (see below) | 0 | 0 literals | 0 dead rows | n/a |
| LOOK avatar classifier | 101 matched, rest fall back to `face` by design | 0 | 0 literals | 0 | n/a |
| FL / HAIRC / SKINC | n/a | n/a | 0 | 0 | n/a |
| TAG sets (17) / GROUPS (22) / CTR / BENCH | 155 chars in some group | n/a | 0 | 0 repeated names in any set | n/a |
| ARENAS / ARB / AR3 | 12 / 12 / 12 | 0 | 0 | 0 | n/a |

Name matching: 0 typos, 0 curly-vs-straight mismatches, 0 stale keys. Note that PROFILE and the T() sets silently drop non-matching names (`if(!c)return`, filter on id>=0), so this was the main risk and it is clean. The only non-ASCII characters are "é" in the Kate Bishop INFO text and a curly apostrophe in the arena name "Mephisto’s realm", which is consistent across ARENAS, ARB and AR3.

## Issues
Mechanical (fixable): none found.

Needs review (not changed, all need outside knowledge or a design decision):
- Stan Lee, Marvel Studios, Disney | PROFILE | overall 103/101/102 is above 100 and overrides the stat-weighted value (63/66/69); level 8 (Writer). Probably intentional joke entries, confirm that nothing clamps at 100.
- 13 more PROFILE overalls differ from the stat-weighted overall by 15 or more: Scarlet Witch 80 (stats give 59), God Loki 90 (73), Dormammu 86 (71), Franklin Richards 92 (78), Molecule Man 95 (77), Sorcerer Supreme 84 (71), Strange Supreme 89 (72), Professor X 72 (55), Legion 88 (58), Scarlet Witch (comics) 88 (64), Doctor Voodoo 82 (67), Wiccan 82 (68), Moon Girl 50 (36). PROFILE `o` replaces the formula value at load, so these are hand-set. Likely intentional (stats do not capture reality-warpers); review whether RAW stats or `o` should move.
- PW shadowed secondary rules (first match wins, so the later rule never fires): Hela blades>fire, She-Hulk smash>stretch, Superior Spider-Man tether>guns, Strange Supreme and The Stranger cosmic>magic, God Loki time>hex, Infinity Ultron gauntlet>blast. Check Hela and She-Hulk intent.
- PW kind with no supporting word in that character's own bio/INFO (weak heuristic, not proven wrong): Killmonger claws, Sylvie hex, Mantis/Legion/Mysterio/The Collector/The Grandmaster psychic, Red Guardian disc, Odin/Rune King Thor/King Thor/Jane Foster Thor lightning, Black Panther (comics) claws, Sersi hex, Cosmic Spider-Man tether. Likely fine.
- PW fallback `punch` (no rule) for Mystique, Old Cap, Valeria Richards, Moon Girl, Mister Immortal. Intentional default for weak powers, confirm.
- Doc Ock (film) has no base "Doc Ock"; the comic is named "Doctor Octopus". Naming convention differs, no data lost (TAG/GROUPS use both names).

Checked and clean: no PW kind contradicts its bio (no fire-vs-ice or lightning swap; Human Torch mentions lightning only in text), 15 film/comics pairs have the right F/C tags and distinct bios (no swap), no duplicate bios or origins, no stat >100 or <0, no cosmic-level (level 4+) character with stats under 40, no level more than 2 off the standard overall bands except the 3 creator entries above, no empty fields.

## patch_db.js
Contains zero fixes (nothing mechanical to fix). Output is byte-identical to the input.
Test: copy to /tmp/dd/db/g.html, patch, load via file:// in Playwright Chromium: 0 pageerror events, window.DD.CH.length === 223.
