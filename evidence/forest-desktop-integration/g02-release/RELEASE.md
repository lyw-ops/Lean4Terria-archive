# Package G02-start + sockets S00–S05 — L4 underground spawner, Angry Bones door sounds, B's lighting / item
# actions / projectile pool / weapon numbers / armor draw wired into Session, Combat and Desktop

Claude main session A2, 2026-11-20. **STATUS: FROZEN CANDIDATE.** Frozen replay 84 / 85 (the one other: the declared
gravestone-liquid boundary), caller negatives 9 / 13 detected (4 declared coverage holes, no build failure), full test
and tests-player passed on a workspace equal to the frozen bindings. No commit, nothing deleted. Development history:
`../g02-runtime/NOTES.md` (G02 start), `../socket-runtime/NOTES.md` (S00–S05); the sockets are listed DONE in
`.lake/root-brain/SOCKET-REQUESTS.md`.

## Frozen candidate

| item | value |
|---|---|
| bound build | `../pickup-dust-client/g02-frozen-build/receipt.json` `7c13bf2fb9f991dc…` — 277 modules, 1388 frozen files, no source drift during the build, no unlinked changes (`bound-build-1.log`) |
| tested application executable | `5cb12714f6a2b16e…` |
| replay driver | `replay/Replay.lean` = `../death-runtime/DeathReplay.lean` `595dea1e63959955…`; executable `replay/client-replay` `19863c78dc68321b…`; workspace drift at the replay build: none (`build-replay-1.log`) |
| package sources (= pause hashes, A's COORDINATION entry) | `OriginalSession` `71f07f7de385d331…`, `OriginalCombat` `9d2f96a52795b242…`, `OriginalDesktop` `f22740757770e158…`, `OriginalForest` `c4fc81a2fc8668a6…`, `OriginalForestSpawn` `1a425d2beecf5a96…`, `lakefile.lean` `12b95373758346b9…`, `native/desktop.c` `a25c74dd8fa30852…` |
| released inputs bound (unchanged) | `OriginalUndergroundSpawn` `e117bd32…`, B: `OriginalLightingRuntime` `7deffb87…`, `OriginalPlayerActions` `f4a3c7d4…`, `OriginalProjectiles` `e0a7296b…`, `OriginalPlayerDrawRuntime` `52d3b6a1…` |

## What the package does

- G02 start: `SpawnAnNPC` IL_45d5 below the surface runs the released `OriginalUndergroundSpawn.underground` (day and night)
  and the spider scan/branch; caller facts `worldID`, `savedStylist`, `offensiveToTim`, the season's `Main.halloween`
  (unknown = boundary). Angry Bones door knock (Dig) and DoorOpen legacy sounds draw from the NPC stream when audible.
- S00 `tests-player` exe (lakefile B-ZONE). S01 lighting runtime replaces `lightAt` and the scene clock phase. S02 one
  `Player.hitTile`, pickaxes through `OriginalPlayerActions`, QuickHeal/QuickMana gates. S03 one `Main.projectile` pool
  and ONE ascending `Pool.update` loop, the bow. S04 weapon numbers into melee damage/crit/knockback. S05 armor/hair/body
  draw layers (Desktop only). Every landing point is a B-ZONE; boundaries per socket in `../socket-runtime/NOTES.md`.

## Evidence

- Frozen replay — `client-replay-20261120-221211-29050/` (`replays-frozen-1.log`): **84 of 85.** Not passing:
  `death_lava_coins` (tick 15, declared boundary "gravestone leaving a liquid: splash dust and sound"). Boundary-after-compare
  passes (stream and birth equal, then an actor without an opening update): `night_surface_spawn`, `time_dusk` (update 101,
  zombie variant 189), `night_zombie_contact` (update 38, Granite Elemental 483), `rain_spawn_day` (Gnome 624).
  `luck_contact_bones_long` PASS 400 with 5 NPC-phase sounds incl. Dig + DoorOpen.
- Caller negatives — `negatives.py`, `caller-negatives/results.json`, `negatives-run-2.log`: **9 of 13 detected**, 0 build
  failures. Detected: g02-underground-flag-inverted (MISMATCH t65 luck_cave_scan), g02-offensive-to-tim-undecided (typed stop
  `Stop.unsupported` at t65 where the unedited build passes — a stop, not a value mismatch), g02-door-open-pitch-not-drawn
  (MISMATCH t264 cursor 54/55), s01-enter-map-delay-3 (MISMATCH t1 mapDelay), s02-hit-cache-damage-lost (MISMATCH t23 tile
  active), s03-projectile-stream-not-threaded (MISMATCH t3 UpdateProjectiles cursor), s04-melee-damage-plus-one (MISMATCH t3
  CombatText "5"/"4"), s04-melee-knockback-zero (MISMATCH t3 NPC velocity), s04-melee-crit-always (MISMATCH t3 crit text).
  Declared coverage holes (survivors):
  - `g02-world-id-zero`: `NPC.cavernMonsterType` (from `worldID`) is read only when the underground branch picks a cavern
    monster; no capture reaches that pick (luck_cave_scan and night_zombie_contact choose other branches).
  - `s01-render-now-count-98`: the renderNow marker `renderCount := 99` is observed by none of the compared phase counters
    (the renderNow passes are engine states 0/1 and the ordinary pass follows before the comparison point).
  - `s03-reuse-slot-direction-dropped`: `SetDefaults` keeping `Projectile.direction` matters only for the Guide's arrows;
    no capture in this set shoots Guide arrows into a reused slot.
  - `s04-stab-crit-not-stored`: the only stab weapon in the captures is the unprefixed Copper Shortsword, whose
    `GetWeaponCrit` is 4 = the constant; a prefixed stab weapon is not covered.
- Run 1 of the negatives (`caller-negatives-run1-INVALID/`, `negatives-run-1.log`) is INVALID and kept: the frozen setup JSONs
  still named the live build through the former workspace alias `~/Documents/ChatGPT/Lean4Terria` (237 setups), so mutants
  elaborated against live oleans (5 build failures once a parallel edit changed them). Run 2 elaborates every mutant with a
  per-case setup copy whose import artefacts are frozen files only (asserted). The replay executable was not affected
  (driver elaborated with `LEAN_PATH` = frozen oleans only, linked from the frozen response file). `bound-build.py` now
  rewrites the alias too and refuses a setup that still names a live artefact.
- Full test without `LEAN_CC` on a workspace equal to the frozen bindings (`full-test-source-check.txt`: drift none):
  `lean4terria_test` build + run **pass**, `tests-player` **12 checks passed**, exit 0 (`full-test.log`). The full test is
  not part of the frozen receipt.
- Frozen-file verification after the negatives: 1389 files, 0 mismatches (`frozen-verify-after-negatives.json`).
- Self-verify (re-run of the bound executable after the negatives, on a workspace that by then had A2's EoC wiring edits,
  reported as drift and not part of the executable): 5 / 5 sampled captures reproduce (`verify-rerun.log`,
  `client-replay-20261120-230811-93808/`).

## Not covered

S02 quick keys and the iron/gold/nightmare pickaxes, S03 the bow, S05 the draw layers: no session capture exercises them
(their correctness rests on B's leaf corpora through the same entries; S05 had one visual run). Light values are not
compared (only phase counters). `lk verify` has no adapter for main-session packages: acceptance is Root's review.

## Coverage 2 (main A3, 2026-11-21) — Root's ACCEPT-WITH-NOTES follow-up

Details: `coverage-2/NOTES.md`. Same frozen build and replay executable, frozen-only setups.
- New captures: `run-g02_cavern_spawn-og6h1i7b` (cavern birth 496 compared at update 38, then BOUNDARY-AFTER-COMPARE),
  `run-g02_cavern_spawn_chest-2cv2i15o`, `run-g02_prefixed_stab-nsr0xrv2` (5 Lucky accessories → stab crit 24; the frozen
  replay cannot declare an item prefix). Frozen replay of 85 + 3: 87 / 88 (`client-replay-20261120-234435-38222`; only
  `death_lava_coins`).
- Caller negatives run 3 (`coverage-2/negatives-run-3.log`): **11 / 13 detected**, 0 build failures. Newly detected:
  `g02-world-id-zero` (MISMATCH t38 births [501] vs [496]), `s04-stab-crit-not-stored` (MISMATCH t101 crit text).
- Declared EQUIVALENT (argued in coverage-2/NOTES.md with code/IL references): `s01-render-now-count-98` (renderCount
  overwritten by a constant every lighting pass; vanilla reads the 99 only for TimeLogger), `s03-reuse-slot-direction-dropped`
  (the arrow's first update overwrites the inherited direction from its velocity before the only reader, the NPC hit).
