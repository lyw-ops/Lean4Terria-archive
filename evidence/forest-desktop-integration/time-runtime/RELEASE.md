# Package 3, stage A — full `Main.UpdateTime` caller, housing, achievements

Claude session, 2026-11-19. **STATUS: FROZEN CANDIDATE** — final replay 76 / 81 (the five others: declared boundaries and the
recorded Angry Bones finding), nine earlier cases 9 / 9, caller negatives 7 / 9 by the strict rule, full test
passed (`evidence.sh`, `evidence.log`). No commit, nothing deleted; failed and superseded captures kept.
Design and dev history: `NOTES.md`.

## Frozen candidate

| item | value |
|---|---|
| bound build | `../pickup-dust-client/time-frozen-build/receipt.json` `d1cf17bf…` — 248 modules, 1243 frozen files, no source drift, no unlinked changes |
| tested application executable | `c41a6fe14b469558…` |
| replay driver | `replay/Replay.lean` (copy of `../death-runtime/DeathReplay.lean` as built) `948c1489…`; executable `replay/client-replay` `57df0712…`; workspace drift at the replay build: none |
| released inputs (unchanged) | `OriginalWorldTimePhase` `6f4168ac…` (+ submodules), `OriginalForestClock` `b82bef5c…`, `OriginalWorldWeather` `19377fc6…`, `OriginalSlimeRain` `32057b6f…` |
| new | `OriginalTimeCaller` `8bc6cca6…`; `OriginalHousing` `2aff15d9…` (transcription delegated to a subagent of this session, IL-cited, accepted by the native captures below); `OriginalHousingTables` `42adec1a…` (generated from the native survey by `gen_housing_tables.py`) |
| changed | `OriginalSession` `702b9f1a…`, `OriginalForest` `c4447873…`, `OriginalWorld` `eddd402b…` (header reads the bytes it skipped; no position change), `OriginalDesktop` `86b40d0a…` (`--achievements PATH`: the application's own profile; the original's profile is never read) |

## Evidence

- Final replay — `client-replay-20261119-200059-87627/` (`replays-frozen-1.log`): **76 of 81 pass.** Not passing:
  `death_lava_coins` (gravestone leaving a liquid, boundary), `night_zombie_contact` (spawner boundary at 38),
  `night_surface_spawn` and `time_dusk` (night spawn below the surface at 49, boundary), `luck_contact_bones_long`
  (`MISMATCH tick 264 UpdateNPCs cursor`: Angry Bones AI with a dead player, finding). All seven time captures
  otherwise pass: `time_day_life120` 300, `time_dawn` 120 (StartDay, `YOU_CAN_DO_IT`), `time_census`,
  `time_census_town`, `time_census_house` (QuickFindHome re-scores the home, `NO_HOBO`),
  `time_census_house_broken` (Guide becomes homeless) 30 each; `time_dusk` equal through StartNight to 48.
- Caller negatives — `negatives-run-1.log`, `caller-negatives/results.json`: **7 of 9 detected** (MISMATCH).
  Not counted by the strict rule (MISMATCH or a declared boundary, different from the unedited run):
  `dawn-calendar-missing` and `dusk-log-grid-missing` — each run stopped at update 11 on the session's own
  `UpdateTime callee … not ported` stop (checkXmas / scanMysticLogs suspended instead of inline), which is a
  divergence from the unedited run but neither a MISMATCH nor a declared boundary.
- Nine earlier cases on this freeze (`regression-nine-cases.log`): **9 of 9 pass.**
- Full test without `LEAN_CC` on a workspace equal to the frozen bindings (`full-test-source-check.txt`: drift
  none): **passed, exit 0** (`full-test.log`).
- Dev regression of the same 81 captures (`dev-all-1.log`): 76 / 81, the same five.

## Boundaries

Bestiary completion (census continues, town table / priority marked unknown); the desktop's profile
achievements before `--achievements`; travelling merchant / homeless NPC callees; Eye / mech / Deerclops natural
spawns; meteors; invasions; slime-rain actors; Moon Lord countdown; taxes; mystic-log fairies; the cultist ritual
after Golem; nightfall after the Eye (`Skyblock.noAltars`); Skyblock worlds; creative time power; DD2 events.
Outer weather is still the legacy dry stage (rain frame, drop updates, water dust and drawing are the next package).
