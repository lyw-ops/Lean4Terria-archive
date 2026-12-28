# OriginalWorldGenPlan — interface for Main (leaf, NOT integrated)

Module `Lean4Terria/OriginalWorldGenPlan.lean`, namespace `Lean4Terria.OriginalWorldGenPlan`.
It imports Lean core only. It covers the pass **plan and driver** for world generation. No terrain
pass is transcribed here: each pass body is a typed callee. `PASSES.md` lists every pass of an
ordinary Classic world with its weight, native method and token, IL size and main callees, as the
basis for assigning those passes later.

Native identity: desktop 1.4.5.8 `Terraria.exe` `d52c7ea7…03e0`, verified in shipped Mono 6.13
(arm64 and x86_64). Tokens: `WorldGen.AddPasses` 100667780, `AddGenerationPass` 100667754/5/6,
`DisablePassesForSpecialSeeds` 100667781, `get_genRand` 100667643, `WorldGenerator.Append`
100669499, `GenerateWorld` 100669500, `RunPass` 100669502, `PassLegacy.GetWeight` 100677014,
`UnifiedRandom.SetSeed` 100669664, `InternalSample` 100669666.

## API

* `UnifiedRandom.create seed` / `next` / `sample` reproduce `Terraria.Utilities.UnifiedRandom`
  (single-index Knuth variant, `Int32.MinValue` → `Int32.MaxValue`).
* Constant tables are generated from the CIL by `harness/gen_tables.py` and checked natively:
  * `genPassNameIds` (108 `GenPassNameID` field/value pairs);
  * `legacyWeightMap` (100 `_weightMap` entries as `Single` bits);
  * `addPassesLegacy` (105 legacy registrations `(field, <AddPasses>b__285_N)`).
* `nameId field`, `legacyWeight name` (`Single`, default `1f`), `passLegacy name kind`
  (weight `(double)GetWeight(name)`), `passLegacyWeighted name w kind`, `append`.
* `addPasses flags ps`: appends the exact native order to `ps`. `flags` holds
  `skyblockWorldGen` (which is also `Skyblock.denyAllGeneration`) and `dualDungeons`.
  * Ordinary world: TerrainPass, 16 legacy passes, JunglePass, 14 legacy passes, then 74 legacy
    passes; 106 in total.
  * Skyblock: adds `Skyblock` after Terrain and drops JunglePass.
  * Dual dungeons: inserts the DitherSnakePass after Ice/Slush.
* `disablePassesForSpecialSeeds flags ps`: when `dualDungeons` is set, disables the 12 named
  passes.
* `GenerationProgress` (`create`, `start`, `end`, `setValue` with `Clamp<double>`, `set3`,
  `totalProgress`).
* `runPass c seed pass s`:
  * A disabled pass produces a skipped result, with no RNG and no progress change.
  * Otherwise:
    1. `Main.rand := new UnifiedRandom(seed)`.
    2. `progress.Start(weight)`.
    3. `GetPassConfiguration`, then `Apply`. An exception from either is reported and swallowed.
    4. `End`, then the liquid invariant.
    5. `RandNext = Main.rand.Next()`, because `WorldGen.genRand` **is** `Main.rand`.
* `generateWorld c seed passes s → (!aborted, s)`:
  * `TotalWeight` is the sum of the enabled weights, in order.
  * The loop checks the abort flag, then the pause flag, then
    `results.Count == passes.Count`, then indexes `passes[results.Count]`. Generation therefore
    resumes from the manifest's existing results.
  * More results than passes throws `argumentOutOfRange`.
  * After each pass the loop calls the controller's `OnPassCompleted`.

`DriverState` holds `Main.rand`, the progress and `WorldGen.Manifest.GenPassResults`.
`Callees m` covers the controller (`SetGenerator`, `PauseAfterPass`, debug UI, `QueuedAbort`,
`Paused`, `OnPaused`, `ReportException`, `OnPassCompleted`, which may set `Hash` via `HashWorld`),
`GetPassConfiguration`, the pass body `applyPass`, and the liquid invariant.

## For Main

* Call `addPasses`, then `disablePassesForSpecialSeeds`, then `generateWorld`, matching
  `WorldGen.GenerateWorld` 100667777. Main still owns the steps in between: `clearWorld`,
  `Reset`, the configuration load, `Finish`, and restoring the flags.
* `applyPass` must dispatch `PassKind.legacy n`, `terrain`, `jungle` and `ditherSnake` to the
  transcribed pass bodies once they exist. Until then there is no default; do not substitute a no-op.
* Per-pass RNG contract: every enabled pass starts from `new UnifiedRandom(worldSeed)`. Pass bodies
  that draw from `WorldGen.genRand` draw from that reseeded `Main.rand`.

## Not provided

The 106 pass bodies (see `PASSES.md`), the `WorldGenerator.Controller` internals (snapshots,
`HashWorld`, manifests, the pause UI), `WorldGenConfiguration` JSON content, `DurationMs`/
`Stopwatch`, the `Trace` output, and `WorldGen.GenerateWorld`'s outer steps.
