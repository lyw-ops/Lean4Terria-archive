# OriginalLightingEngine — report (Claude session, 2026-11-19)

Ownership: this leaf was handed over from the GPT API worker (engine-run5, which finished and exited
at 11:57:33Z). Its WIP and the earlier rejected prototype are preserved, not deleted:
`versions/OriginalLightingEngine.api-run5-458c752c.lean`,
`versions/OriginalLightingEngine.api-run3-task-dir-copy.lean`, the task-dir
`OriginalLightingEngine.lean` (Float/double prototype), `versions/*.api-run5-wip`, and
`build-run5..7`. The formal source was rewritten from the CIL.

## What was transcribed (CIL → Lean)

The CIL comes from the desktop `Terraria.exe` `d52c7ea7…`, dumped from physical private copies
(`harness/dumpsel-acyvvwlw`, `harness/dumpsel-jzqsioyo`) plus the released dump
`.lake/original-lightmap/dump-e07x7182`.

* `LightingEngine.ProcessArea` 100672166 (switch, `mapDelay`, `renderCount`,
  `TimeLogger.LightingByPass[_state]` → `TimeLogger..cctor` allocates `TimeLogData[4]`,
  `IncrementState`), `ProcessScan` 100672168, `ProcessBlur` 100672169, `Present` 100672170,
  `ExportToMiniMap` 100672174 + lambda 100681212, `.ctor` 100672176, `Rebuild` 100672173,
  `Clear`, `AddLight`, `GetColor`.
* `TileLightScanner.Update` 100672127, `ExportTo` 100672125 + lambda 100681202,
  `IsTileNullOrTouchingNull` 100672126, `.ctor` 100672137; `WorldGen.InWorld(int,int,int)`
  100667738; `Main.ShouldShowInvisibleBlocksAndWalls` 100667125; `Lighting.AddLight(int,int,
  float,float,float)` 100666302.
* FNA `Rectangle.Intersect/Intersects/get_Right/get_Bottom`, Mono corlib `Math.Max(Single)`
  (`a > b ? a : IsNaN(a) ? a : b`) and `Math.Min(Int32)`, ReLogic `FastParallel.For`
  100663446 (`count = to − from`; 0 returns; negative throws from `new CountdownEvent(n)`).
* Read as callee boundaries only: `WorldMap.UpdateLighting` 100671484 and
  `MapHelper.CreateMapTile` 100671453 (null tile → `default(MapTile)`; `GetBackgroundType(ref light)`
  rewrites the byte for sky rows), and `Main.UpdateSceneMetrics` (clock dump).

All map, Float32, Int32 and column-major operations are the released `OriginalLightMap`
(`17aeaf5a…`), called unchanged.

Root's specific corrections are implemented and natively checked:

* Phase 0 tests the **old** `mapDelay`. Entry 1 decrements to 0 without exporting (steady scenario).
  Entry 0, −3, 2 → 1 → 0 then export, and `Int32.MinValue` all behave natively.
* The `_` branch does not blur. Raw states 4, 5, 7, −1, `Int32.MaxValue` and `Int32.MinValue`
  each throw `IndexOutOfRangeException` at the timing array with no phase work, and the native
  state, maps and statics are unchanged. A valid state 3 injected afterwards continues correctly.
* `Fault` wraps the real `OriginalLightMap.Fault`.
* Callees are typed fields of `Callees m` in a generic monad. There are no `Unit → Unit` or
  default providers.

## Native validation (shipped Mono, unmodified methods)

`harness/capture_mono.py` runs `harness/EngineProbe.cs` (compiled against the copied Mono framework
only) inside a physical copy of the installed `Terraria.bin.osx` (`3160dcd6…`, MonoKickstart +
Mono 6.13.0 main/bac5187f). The run has a private HOME/TMP, `sandbox-exec` (writes only inside the
run dir, Steam tree and real saves unreadable) and before/after hashes of the installed binaries
and real save trees (all unchanged, `input-integrity.json`). The probe calls the real
`ProcessArea`, `AddLight`, `Clear`, `Rebuild`, `GetColor` and `Lighting.AddLight` by reflection on
an unmodified `Terraria.exe`. Inside those calls the real `UpdateSceneMetrics`/`SceneMetrics.Scan`,
`TileLightScanner`, `WorldMap`/`MapHelper` and `FastParallel` run. The world is 300×300 with solid,
water, honey, wall and torch regions. Test injections are explicit corpus ops: map/scanner seeds,
`_state`, `mapDelay`, `renderCount`, the null PerspectivePlayer, temporarily nulled tiles,
`Main.Map` recreated before each op, and `_usingSeparateCameraSceneMetrics = true` before each op
as the marker for the real `UpdateSceneMetrics` (its `GetObjectTrackingCameraPan` store).

After every op the corpus records the engine (`_state`, swap count, both areas, both per-frame
lists), the scanner (`_random`, `_drawInvisibleWalls`), `Main.mapDelay/renderCount/updateMap`, the
marker, both maps (padding, size, five decays, `_random`, physical lengths, FNV-1a digest of every
colour bit and mask byte), every nonzero `MapTile.Light` of the minimap, and `GetColor` results.
After each scan it also records the real scanner's `GetTileLight`/`GetTileMask` for the scanned
cells. The probe verifies that `GetTileLight` does not mutate `_random`.

Captures (both 244,134 lines, **byte-identical** between arches, corpus `f80ad4cd…`):
`harness/mono-arm64-2jpl1sj2` (arm64) and `harness/mono-x86_64-tn8cn_1c` (x86_64 under Rosetta).

Replay: `build-r5/replay` (frozen closure, receipt `build-r5/receipt.json`) runs every op through
the compiled module with the recorded inputs. The native `GetTileLight` samples are the
`tileLight` provider, keyed by the scanner seed and `_drawInvisibleWalls` that **the module**
passes. A wrong Update order or flag is therefore a missing key, which fails. Result on **both**
corpora: 201 ops, 198 state comparisons, **0 mismatches**, 9/9 native faults matched (6
`IndexOutOfRange`, 2 `ArgumentOutOfRange` from negative `FastParallel` counts in ExportTo and
ExportToMiniMap, 1 `NullReferenceException` at the PerspectivePlayer read), 242,868 provider
lookups, and 31 `UpdateSceneMetrics` calls confirmed by the marker.

Coverage:

* Multiple full 4-phase cycles with persistent state. The maps, areas and seeds are carried from
  native state, not backfilled. The only adoption is `Main.renderCount`'s value at corpus start,
  which is printed.
* Moving and overlapping areas, a realloc (inflated 256×276 = 70,656 > 41,209) followed by small
  areas (stale cells beyond `w*h`), `Clear` between scan and blur, and `Rebuild` mid-cycle.
* AddLight before and after scan/blur phases, out-of-area lights, duplicate cells, repeated
  `GameUpdateCount` (old list reused), capturing (no swap/clear), and the `Lighting.AddLight`
  pause/server gate.
* Water styles 0/2/5/11/13/−1, night vision/blind/blackout/headcovered, SceneState decays, and
  blur RNG carry.
* World edges and out-of-world areas, null and touching-null tiles, and EchoMonolith /
  CanSeeInvisibleBlocks → `_drawInvisibleWalls`.
* Minimap with `mapEnabled` off, partial, disjoint and full `sceneArea`, values above 1 (the
  `Min(255)` cap), and `updateMap` carried across scenarios.
* GetColor inside, on and just outside the active-area boundary (10 zero / 11 nonzero results).

Preserved first failures:

* `harness/mono-arm64-bz8r5r_o`: a probe bug (`GetTileMask` invoked without a receiver) produced
  `TargetException` after successful native calls.
* `harness/mono-arm64-_zqlsxez` (with `build-r4`): 3 minimap mismatches only.
  `MapTile.Light` was 255 for rows `y < worldSurface` (120), from `GetBackgroundType(ref light)`,
  and nothing was stored at nulled tiles (`CreateMapTile` returns `default`). Both are callee
  behaviour, confirmed from the CIL. The capture was redone with `worldSurface = 1`, and the replay's
  `mapUpdateLighting` observation model skips nulled tiles (commented with the IL offsets). Engine,
  map and statics already matched 198/198 in that first run.
* `build-c1`, `build-r1`, `build-r2`: compile errors. `build-r3`: Root's `private_build.py` link
  step fails (`ld: library 'gmp' not found`, no `-L <toolchain>/lib`). Because of this, all linked
  builds use `harness/build.py`, which has the same freezing and pinned-hash rules plus `-L`.
  `build-c2` is the compile-only receipt from Root's helper.

## Negative controls (compiled, `negatives-run1/`, replayed on the arm64 corpus)

**31 mutants: 29 detected, 2 SURVIVED (not equivalent; untestable or unreachable natively, below), 0 build failures** (`negatives-run1/results.json`, `negatives-run1.log`, per-mutant source, receipt, replay log). Mutants cover
phase 0 gating and `renderCount` values, a skipped `UpdateSceneMetrics`, invalid-state handling,
minimap offset/source map/`Min`/`Max`/scene clip/world inflate/`updateMap`/`mapEnabled`, negative
parallel ranges, scanner Update missing or doubled, `_drawInvisibleWalls` not stored, the echo read,
the touching-null check, `InWorld` fluff, blur without `Present`, capturing ignored, create/rebuild
seed order, `Clear` resetting state, and the AddLight server gate.

Survivors. Relabelled after Root review (`root-review/REVIEW.md` §2 / note 1). They are **not
equivalent**; they are untestable or unreachable with the native capture. The text released
earlier called them equivalent and is kept in `versions/REPORT.md.release-ce203166`.

* `invalid-state-runs-blur-then-faults`: **untestable in this corpus**. Against the native code
  it can differ in two ways:
  * `Engine.processBlur` can itself fault (`negativeParallelRange` / `scheduleDependent` in the
    released `LightMap.blur`). With a degenerate working map the mutant would then raise a
    different fault from native, which raises `IndexOutOfRange` at `LightingByPass`.
  * Its reads of `decayInputs`, `gameUpdateCount` and `isCapturing` are observable in a
    stateful or logging monad.

  The corpus only reaches invalid states with healthy working maps and pure callees, so the
  difference never shows. The formal module matches the CIL: the `_` branch does no phase work.
  This is a mutation-coverage gap, not a defect.
* `minimap-mathhelper-max`: **unreachable / unobservable natively**. It differs only when the
  first `Max` argument is NaN. The formal module then returns `runtimeDependentConversion`
  (NaN `conv.i4` is runtime-dependent), while the mutant continues with the second argument.
  NaN light does not arise from finite tile light sources (blur of finite values stays finite),
  so a native comparison is impossible. The Mono `Math.Max(Single)` shape is verified from the
  dumped corlib IL, not by the corpus.

## Not covered / boundaries (honest)

* `GetTileLight` values come from native samples (the provider), not from Lean. The tile light
  sources belong to the `OriginalTileLightSources` worker. `GetTileMask` is released separately
  (`OriginalTileLightMask`) and was likewise used as a native sample here.
* `WorldMap.UpdateLighting`/`CreateMapTile` is not transcribed. The replay observes it only on a
  fresh map below the surface.
* `SceneMetrics.Scan` contents: only the call is checked (marker).
* Partial native state after a fault is not representable (`Except`). The fault scenarios end at
  the fault.
* Worker-thread index faults inside `FastParallel` (process crash) were not exercised.
  `ForceTasksOnCallingThread = true` is not modelled.
* The real frame caller (`Lighting.LightTiles` / `Main.DoDraw`) is not run here. Its cadence is
  documented by `OriginalSceneMetricsClock` and must be wired by Main. The GUID seed policy, GPU
  and renderers, legacy/other light modes, the other `AddLight` overloads and callers, and
  `TimeLogger` timing values are also out of scope.
* This is not "full integrated game lighting".
