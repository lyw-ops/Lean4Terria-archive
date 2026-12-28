# OriginalWorldGenPlan — report (Claude session, 2026-11-19)

Assigned by Root (leaf queue §2 row 10). The paths were vacant. Only these new paths were written:
`Lean4Terria/OriginalWorldGenPlan.lean` and `.lake/original-world-gen-plan/`.

## Transcription

The CIL comes from physical private copies, dumped under the sandbox with installed-binary and
real-save hashes unchanged (`harness/dumpsel-*`). Transcribed:

* `WorldGen.AddPasses`, `AddGenerationPass` ×3, `WorldGenerator.Append`, and the `PassLegacy`
  constructors with `GetWeight`.
* The `TerrainPass`, `JunglePass` and `DitherSnakePass` constructors, `GenPass` construction and
  `Disable`, and `WorldGen.DisablePassesForSpecialSeeds`.
* `WorldGenerator.GenerateWorld` and its `Where`/`Sum` lambdas, and `RunPass`.
* `GenerationProgress`.
* `UnifiedRandom` (`SetSeed`, `InternalSample`, `Next`, `Sample`). It is a small direct
  dependency. The repo's `Lean4Terria/UnifiedRandom.lean` is an untracked, unreleased shared
  source, so it was not imported.

The name, weight and order tables are generated mechanically from the `.cctor`/`AddPasses` CIL
(`harness/gen_tables.py` → `tables.lean.txt`, spliced into the module). They are not hand-typed and
were checked natively.

Notable native facts:
* `WorldGen.genRand` returns `Main.rand` (100667643). So **every enabled pass starts from
  `new UnifiedRandom(worldSeed)`**, and `GenPassResult.RandNext` is the next draw after the pass.
  Skipped passes draw nothing.
* Generation resumes from `WorldGen.Manifest.GenPassResults.Count`.
* Exceptions in a pass, or in `GetPassConfiguration`, are reported and swallowed. The result is
  still recorded with its `RandNext`.
* The default `Controller(null)` hashes only the final result: there is no next pass and the debug
  UI is inactive.

## Native validation (shipped Mono 6.13, unmodified methods)

`harness/WorldGenProbe.cs` runs inside a physical copy of `Terraria.bin.osx` via
`harness/capture_mono.py` (sandboxed, private HOME, integrity guard). It captures:

* The real `GenPassNameID` and `_weightMap` contents.
* 12 `UnifiedRandom` streams of 70 draws each, including seeds 0, ±1, `Int32.MinValue`,
  `Int32.MaxValue` and ±MSEED.
* The real `AddPasses` registry under all four `skyblockWorldGen`/`dualDungeons` combinations,
  before and after `DisablePassesForSpecialSeeds`: type, name, weight bits, enabled flag and
  lambda name for each of 425 registrations.
* 8 runs of the **real** `WorldGenerator.GenerateWorld` with the real `Controller(null)`, the real
  embedded configuration and the real `GenerationProgress`. Passes were registered through all
  three real `AddGenerationPass` overloads; the bodies are probe delegates. The runs cover:
  * mapped and unmapped weight names, and explicit weights;
  * disabled passes, a throwing pass, and progress `Set`/`Set(…)` including clamping;
  * a pass that replaces `Main.rand`, and seed `Int32.MinValue`;
  * an abort queued inside a pass, and an abort queued at the start;
  * all passes disabled, and an empty generator;
  * resumption from 2 prefilled manifest results;
  * more manifest results than passes, which raises the native `ArgumentOutOfRangeException`.

Final captures: `harness/mono-arm64-8cl_wcny` and `harness/mono-x86_64-u1ymt3o1`, byte-identical.
Replay `build-r4/replay` (frozen closure): **59 checks, 0 mismatches** on both. Each check compares
whole blocks exactly:
* the name and weight tables against the IL-generated Lean tables;
* each RNG stream;
* each registry and its disabled flags;
* per scenario: every pass body's observed `CurrentPassWeight`/`TotalWeight`/
  `_totalWeightedProgress`/`Value` bits and its `Main.rand` draws, `TotalProgress` after `Set`,
  the return value, every result (name, skipped, `RandNext`, hash presence), the final progress,
  and the two `Main.rand` draws after `GenerateWorld`.

Preserved first failure: `harness/mono-arm64-wye0_o5e` with `build-r3`, at 56/59. In 3 scenarios
no pass ran, so `Main.rand` was carried over from the previous scenario, and the corpus had not
declared its value. The probe now declares it (`I` line, `Main.rand = new UnifiedRandom(seed ^
0x5A5A)` before `GenerateWorld`). `build-r1` and `build-r2` were driver compile errors.

## Negative controls

`negatives-run1`: 26 compiled mutants, **25 detected**, 0 survived, 1 build failure. The build
failure was my malformed `generate-resume-from-zero` mutant (a Lean elaboration error), kept as is.
`negatives-run2` adds a well-formed replacement, `generate-resume-ignores-manifest` (passes indexed
by results produced in this call): **detected**.

The mutants cover:
* registry: Jungle position, the skyblock Jungle, dither-snake gating, and the skyblock pass;
* weights: default weight, and decimal instead of single-exact Terrain/Jungle weights;
* special seeds: a missing name, and ignoring the flag;
* RunPass: no reseed, skipped passes drawing, `RandNext` drawn before `Apply`, `Start`/`End`
  missing, and the skipped flag;
* GenerateWorld: total weight including disabled passes, the abort check, exceptions aborting,
  return polarity, and the results-exceed check;
* UnifiedRandom: `inext+20`, the `MinValue` seed, and 3 mixing rounds;
* progress: no clamping, and `TotalProgress` ignoring the value.

## Not covered / boundaries

* No pass body is transcribed or executed natively. Real terrain passes need a full world.
  `PASSES.md` is the inventory for assigning them.
* The Controller internals are callees: snapshots, `WorldGenSnapshot`, the manifest checks,
  `HashWorld` (its value is a native sample; the replay checks only when hashing happens),
  pause/`OnPaused` sleeping, and the debug UI.
* `WorldGenConfiguration` content: the probe only observed that it is non-null for every pass.
* `DurationMs`, `Trace`/`Console` output, and the `Invariant.Assert` failure path: liquid was
  always settled in the probe, so `CrashWatcher` behaviour was not exercised.
* `WorldGen.GenerateWorld`'s outer steps: `clearWorld`, `Reset`, `Finish`, and flag restoration.
