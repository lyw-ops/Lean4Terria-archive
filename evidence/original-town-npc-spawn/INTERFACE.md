# OriginalTownNpcSpawn — caller contract (desktop 1.4.5.8, Classic, single player)

File: `Lean4Terria/OriginalTownNpcSpawn.lean` (one file). Imports `UnifiedRandom`, `OriginalHousing`,
`OriginalHousingTables`, `OriginalWorldTimePhase` (read only; nothing in them is changed or re-stated).
Evidence: `RELEASE.json`, `replay.log`, `controls/results.json`, `il/`.

## Where the original calls these (A wires them)

| Original call site | Lean entry | Notes |
|---|---|---|
| `Main.UpdateTime` IL_0b42 → `UpdateTime_SpawnTownNPCs()` | `runCensus` | drives `OriginalWorldTimePhase.spawnTownNpcs` and answers its three callees; or keep using the phase's own suspension protocol and call `OriginalHousing.quickFindHome` / `newNPC ctx 37 0` yourself |
| `WorldGen.UpdateWorld` IL_013f (every world update, before the tiles) | caller sets `Context.npcSpawnPeriod := 20 * GetWorldUpdateRate()` | `GetWorldUpdateRate() = min(Main.desiredWorldTilesUpdateRate, 24)`, 0 under the journey "freeze" power |
| `WorldGen.UpdateWorld` IL_0148 | `updatePrioritizedTownNPC` | then |
| `WorldGen.UpdateWorld` IL_014d | `checkForHousesNearAPlayer ctx frame` | draws 2 values per try (up to 300 tries) from `Main.rand` **every world update** |
| `WorldGen.UpdateWorld_OvergroundTile` IL_1320 / `UpdateWorld_UndergroundTile` IL_1622 (every random tile update, after the tile's own work) | `trySpawningTownNPC ctx x y` | one call per updated tile; most calls only bump `npcSpawnDelay` |

## API

```lean
structure Slot   { npc : OriginalHousing.Npc, lookForHomeTimeout, spawnSlotProtected, canBeReplacedByOtherNPCs, direction, netUpdate }
structure Statics{ room : OriginalHousing.RoomState, townNPCCanSpawn : Array Bool (697), prioritizedTownNPCType, npcSpawnDelay,
                   currentlyTryingToUseAlternateHousingSpot, lastFoundHouse, unlocks : Unlocks, rng : UnifiedRandom (Main.rand) }
structure Context{ world : OriginalHousing.World, invasionType, eclipse, npcSpawnPeriod, rooms (TownRoomManager pairs, list order),
                   isTownPet, searchSpawnSlotsInReverse, cannotSpawnInSlot0 (NPCID.Sets), npcIdCount := 697, getGoodWorld,
                   players : Array PlayerBox (slot order), extraSlotType (Main.npc[200].type), newNpc := standardNewNpc,
                   sWidth 1920, sHeight 1200, safeRangeX 62, safeRangeY 39 }
structure Sim    { st : Statics, slots : Array Slot (Main.npc[0..199]), births : Array Birth, effects : Array Effect }
abbrev S := StateT Sim (Except String)

trySpawningTownNPC        : Context → Int → Int → S (Option Int)     -- WorldGen.TrySpawningTownNPC; some r = SpawnTownNPC's result
spawnTownNPC              : Context → Int → Int → Bool → S Int        -- WorldGen.SpawnTownNPC (0 no room, 1 arrival, 2 moved in, 3 occupied, 4 no slot, 5 nothing to spawn)
checkForHousesNearAPlayer : Context → Frame → S (Option (Int × Int × Int))   -- the tile tried and SpawnTownNPC(x, y, false)'s result
updatePrioritizedTownNPC  : S Unit
runCensus                 : Context → OriginalWorldTimePhase.State → OriginalWorldTimePhase.Context → CensusInputs → S OriginalWorldTimePhase.State
-- building blocks
newNPC (ctx) (type) (start := 1) : S Nat      -- NPC.NewNPC slot part + measured draws; Main.maxNPCs (200) when no slot
getAvailableNPCSlot, isThereASpawnablePrioritizedTownNPC, findNPCLookingForHome, isRoomConsideredAlreadyOccupied, anyNPCs, hasRoom, hasRoomQuick
```

* A `Birth` is one `NPC.NewNPC(source, X, Y, type, start, 0,0,0,0, 255)` that found a slot: `slot`, `type`, `X`/`Y`
  (pixels; the NPC's `Bottom`), and the fields written after it (`homeTileX/Y`, `direction`). The new slot already
  holds the measured `NewNPC` defaults (`active`, `townNPC`, `homeless = false`, `netUpdate = true`,
  `spawnSlotProtected = 2`, `housingCategory`). The caller copies `X - width/2`, `Y - height` into its own NPC
  record and runs that type's `SetDefaults` for everything else (life, size, AI…). The Old Man of the census is a
  `Birth` too (`X = dungeonX*16+8`, `Y = dungeonY*16`, start 0, home = dungeon).
* `Effect`s, in call order: `arrived slot` (the "has arrived" chat line), `progressionEvent 8|18`, `worldSync`
  (`NetMessage.SendData(7)` after the Truffle), `realEstateCheck` (`CheckAchievement_RealEstateAndTownSlimes`).
* `Statics.room` is the `WorldGen` room statics shared with `OriginalHousing` (`QuickFindHome`, `StartRoomCheck`,
  `ScoreRoom` …): keep ONE copy per world and thread it through every caller, census included.
* `townNPCCanSpawn`, `prioritizedTownNPCType`, `Main.rand` are shared with the census (`OriginalWorldTimePhase.State`
  `townCanSpawn`, `prioritizedTown`, `world.random`): `runCensus` copies them in and back; if you drive the phase
  yourself, do the same.
* `Context.world.tables.tileSolid` as it is before the call (tile 379 is solid already in 1.4.5.8; the original forces
  it anyway and so does this module).
* Unlocks set on a first arrival: `unlockedMerchantSpawn` (17), `Nurse` (18), `ArmsDealer` (19), `Demolitionist` (38),
  `Truffle` (160), `DyeTrader` (207), `PartyGirl` (208), `Princess` (663), `SlimeGreen` (678). The census reads them
  back through `OriginalWorldTimePhase.Progress.unlocked`.

## Not covered (typed boundaries)

* `NPC.NewNPC` internals after the slot: `SetDefaults`, the given name and variation (their draw counts are modelled
  per type from a native survey: 2; Old Man / Santa 0; cat, dog, bunny 3; +1 `Next(3)` roll in a getGoodWorld world),
  `OnSpawn`, `WetCollision`. Writes into `Main.npc[200]` (no free slot and `npc[200]` already of that type) throw.
* `GetAvailableNPCSlot` start 0 with `CannotSpawnInSlot0` is implemented; `FromNetId` is the identity (positive ids).
* Multiplayer (`netMode` 1/2), journey powers, `moveRoom` / the housing UI (other `SpawnTownNPC` callers), and
  `IsThereASpawnablePrioritizedTownNPC_Old` are outside.
* `IsRoomConsideredAlreadyOccupied` (result 3) is transcribed but practically shadowed by `ScoreRoom`'s occupancy test
  for the same type and spot; no capture reaches it (see RELEASE.json `equivalentMutants`).
