# OriginalHomelessNpc — caller contract (desktop 1.4.5.8, leafkit/1)

File: `Lean4Terria/OriginalHomelessNpc.lean`; imports `OriginalTravelMerchant` (TileMap, PlayerBox, solidTile/solidTiles, TileTables),
`OriginalHousing` + `OriginalHousingTables` (read only) and `UnifiedRandom`. The replay driver (`Replay.lean`) also imports
`OriginalTownNpcSpawn` to run `WorldGen.SpawnTownNPC` before the call (not a dependency of the module).
Evidence: `RELEASE.json` (leafkit/1), `REPORT.md`, `captures/main-{arm64,x86_64}-*/`, `negatives/n1/results.json`.
The pre-leafkit release (.NET 8 host, legacy adapter) is kept in `legacy-release/` for history only.

## Entry points

- `gatesOpen w npcs : Bool` — the gates of `WorldGen.SpawnHomelessNPC` before it calls `WorldGen.SpawnTownNPC(LastFoundHouse, true)`.
  Only when `true` does the original make that call; run it (`OriginalTownNpcSpawn.spawnTownNPC ctx lastFoundX lastFoundY true`) only then.
- `spawnHomelessNPCHoused w npcs players tiles townSpawn rng house room slotFor : Except String (SpawnResult × RoomState)` —
  **use this one in a real world.** `WorldGen.SpawnHomelessNPC` with `QuickFindHome` run by `OriginalHousing.quickFindHome` on
  `house` (`OriginalHousing.World`) and the shared `WorldGen` room statics `room` (thread ONE `RoomState` through
  `OriginalTownNpcSpawn` and this call; the updated one is returned).
  - `townSpawn`: `.notSpawned` when `SpawnTownNPC` returned 0 (it touched nothing and drew nothing; `room` then is the state after
    that call), `.spawned rngAfter` when it returned 1 (an arrival): the call then returns `{rng := rngAfter, timeout := 54000, birth := none}`
    and the arrival's slot/stream/effects are the caller's (already in its `Sim`). Results 2–5 of `SpawnTownNPC` change the NPC
    array without a birth: not supported, refuse them in the caller.
  - `slotFor type`: the `Main.npc` slot `NPC.NewNPC(…, type, 1, …)` takes (`OriginalTownNpcSpawn.getAvailableNPCSlot ctx type 1`).
  - `birth` (`Birth`): slot, type, x/y (pixels: `spawnX*16`, `spawnY*16`: NewNPC's X, Y), `homeTileX/Y`, `homeless`,
    `homelessDespawn` **after QuickFindHome** (it clears both and moves the home when it finds a free valid room),
    `progressionEvent` (QuickFindHome raised `AchievementsHelper.NotifyProgressionEvent(8)`), `direction`, `announcement`
    (`Main.rand.Next(6)` variant). `netUpdate` is always set. `rng` already includes the NewNPC draws (2; 3 for the pets
    637/638/656; +1 in a `getGoodWorld` world) and the announcement draw. `timeout` is `WorldGen.homelessSpawnTimeout` afterwards.
  - Side effects the caller must perform, in this order: `AchievementsHelper.NotifyProgressionEvent(8)` iff `birth.progressionEvent`
    (raised inside QuickFindHome), then `ChatHelper.BroadcastChatMessage(NetworkText.FromKey(announcementKey birth, npc.GetFullNetName()), ChatColors.NPCTravel)`.
  - A refusal (`Except.error`) is `OriginalHousing`'s explicit model of a native NullReferenceException (the room flood reached a
    tile with no `Tile` object); the native run also throws there (and has broadcast nothing).
- `announcementKey birth : String` — `Announcement.HomelessArrived_<announcement>` while the newcomer is still homeless, else
  `Announcement.HasArrived` (IL_0806..0854). Verified against the broadcast key recorded natively.
- `spawnHomelessNPC w npcs players tiles townSpawn rng : SpawnResult` — same without the housing world: `QuickFindHome` is
  assumed to keep the home. Valid only where no room check can succeed around the home tile; otherwise use the Housed entry.
- `spawnHomelessNPCStart` / `spawnHomelessNPCFinish` — the two halves around `QuickFindHome` (`Pending`, `Quick`), for callers that
  run their own housing code.
- `unspawnHomelessNPC npcs players : UnspawnResult` — `WorldGen.UnspawnHomelessNPC`: `cleared` = NPC whose `homelessDespawn` is
  reset, `removed` = NPC to deactivate (`active = false`, `life = 0`, broadcast `unspawnAnnouncementKey` = `LegacyMisc.35`,
  `NetMessage.SendData(23)`). No random numbers, no progression events.
- `anyHomeless npcs` — `WorldGen.FindAnyHomelessTownNPC(true) != -1`.

## Not covered / known limits
- prioritized type 160 (Truffle): excluded (its `QuickFindHome` needs the mushroom-biome scans; the headless host crashes); 37 / 142 not exercised.
- `NPC.NewNPC` internals beyond the measured draw counts; the localized announcement text (only the key is compared).
- See `REPORT.md` for the declared equivalences / holes of the negative controls.
