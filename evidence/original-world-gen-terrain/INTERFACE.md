# OriginalWorldGenTerrain — interface for Main (leaf, NOT integrated)

Module `Lean4Terria/OriginalWorldGenTerrain.lean`, namespace `Lean4Terria.OriginalWorldGenTerrain`.
Imports only the pinned released `Lean4Terria.OriginalWorldGenPlan` (`53131eff…`), which provides
`UnifiedRandom` and `GenerationProgress`. No session or caller uses it yet; wiring it in is Main's job.

Native identity: desktop 1.4.5.8 `Terraria.exe` `d52c7ea7…03e0`, verified inside the shipped Mono
6.13 (arm64 and x86_64). Tokens:
* `WorldGen.TileRunner` 100668338, `PlaceWall` 100668324, `SquareWallFrame` 100668361,
  `CanBeClearedDuringGeneration` 100668358, `oceanDepths` 100667769, `oceanLevel` 100667768,
  `GetWorldSize` 100667688;
* `Framing.WallFrame` 100668514;
* `TerrainPass.ApplyPass` 100677723, `GenerateWorldSurfaceOffset` 100677726, `FillColumn` 100677724,
  `RetargetColumn` 100677725, `RetargetSurfaceHistory` 100677727, `TerrainPass/SurfaceHistory`;
* `UnifiedRandom.GetSampleForLargeRange` 100669669.

## Types

| Lean | native |
|---|---|
| `Tile` (9 fields) | `Terraria.Tile` fields `type wall liquid sTileHeader bTileHeader bTileHeader2 bTileHeader3 frameX frameY`, with the bit accessors used |
| `World` (`width height tiles maxTilesX maxTilesY`) | `Main.tile` (`Tile[,]`, which may be larger than the world, as natively) plus `Main.maxTilesX/Y` |
| `TileSets` | `Main.tileStone`, `tileFrameImportant`, `tileCut`, `TileID.Sets.SaveSlopes` (filled by `Sets.PostSetupContent`), `Sets.Ore`, `Sets.CanBeClearedDuringGeneration` |
| `WallFrameTables` | `WallID.Count`, `Sets.TruncatesWalls`, `Main.wallLargeFrames`, the four `Framing.Initialize` lookups, `Main.ShouldShowInvisibleBlocksAndWalls()` |
| `GenEnv` | the world-seed flags (drunk, remix, getGood, notTheBees, dontStarve, tenth), `isGeneratingOrLoadingWorld`, the `SecretSeed` flags dualDungeons/noSurface/surfaceIsInSpace, and `WorldGen.beachDistance` |
| `GenVars` | `GenVars.mudWall/waterLine/lavaLine/UndergroundDesertLocation` and `Main.worldSurface/rockLayer` |
| `Callees` | `wallFrame` (pass the transcribed `wallFrame tables`), plus `DungeonUtils.InAnyPotentialDungeonBounds` / `IsConsideredDungeonTile`, which are reached only on dual-dungeon seeds and are not provided |
| `TerrainIn` / `TerrainOut` | `GenVars.leftBeachEnd/rightBeachStart` and config `FlatBeachPadding` / `Main.worldSurface/rockLayer` plus all 12 `GenVars` fields written |
| `Fault` | `indexOutOfRange`, `argumentOutOfRange`, `runtimeDependentConversion` (`conv.i4` of NaN or out of range), `callee` |

## Operations

* `tileRunner c env gv sets args world genRand → (world, genRand)` is the full
  `WorldGen.TileRunner`. `RunnerArgs` uses the C# defaults (`addTile = false`, `speedX/Y = 0`,
  `noYChange = false`, `overRide = true`, `ignoreTileType = -1`).
* `terrainApplyPass env inp world genRand progress → (world, genRand, progress, TerrainOut)` is
  `TerrainPass.ApplyPass`. Main must start it as `RunPass` does: `genRand = UnifiedRandom.create
  worldSeed` (see `OriginalWorldGenPlan.runPass`), and with the world just cleared to `new Tile()`.
  Then apply `TerrainOut` to `Main.worldSurface/rockLayer` and to `GenVars`.
* Building blocks:
  * `generateWorldSurfaceOffset`, `fillColumn`, `retargetColumn`, `retargetSurfaceHistory`,
    `SurfaceHistory`;
  * `placeWall`, `wallFrame`, `canBeClearedDuringGeneration`, `oceanDepths`;
  * random draws `nextMax` / `nextRange` (`Next(max)` / `Next(min, max)` including the large-range
    path), `convI4`.

## Notes for Main

* `WorldGen.Reset` (not transcribed) stores `leftBeachEnd = rightBeachStart = 0` early, then
  computes the real bounds (374/3853 for a small 4200-wide world in the capture). It also clears the
  world-seed flags, so the flags Terrain sees are whatever is set after `Reset`.
* `GenEnv.beachDistance` must be the constant `WorldGen.beachDistance = 380`. The field is
  `static readonly` (InitOnly) and is set only by `WorldGen..cctor`. Natively the JIT folds it, so
  it can never vary. The liquid-kind reset (`num3 = 0`) therefore applies in columns
  `k < 430 || k >= maxTilesX - 430`, and `oceanDepths` uses the same constant.
* Tables must be the ones after `Main.Initialize_TileAndNPCData1/2` and
  `TileID.Sets.PostSetupContent`. Before `PostSetupContent`, `SaveSlopes` is null natively.
* Performance: the cell loops pass `World` by ownership, so writes are in place. Keep `World`
  values unique, or every write copies the whole tile array.

## Not provided

`WorldGen.Reset`/`clearWorld` and every other pass; `DungeonUtils` (dual dungeons); the
localized progress message; `Framing.Initialize` itself (its tables are an input); and the per-tile
`TileFrame` used by later passes.
