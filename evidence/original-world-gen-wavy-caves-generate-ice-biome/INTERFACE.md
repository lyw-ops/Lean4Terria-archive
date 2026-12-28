# Lean4Terria.OriginalWorldGenWavyCavesGenerateIceBiome — interface

Source: `Lean4Terria/OriginalWorldGenWavyCavesGenerateIceBiome.lean` (imports `Lean4Terria.OriginalWorldGenTerrain` for `World`, `Tile`, `Fault`,
`nextMax`/`nextRange`; `UnifiedRandom` is the one of `OriginalWorldGenPlan`). Every pass starts from `Main.rand = new UnifiedRandom(seed)`
(`WorldGenerator.RunPass`): pass the fresh generator `UnifiedRandom.create seed` into each pass.

## Pass 014 "Wavy Caves" — `wavyCaves`
```
wavyCaves [Monad m] [MonadExcept Fault m] (c : Callees m) (e : WavyEnv) (rng : UnifiedRandom) : m UnifiedRandom
```
* `WavyEnv`: `maxTilesX/Y`, `worldSurface` (`Main.worldSurface`), `denyAll` (`WorldGen.Skyblock.denyAllGeneration`), `dontStarve`
  (`WorldGen.dontStarveWorldGen`), `remixWorld` (**`Main.remixWorld`**, not `WorldGen.remixWorldGen`), `nanToInt` (`(int)NaN` on the CPU: arm64 0,
  x86_64 `Int32.MinValue`; never reached with real worlds).
* `Callees.killTile x y : m Nat` = the original `WorldGen.KillTile(x, y, false, false, false)` **with its whole world effect** (clear the cell,
  `SquareTileFrame`, cascades). It returns the number of `genRand` samples the call consumed (0 in every generated world). The caller must run
  it on the same `Main.tile` the rest of generation uses, with `WorldGen.isGeneratingOrLoadingWorld = true`.
* The pass is a no-op unless `dontStarve` (and not `denyAll`); in that case no callee is called and the generator is returned unchanged.
* Result: the generator after the pass. The module itself does not touch tiles; the world change is whatever `killTile` does.

## Pass 015 "Generate Ice Biome" — `generateIceBiome`
```
generateIceBiome (e : IceEnv) (world : World) (rng : UnifiedRandom) (gv : IceVars) : Except Fault (World × UnifiedRandom × IceVars)
```
* `IceEnv`: `maxTilesY`, `worldSurface`, `lavaLine` (`GenVars.lavaLine`), `snowOriginLeft/Right`, `dungeonSide` (`GenVars.CurrentDungeonGenVars.dungeonSide`),
  `dungeonSideRight` (`DungeonSide.Right`), `denyAll`, `remixWorldGen` (`WorldGen.remixWorldGen`), `nanToInt`.
* `IceVars` (in and out): `snowBottom` (read before it is raised), `snowMinX`, `snowMaxX` (arrays of the length natively allocated; written for rows 0 … lavaLine-140),
  and `snowTop` (output only; `(int)worldSurface`).
* Precondition: the world is the one after pass 014 (the earlier passes' output). Fault `indexOutOfRange` where the original would throw
  (`Tile[,]` access outside the world, `snowMinX/MaxX` index): never happens for the 31 native worlds.
* When `denyAll` (skyblock) the world, generator and `IceVars` are returned unchanged.
