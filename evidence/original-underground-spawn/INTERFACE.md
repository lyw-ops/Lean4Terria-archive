# OriginalUndergroundSpawn — caller interface

Formal file: `Lean4Terria/OriginalUndergroundSpawn.lean` (new; imports only the released
`Lean4Terria.OriginalSurfaceNightSpawn`, which imports only `Init`, so `OriginalForestSpawn` can import
it without a cycle). Namespace `Lean4Terria.OriginalUndergroundSpawn`. Evidence: `REPORT.md`.
Desktop 1.4.5.8 `d52c7ea7…3e0`. The released source hash is in RELEASE.json (`formalSource`).

It reuses the released night types: `OriginalSurfaceNightSpawn.Birth`, `Stop`, `Outcome`, and its
`Ops` record, extended by one field.

## Three entries, in the original's order

| entry | original code | where the caller calls it |
|---|---|---|
| `spiderScan ops spider : m Bool` | `SetSpawnFlagsForChosenTile` IL_0312 … IL_03f2 | in place of today's `IL_0319: spawn tile below the rock layer` stop, right after the marble / granite scan; returns `Spawner.spawnSpider` |
| `spiderBranch ops spider spawnSpider : m (Option Outcome)` | `SpawnAnNPC` IL_107e … IL_11c9 | in place of today's `IL_1091: spider wall` stop (after Next(7), the living-tree wall and bartender tests); `none` = not entered, go on |
| `underground ops ctx : m (Except Stop Outcome)` | `SpawnAnNPC` IL_45d5 … end, tile below the surface, DAY OR NIGHT | where `spawnAnNPC` reaches IL_45d5 (after the dungeon branch) and `y > Main.worldSurface`: at night instead of `surfaceNight` (whose `IL_462b` boundary this replaces), by day instead of the current dirt-layer code (it is a superset: it adds the fairy, the cavern layer and the underworld boundary) |

After `spiderScan` the rest of `SetSpawnFlagsForChosenTile` draws nothing for a tile below the rock
layer (the desert scan needs `y < rockLayer`, remix / dual-dungeon are off).

Below the surface, day and night differ only in two wall tests (living-tree gnome IL_7506, gnome
IL_00a6), which `underground` takes from `ctx.dayTime`. The surface night, pumpkin-moon and eclipse
blocks are skipped (IL_462b / IL_5de0 / IL_706d).

## `Ops m` — performed immediately, in request order, on the caller's real state

The released night `Ops` (`next`, `nextRange`, `rollLuck`, `rollOnlyBadLuck`, `countNPCs`,
`anyHelpfulFairies`, `spawn`) plus `anyNPCs t` = `NPC.AnyNPCs(t)` at that moment.

`spawn site birth` is `Spawner.SpawnNPC(x, y, type, 0, 0, 0, ai2, 0, 255)` NOW: its own
`RollLuck(180)` pinky roll when `NPCID.FromNetId(type) == 1`, then `NPC.NewNPC`, then
`TargetClosest(true)` if `birth.targetClosest` (the fairy).
**Caller fact:** the running original's `FromNetId` is 1 for net IDs **1, −3, −4, −5, −6, −7, −8, −9, −10**.
Today's `OriginalForestSpawn.spawnOne` list misses −6 (Black Slime, born here in the cavern), −5 and −4.
`NewNPC(453)` (Skeleton Merchant) runs `GiveTownUniqueDataToNPCsThatNeedIt`; in the corpus it drew
nothing from the stream (11 births, stream exact).

## `Context` (for `underground`)

| field | source |
|---|---|
| `x y tileType wallType` | `SpawnAnNPC` arguments |
| `wallAtTile` | `Main.tile[x, y].wall` |
| `worldSurface rockLayer maxTilesY dayTime` | `Main` |
| `waterTile livingTree noWorms` | `Spawner` fields (as today) |
| `underGround` | `Spawner.underGround` = `!(y > rockLayer)` (SetSpawnFlagsForChosenTile IL_02d6, remix off) |
| `nearMarble nearGranite` | the marble / granite scan the caller already transcribes (IL_006f … IL_02d1) |
| `offensiveToTim` | `SetSpawnFlags` IL_0372: `GetEffectiveArmor(1).type` is 4256 or 1282‥1287 and `GetEffectiveArmor(0).type != 238` |
| `zoneShadowCandle` | `Spawner.ZoneShadowCandle` (= `player.ZoneShadowCandle`) |
| `fairyLog halloween expertMode` | `Spawner.fairyLog`, `Main.halloween`, `Main.expertMode` |
| `goldCritterChance` | `NPC.goldCritterChance` |
| `cavernMonsterType a b` | `NPC.cavernMonsterType[a, b]` (a < 2, b < 3), set per world by `NPC.SetWorldSpecificMonstersByWorldID()` from `Main.worldID`; values seen: 494‥506. Only the cavern layer reads it. |
| `offFlags` | must all be false: hardMode, remixWorld, tenthAnniversaryWorld, bloodMoon, eclipse, Skyblock.lowTiles, ZoneSnow / Jungle / Corrupt / Crimson / Hallow / Glowshroom / Graveyard / Meteor / LihzhardTemple / Dungeon, OOA, sandstorm, spawnFriendly |

`gnomeChance` is `GetGnomeChance()` = 10 (lowTiles / remix off).

## `SpiderContext` (for `spiderScan` / `spiderBranch`)

`x y`, `wallAt i j` = `Main.tile[i, j].wall`, `pX pY` (`Spawner.pX / pY`), `rockLayer`, `maxTilesX`,
`maxTilesY`, `underworldLayer` = `Main.UnderworldLayer` = `maxTilesY - 200` (checked natively),
`zoneDungeon`, `invaders`, `deeperThanRockLayer` = `!(y < rockLayer)`, `waterTile`, `savedStylist`
(`NPC.savedStylist`). `CheckToSpawnSpider` is taken as true (not-the-bees + FTW worlds are off).

## Results

`Outcome.spawned births` (already performed through `spawn`) or `.nothing site`; `Stop.boundary site why`
for: any `offFlags`, a surface tile (`IL_706d`), jungle tile 60 (`IL_7e7f`), hive tile 225 (`IL_82ba`),
hive wall 86 (`IL_87b3`, before its `Next(8)`), crimson tiles 199/200/203/234/662 (`IL_909a`),
corruption tiles 23/25/112/163/661 (`IL_9447`), the underworld rows `y > maxTilesY − 190` below the
rock layer (`IL_bb5b`). Nothing after a `Stop` was drawn beyond what the original also drew up to that
site (checked: the model's draws are a prefix of the original's in every boundary case).

Ordinary, NOT boundaries (verified): mushroom grass 70 below the surface, temple tiles without the
temple zone, 22 / 204 without their zones, hallow and ice tiles before hardmode, marble / granite.

## Original quirk kept

IL_ca32: expert armed skeletons test `Next(4) != 0` three times on the same value, so only 449 (on 0)
and 452 (otherwise) are reachable; 450 / 451 never spawn here.
