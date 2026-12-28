# main-a3 wiring: TownNpcSpawn per-tick + census, WiringSwitches (lever / switch right-click)

Claude main session A3, 2026-11-20/21. **STATUS: DEV — not frozen.** No commit, nothing deleted.
Edited (A-owned, outside every B-ZONE): `Lean4Terria/OriginalSession.lean`, `Lean4Terria/OriginalDesktop.lean`.

## TownNpcSpawn (`OriginalTownNpcSpawn`, released leaf, unchanged)

- Census (`Main.UpdateTime_SpawnTownNPCs`, through the existing `OriginalTimeCaller` callee): the Old Man's
  `NPC.NewNPC(..., 37, Start 0)` now picks its slot with `OriginalTownNpcSpawn.newNPC` (`GetAvailableNPCSlot` with the
  surveyed `SearchSpawnSlotsInReverse` / `CannotSpawnInSlot0`, `spawnSlotProtected` from `combat.protectedSlots`)
  instead of `combat.firstSpawnSlot`. Same slot whenever the first pass finds one; the leaf's second pass
  (`canBeReplacedByOtherNPCs`) is never true for a session actor. A "for the worthy" world is a typed error (NewNPC's
  `getGoodWorld` roll needs the census Main.rand, which the callee is not given). QuickFindHome stays on
  `OriginalHousing.quickFindHome` with the ONE threaded `state.housingRoom` (the interface's allowed alternative to
  `runCensus`: the phase's own suspension protocol + `newNPC ctx 37 0`).
- Per tick (`State.updateWorldGenTown`, at `UpdateWorld_WorldGenAndInvasion` right after UpdateTime):
  `WorldGen.UpdatePrioritizedTownNPC` runs exactly through the leaf and writes `phase.prioritizedTown`, which the
  next census reads (it reads no random).
- **Not run, with a named boundary instead (`State.worldGenBoundaries`, printed once each by Desktop):**
  `CheckForHousesNearAPlayer` (IL_014d) and `TrySpawningTownNPC` (after each random tile update). Reason, from the IL:
  `DoUpdateInWorld_Inner` IL_01bb wraps `UpdateWorld_WorldGenAndInvasion` in `Main.SwapRandom("UpdateWorldGen")`, and
  `WorldGen.genRand` is `Main.rand` (`WorldGen.get_genRand` IL_0000). The same stream is drawn by `Wiring.UpdateMech`,
  `TileEntity.PerformUpdates`, `SpawnStormLightning` before IL_014d and by every random tile update
  (`UpdateWorld_OvergroundTile` / `UpdateWorld_UndergroundTile`, not transcribed) after it. The recorder does not
  record that stream either (`candlelib.STREAMS` has no `UpdateWorldGen`). So there is no owner of it: after the first
  world update its state is unknown. The boundaries name exactly when an outcome could be seen:
  - a house wall (`Main.wallHouse`) inside the 300-try rectangle (player centre tile ± MaxWorldViewSize/32, clamped
    10 inside the world): SpawnTownNPC(x, y, false) and the room statics it moves are not run;
  - a homeless town NPC: `lookForHomeTimeout` is not tracked (taken as 0);
  - a homeless town NPC or any `townNPCCanSpawn` flag: a town NPC may arrive or move in after a random tile update.
- To make these exact later: an owner for `WorldGen.UpdateWorld` (the random tile updates and everything they draw),
  or, for replays only, recording `UpdateWorldGen` per row and declaring it into the session (a test-only input).

## WiringSwitches (`OriginalWiringSwitches`, released leaf, unchanged)

- `State.useSwitch`, called from `lookForCandleInteractions` when the candle leaf's `look` made no edit (its
  attempt / release flags are already set): TileInteractionsMouseOver for Lever 132 / Switch 136 (`noThrow = 2`,
  `cursorItemIconEnabled`, icon 513 / 538, IL_164d..1699 of `Player.TileInteractionsMouseOver`), and
  TileInteractionsUse IL_0204..0283: on `tileInteractAttempted && releaseUseTile`, `Wiring.HitSwitch(x, y)` through
  the leaf on the UpdatePlayers stream (`state.itemRandom`), then `tileInteractionHappened` (IL_2911).
  `SendData(59)` is a no-op in single player. Terrain is adopted with no extra reframing (the leaf frames levers and
  switches itself).
- Named boundaries (`State.wiringBoundaries`, printed once by Desktop): the leaf's `unsupported` (the press is then
  not applied), `Liquid.AddWater` requests, and an ordinary block that would need its atlas frame recomputed after
  actuation. The Mech sound (type 28) goes to `switchSounds`; Desktop submits it, and until native/desktop.c has a
  Mech voice the backend refuses it, reported on stderr. `mechPlaying` (backend fact) is false: Desktop does not query
  the backend yet.
- Not verified end to end: no session capture presses a lever (the leaf's own native corpus covers HitSwitch).

## Evidence

- `build-session-1.log`, `build-desktop-1.log`: both modules build.
- Dev regression / full test / tests-player: `chain-1.sh` → `dev-build-1.log`, `dev-all-1.log` (85 captures from
  `captures-3.txt` = `../g02-runtime/captures-2.txt` with the former `~/Documents/ChatGPT` alias replaced by the repo
  path), `full-test-1.log`.

## Results (chain-1, 2026-11-20 23:37–00:0x)

- Dev build: app via scripts/build-macos.sh (now includes the native bow-use-voice Item_5 B-ZONE) + dev replay driver,
  exit 0 (`dev-build-1.log`).
- Dev regression `dev-all-1.log`: **84 / 85**; the only one not passing is `death_lava_coins` (declared boundary,
  gravestone leaving a liquid), the same as B3's 23:18 run and the G02 freeze. Covers S09 + native Item_5 + A3 wiring.
- Full test `full-test-1.log`: `lean4terria_test` passed, `tests-player` 12 checks passed, exit 0.
