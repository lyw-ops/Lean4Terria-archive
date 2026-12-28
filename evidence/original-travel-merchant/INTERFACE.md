# OriginalTravelMerchant — caller contract (desktop 1.4.5.8)

Files: `Lean4Terria/OriginalTravelMerchant.lean`, `OriginalTravelMerchant/{Model,Tables,TileTables}.lean` (Tables/TileTables generated, never edit). Imports `UnifiedRandom` and Std only.
Evidence: `RELEASE.json`, `replay-5.log`, `controls/results.json`, `source-sha256.json`.

- `setupTravelShop (ctx : ShopContext) rng : ShopResult` — `Chest.SetupTravelShop()`: flags, expert mode, players' luck in; `Main.travelShop` (40 ints) and the stream out. `getGoodWorld` counts as expert.
- `spawnTravelNPC world npcs rooms players tiles rng (newNpcDrawsOverride := none) : SpawnResult` — `WorldGen.SpawnTravelNPC`: `{rng, shop?, birth?}`. `birth` is the `NPC.NewNPC(368, x, y, start 1, target 255)` request plus the fields written after it (home tile, homeless = true, netUpdate = true, direction) and the arrival broadcast; the returned `rng` already includes the NewNPC draws (2, or 3 when `flags.getGoodWorld`). Place the NPC in the first free slot yourself.
- `unspawnTravelNPC npcs players : UnspawnResult` — `WorldGen.UnspawnTravelNPC`: index of the merchant to deactivate (`active = false`, `life = 0`, broadcast), none when a player sees it. No random numbers.
- Inputs: `SpawnWorld` (eclipse, dayTime, invasion, worldSurface, world size, flags), `Npc` (type, active, townNPC, homeless, home tile, `Entity.Center`), `Rooms` (`TownManager.SetRoom` pairs), `PlayerBox`, `TileMap` (window of existing tiles + overrides + `nulls`).
- Building blocks: `rollLuck`, `highestLuck`, `adjustSlotRarities`, `canAdd`, `addToShop` (item 3637 draws `Next(6)`), `solidTile`, `solidTiles`.
