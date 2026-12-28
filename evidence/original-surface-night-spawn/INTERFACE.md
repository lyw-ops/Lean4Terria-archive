# OriginalSurfaceNightSpawn — caller interface

Formal file: `Lean4Terria/OriginalSurfaceNightSpawn.lean` (new; imports only `Init`, so
`OriginalForestSpawn` can import it without a cycle). Namespace
`Lean4Terria.OriginalSurfaceNightSpawn`. Evidence: `REPORT.md`. Desktop 1.4.5.8 `d52c7ea7…3e0`.
Early source hash (interface stable): `8f766723…`; released `e84a84eb…` (only `select` made private). RELEASE.json binds it.

## Entry and preconditions

`surfaceNight ops ctx : m (Except Stop Outcome)` is `Spawner.SpawnAnNPC` from **IL_45d5**, i.e.
exactly where `OriginalForestSpawn.spawnAnNPC` today stops with `IL_4635: night` (after
`if p.zoneDungeon then return ← dungeonSpawn …`). Call it when ALL of:
- the caller already ran SpawnAnNPC IL_0000‥IL_45d4 as `OriginalForestSpawn` does (identical by
  day and night in the CIL), including the ONE `GetZombieSettings` draw `Next(7)` at IL_0009
  (site `Spawner::GetZombieSettings IL_0016`) — do NOT draw it again;
- `Spawner.spawnFriendly` is false (friendly spawns use `friendlyBranch`) and `ZoneDungeon` false;
- `Main.dayTime` is false and `y ≤ Main.worldSurface` (else the leaf returns a boundary).

`zombieSettings family playerHasStartingHealth numberOfActivePlayers` turns that draw into
`ZombieSettings` (`GetZombieSettings` with `Skyblock.lowTiles` off). `playerHasStartingHealth` =
`!(player.statLifeMax > 100)` (base max life, `SetSpawnFlags` IL_035f); `numberOfActivePlayers` =
`Main.CurrentFrameFlags.ActivePlayersCount` when the Spawner was constructed. Torch-zombie
denominator: `max 2 (5 − n/2)` with starting health, else 12.

## `Ops m` — performed immediately, in request order, on the caller's real state

| field | original call |
|---|---|
| `next site max` | `Main.rand.Next(max)` (the stream `NPC.SpawnNPC` swapped in) |
| `nextRange site a b` | `Main.rand.Next(a, b)` |
| `rollLuck site range` | `Spawner.RollLuck` = `Luck.RollLuck(Spawner.luck, range)` (released `OriginalForestSpawn.rollLuck`) |
| `rollOnlyBadLuck site range` | `Spawner.RollOnlyBadLuck` (released `OriginalForestSpawn.rollOnlyBadLuck`) |
| `countNPCs t` | `NPC.CountNPCS(t)` at that moment |
| `anyHelpfulFairies` | `NPC.AnyHelpfulFairies()` at that moment |
| `spawn site birth` | `Spawner.SpawnNPC(x, y, type, 0, 0, 0, ai2, 0, 255)` → `NPC.NewNPC` NOW, then `TargetClosest(true)` if `birth.targetClosest` |

Multiple births (fireflies; small + base Demon Eye) are separate `spawn` requests interleaved with
the following rolls exactly as the CIL orders them; the caller's allocator runs between them.
Natively no `NewNPC` of these types consumed the stream (REPORT), but the contract is the callee.

## `Context`

Spawn tile `x y tileType wallType`, `wallAtTile` (`Main.tile[x,y].wall`), `worldSurface`,
`rockLayer`, `maxTilesY`, `dayTime`, `Spawner.waterTile`, `Spawner.livingTree`, `Spawner.raining`,
`Spawner.fairyLog`, `Main.moonPhase`, `Main.halloween`, `Main.xMas`, `Main.expertMode`,
`NPC.TooWindyForButterflies`, `NPC.fireFlyChance`, `NPC.fireFlyMultiple`,
`TileID.Sets.IcesSnow[tileType]`, `Spawner.ZoneCorrupt/ZoneCrimson`, `settings`, and `offFlags`
(must all be false: hardMode, bloodMoon, snowMoon, pumpkinMoon, eclipse, remixWorld,
tenthAnniversaryWorld, Skyblock.lowTiles, ZoneGraveyard, ZoneMeteor, ZoneSnow, ZoneJungle,
ZoneLihzhardTemple, DD2 Old One's Army zone, sandstorm zone, spawnFriendly, ZoneDungeon).

## Results

`Outcome.spawned births` (already performed through `spawn`) or `.nothing site`;
`Stop.boundary site why` for: daytime, below-surface tile, any `offFlags`, the (surface-unreachable)
fairy spawn, mushroom / jungle / hive / temple / crimson / corruption tiles, hive wall 86, the
corruption zone. Nothing after a `Stop` was drawn beyond what the original also drew up to that site.
