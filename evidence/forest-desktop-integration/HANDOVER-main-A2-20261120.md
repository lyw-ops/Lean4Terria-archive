# Main A2 checkpoint (Claude, 2026-11-20 ~22:40)

Start df (KiB avail, /System/Volumes/Data): 520394056 (g02-release/df-start-kib.txt).
Scripts repointed from ~/Documents/ChatGPT/Lean4Terria to ~/Lean4Terria: pickup-dust-client/build-replay.sh,
g02-runtime/dev-all.sh, death-runtime/run-dev.sh, death-runtime/dev-replay.sh.

## Freeze G02-start + S00–S05 (g02-release/)
- bound build pickup-dust-client/g02-frozen-build (277 modules, no drift), replay g02-release/replay (drift none),
  frozen replays client-replay-20261120-221211-29050: 84/85 (only death_lava_coins, declared boundary).
- full test + tests-player on an undrifted workspace: pass (full-test.log, full-test-source-check.txt).
- caller negatives run 2: 9/13 (4 declared holes), run 1 INVALID (frozen setups named live oleans via ~/Documents alias;
  bound-build.py now rewrites the alias). RELEASE: g02-release/RELEASE.md (FROZEN CANDIDATE). COORDINATION entry written.

## B-ZONEs
S03/S04 already open; S06 (potionbuffs-state/-air/-dispatch/-update) and S08 (bossspawner-dispatch) opened in
OriginalSession.lean; SOCKET-REQUESTS updated; Root notified.

## Integrations
- EyeOfCthulhu: delegated to a subagent; notes → eoc-wiring/NOTES.md (natural spawn callee, actor kind, death, State.placeEyeOfCthulhu, draw).
- TownNpcSpawn, WiringSwitches: not started. Facts: session has no WorldGen.UpdateWorld / world Main.rand stream
  (TownNpcSpawn per-tick checkForHousesNearAPlayer needs one); census callee in State.advanceTimeCaller already does
  quickFindHome + ad-hoc spawnOldMan → runCensus would replace it. Wiring: right-click path = lookForCandleInteractions
  (OriginalSession ~2114), Tile has wires/actuator/actuated; reframe via adoptTerrain.

## Update ~23:30
- native/desktop.c: B-ZONE bow-use-voice (Item_5) added for B3, syntax-checked, NOT yet built into the app.
- State.placeEyeOfCthulhu landed (EoC subagent); B3 wires it in its zone.
- A open item (B2 report): ItemCheck draws Main.rand Next(3) (revolverCritChanceBonus) on every call; session only on the bow path.
- Remaining for a successor: verify EoC wiring report (eoc-wiring/NOTES.md, dev regression must stay 84/85);
  TownNpcSpawn (census runCensus; UpdateWorld per-tick parts need a world Main.rand owner); WiringSwitches (lever/switch
  right-click via lookForCandleInteractions + adoptTerrain); data assessment per LEAFKIT 6.5 for this task's dirs.
