# Lean4Terria.OriginalWorldGenDunesOceanSand — interface

Module `Lean4Terria/OriginalWorldGenDunesOceanSand.lean`, namespace `Lean4Terria.OriginalWorldGenDunesOceanSand`.
Imports `Lean4Terria.OriginalWorldGenTerrain` (Tile, World, Fault, `nextMax/nextRange`, `flag`) and through it `OriginalWorldGenPlan`
(`UnifiedRandom`). Native identity: `Terraria.exe` d52c7ea7…03e0 desktop 1.4.5.8.

## Entry points (registered passes 001 and 002 of an ordinary Classic world)
* `dunes (c : Callees) (e : Env) (cfg : Config) (clouds : Array Bool) (s : State) : Except Fault State`
  = `WorldGen/<>c.<AddPasses>b__285_1`.
* `oceanSand (e : Env) (s : State) : Except Fault State` = `WorldGen/<>c.<AddPasses>b__285_2`.

## What the caller supplies
* `State.world : World` — `Main.tile` (`Tile` = the nine fields, column-major `x * height + y`), `State.rng` — **a fresh
  `UnifiedRandom.create seed`**: `WorldGenerator.RunPass` does `Main.rand = new UnifiedRandom(seed)` before every pass, and `WorldGen.genRand`
  is `Main.rand`. `State.pyr` = `GenVars.numPyr / PyrX / PyrY` before the pass (`dunes` replaces the arrays by `count + 3` zeros,
  keeps `numPyr`). `State.structures` = `GenVars.structures._structures` (the pass appends two dune rectangles inflated by 20).
* `Env` — `Main.maxTilesX/Y/worldSurface/rockLayer`, `GenVars.jungleOriginX/snowOriginLeft/snowOriginRight/leftBeachEnd/rightBeachStart`
  (all written by earlier passes / `WorldGen.Reset`), the flags `Skyblock.denyAllGeneration`, `SecretSeed.noSurface/dualDungeons/surfaceIsDesert`,
  `WorldGen.drunkWorldGen`, and `nanToInt = (int)double.NaN` of the host CPU (arm64 0, x86_64 `Int32.MinValue`; it only matters for the
  sand tiles at the two outer edges of each dune).
* `Config` — from `Configuration.json`: pass "Dunes" `Count`, `ChanceOfPyramid`, and `DunesBiome._singleDunesWidth/_heightScale`
  (`GenRange` = `WorldGenRange` min/max/`ScaleWith`; scaling uses `Env.maxTilesX/Y`).
* `clouds` — `TileID.Sets.Clouds` (all false at this stage of worldgen).
* `Callees.setupDungeonGenVarVariables (currentDungeon : Int32) (rng) : Except Fault UnifiedRandom` — `DungeonCrawler.SetupDungeonGenVarVariables`
  is **not** transcribed: it draws from `genRand` (4 `Next()` calls per call in every ordinary/drunk/dual seed observed) and writes only dungeon
  variables. Wire either the real port (when it exists) or "advance `rng` by the measured number of `UnifiedRandom.next`".
  `dunes` calls it with 0, and with 1 afterwards when `dualDungeons`.

## Result
`State` after the pass: tiles, generator (continue the pass-local stream from it; the next pass reseeds), `Pyr`, `structures`.
`Fault` (index out of range, conversion of an out-of-range double, `Math.Abs(int.MinValue)`) corresponds to a native exception.
`oceanSand` must run after `dunes` on the same world (pass 002 reads the dune sand and the pyramid markers).
