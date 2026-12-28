# OriginalLightMap — report

Bounded leaf task from Root: hand transcription of the real desktop 1.4.5.8
`Terraria.Graphics.Light.LightMap` propagation and its direct dependencies, natively compared
channel by channel. Files owned: `Lean4Terria/OriginalLightMap.lean` (new) and this directory.
No shared source, Lake build, test, script or memory was touched; nothing committed.

**Scope honesty.** This is a leaf. `OriginalDesktop.lightAt` is still the depth-grayscale
approximation; nothing in the formal game calls this module. Tile/wall/liquid light sources,
masks from tiles, `AddLight` callers, the frame cadence and every renderer are pending (see
INTERFACE.md “Pending”). Passing here does not mean the game is lit correctly.

## Native source and identity

* All native work ran from **physical byte copies** of the installed files (exclusive-create, inode
  checked) inside a `sandbox-exec` profile that denies every write outside the run directory and
  every read of the real save trees; private HOME/TMPDIR. `safeio.private_run` hashes the
  installed `Terraria.exe`, `TerrariaServer.exe`, `FNA.dll` **and the real save trees**
  (`~/Library/Application Support/Terraria` minus `tModLoader`, `~/Documents/My Games/Terraria`)
  before and after each run and fails on any change (`input-integrity.json` in every run dir;
  all unchanged). Steam files and real saves were never patched or opened for writing.
* The executable was **not patched**: the probe loads the unmodified copy by reflection; ReLogic is
  loaded from the exe's own embedded resource (`fromResource=True`).
* Desktop `Terraria.exe` `d52c7ea7…77103e0`, `FNA.dll` `46d201f5…3171`.
* CIL dumps: `dump-e07x7182/il` (all methods of LightMap, LightMaskMode, FastRandom,
  FastParallel-using lambdas, LightingEngine, TileLightScanner, FNA Vector3/Rectangle),
  `dumpsel-*/il` (FNA `MathHelper.Max/Clamp`, `Color` ctors/`ToVector3`, ReLogic
  `FastParallel.For`, Lighting.GetColor overloads, capture/scene getters, bundled Mono
  `mscorlib` `Math.Max`), `consts-ride971v` (exact bits of every `ldc.r4/i8` used).
* The four bodies in the older `original-ground-dust-lifecycle/ground-andm9u1w` dumps are
  text-identical to the current ones (same tokens). `TerrariaServer.exe` has byte-identical
  bodies for all 64 methods of the transcribed types but different metadata tokens
  (`parity-vr3433np/parity.txt`); the desktop identities are the ones recorded.

## What is transcribed (CIL order)

`FastRandom` (all deterministic members), `LightMap` (all fields and members), and the
`LightingEngine`/`Lighting` pieces that only read or write a `LightMap` — see INTERFACE.md.
Facts that are easy to get wrong:

* Column-major indexing `x*Height+y`, bounded by the physical arrays; `SetSize` reallocates only
  when `w*h > Length` (strict), never clears, and never shrinks.
* `BlurLine` loops `i != end + stride` (not `<=`); forward lines stop at `H−1−pad`/`W−1−pad`,
  backward lines stop at `pad`, so the forward and backward sweeps are asymmetric.
* All comparisons are ordered (`bge.un` branch-over): NaN never wins the running maximum, and a
  NaN running value is written back unless flagged.
* The water factor uses `_random.WithModifier((ulong)(long)i)`; `_random` changes only by the
  single `NextSeed()` at the end of `Blur` (so water flicker is per Blur, deterministic per index).
* Mask bytes ≥ 5 decay nothing (switch default); `UpdateLightDecay` leaves water decay unchanged
  for styles 11, ≥ 14 and negatives, and never touches cracked-brick decay.
* `ApplyPerFrameLights` reads the *old* list when `GameUpdateCount` equals the swap count, and
  clears the current list (unless capturing) whether or not it swapped.
* `BlurPass` runs column lines and then row lines through `FastParallel.For` (14 processors →
  13 tasks). Lines are disjoint when `0 ≤ pad ≤ H` (columns) — rows never overlap each other —
  so the result is schedule-independent and equals the calling-thread order. Outside that
  domain column lines overlap and, natively, index exceptions are raised on pool threads and
  **crash the process** (observed in the first capture attempt: `narrow-1x40-pad3`). The Lean
  `blur` refuses overlapping inputs (`.scheduleDependent`) and `blurSingleTask` gives the exact
  `ForceTasksOnCallingThread` result, which the corpus checks natively for out-of-domain inputs.

## Native comparison

Probe `LightProbe.cs` (reflection on the unmodified copy, .NET 8.0.0 runtime from the tModLoader
install, x86_64 under Rosetta, `Environment.ProcessorCount = 14`, real multi-threaded
`FastParallel`). Corpus = binary records; after **every** native op the probe writes the whole
native state (all scalars, the seed, array lengths, and every changed colour/mask cell; full
dumps when lengths change); the replay rebuilds the native state and compares **every field and
every channel bit of both physical arrays** with the Lean state after every op, plus every
getter output and exception type.

Final corpora (same probe, two generator seeds):

| capture | seed | ops | native faults matched | FastRandom cases | checks | mismatches |
|---|---|---|---|---|---|---|
| `capture-y61gsy_3` | 20261119 | 1229 | 24 | 2974 | 326,661,846 | 0 |
| `capture-76dp2qhi` | 7 | 1229 | 24 | 2974 | 326,661,846 | 0 |

Coverage: default 203×203 empty map and point lights; narrow/non-square maps (1×40, 40×1,
37×11, 5×64, 64×5, 2×2, 1×1, 23×23) × paddings 0/1/3/18 incl. `pad = H`; overlapping R/G/B
sources in air and walls; water/honey/mixed/raw-byte (5, 6, 200, 255) masks with 4 consecutive
Blurs (persistent `_random`), injected seeds (0, 2^64−1, 2^48−1, 12345); threshold sources
(`0.0185` and its neighbouring floats, `0.0185/0.91`, ±0, NaN, ±Inf, negatives, denormal,
3.4e38) in every mode; custom decays (>1, 0, NaN); resize without clear, stale cells beyond
`W*H`, wrap-around `IndexOf`, negative/zero dimensions, `65536×65537` (product wraps to 65536 →
real reallocation), `w*h == Length` (no reallocation), out-of-domain paddings (calling-thread
mode), forced Blur on fresh sparse maps, a 176×124 pad-18 “forest frame”; FastRandom over 53
seeds × all members incl. power-of-two/negative/`int.MinValue` maxima and the constructed seed
`0xBAB2DFB46C26` whose first `NextBits(31)` is 2 (the only accept/reject boundary of `Next(-1)`);
engine: `UpdateLightDecay` for water styles −1…14, 99 × flag combinations and SceneState
factors, six-frame `AddLight → ProcessScan (null world) → IncrementState → ProcessBlur →
Present → GetColor` loops with moving/resized areas, capture on/off, same/different update
counts, `Clear`, `Rebuild`, ±0/NaN per-frame lights, lights and reads exactly on/inside the
exclusive right/bottom edges of the processed area, an area/map mismatch fault, and all four
`Lighting.GetColor` overloads (menu, brightness 0.8/1/1.2, tints).

The engine scenarios use the real `ProcessScan` with `Main.maxTilesX = maxTilesY = 0`, so the
real `TileLightScanner.ExportTo` takes its null/out-of-world branch for every cell. That is a
genuine native path but **not** the lit-tile scanner, which stays pending.

Excluded input: `Next(0xC0000001)` — about 2^30 expected rejection draws per call on both sides
(cost only; the first capture attempt included it and the Lean replay of the identical loop
would have needed hours). Other negative maxima cover the loop.

## Floating point and runtime

The comparison host is RyuJIT/.NET 8 (Single rounding after every operation). The shipped game is
Mono 6.13 (`Terraria.bin.osx`, universal arm64/x86_64). Every LightMap float site is a single
binary operation on Singles (where evaluating in double and rounding once is identical) **except**
the water decay `acc * (water.c * r)`, two multiplications without an intermediate store. If a
runtime evaluated that chain in double (Mono without its `float32` optimisation), 22.0 % of water
steps would differ in the last bit (`mono-float-sensitivity.json`: 1,409,207 of 6,400,000
sampled). Mono 6.x enables `float32` by default to my knowledge, which gives the .NET 8 result,
but **this was not executed on the real Mono runtime** (running the bundled game binary was out
of bounds); it is the one recorded runtime assumption. No tolerance was widened: all comparisons
are exact bits. Float→int conversions in the `Lighting.GetColor` helpers are only defined for
finite in-range values (NaN/overflow behave differently on x64 and arm64) and return
`.runtimeDependentConversion` otherwise.

## Negative controls

`negatives.py`: each mutant edits one site of a copy of the formal source and goes through the
whole private pipeline (bound copy → `lean` → C → `leanc` object → response file → link) and the
linked replay runs on the final corpus `capture-y61gsy_3`. Results:
`controls/run3-final/results.json` (every attempt in `negative-attempts.ndjson`).

Final run `run3-final`: **59 built, 59 detected, 0 survived, 0 equivalent, 0 build failures**
(sites: BlurLine channel step/threshold/flags/end condition, every mask decay incl. bytes ≥ 5,
water random/modifier/range/division/association, pass count/order, line endpoints and
direction, `_random` persistence, negative-range fault, IndexOf, SetSize/Clear, ctor constants,
FastRandom LCG/NextBits/power-of-two/rejection/modifiers/int ctor, UpdateLightDecay styles and
multipliers, per-frame list choice/capture/Max order, GetColor/Contains/Inflate/padding/Present/
IncrementState, Lighting colour conversions).

History, kept for honesty (`negative-attempts.ndjson`): `run1` on an earlier corpus detected
55/59; the 4 survivors (`rows-first`, `setsize-ge`, `rng-reject-le`, `perframe-max-args`) were
corpus gaps, not equivalences, and got targeted native cases (fresh sparse forced Blurs,
`w*h == Length`, the constructed `Next(-1)` seed, ±0/NaN per-frame lights). `run2-final` then
detected 58/59; `contains-inclusive` escaped because the inserted scenarios shifted the random
sample points, so deterministic lights/reads on the exclusive area edges were added. `run3-final`
is on the release corpus.

| mutant | change | status | mismatching checks |
|---|---|---|---|
| `threshold-0.0186` | cut-off 0.0186 | detected | 10847 |
| `threshold-le` | cut-off test <= | detected | 7 |
| `channel-le` | running max takes equal cells | detected | 472 |
| `flag-not-reset` | brighter cell keeps the flag | detected | 7873075 |
| `no-write-back` | running value not written back | detected | 9475655 |
| `flags-or` | decay skipped when any channel flagged | detected | 10537387 |
| `flags-ignore-y` | decay skip ignores Y | detected | 1401919 |
| `flagged-channel-decays` | flagged channels still decay | detected | 300 |
| `line-excludes-end` | line stops before endIndex | detected | 277230 |
| `air-uses-solid` | air cells decay as solid | detected | 9326853 |
| `solid-uses-cracked` | solid cells decay as cracked brick | detected | 104536 |
| `cracked-uses-air` | cracked bricks decay as air | detected | 88642 |
| `unknown-mask-as-air` | mask bytes >= 5 decay as air | detected | 21776 |
| `honey-swizzle` | honey X/Y factors swapped | detected | 53161 |
| `water-range-97` | water factor Next(97, 100) | detected | 83918 |
| `water-unmodified-random` | water random without WithModifier(i) | detected | 67451 |
| `water-modifier-plus-1` | water modifier i + 1 | detected | 64270 |
| `water-div-101` | water factor / 101 | detected | 125986 |
| `water-association` | acc * water * r (left-assoc) | detected | 13247 |
| `water-channel-z-uses-y` | water Z uses Y factor | detected | 50333 |
| `blur-one-pass` | Blur runs one BlurPass | detected | 60711 |
| `blur-no-nextseed` | Blur keeps _random | detected | 33514 |
| `blur-double-nextseed` | Blur advances _random twice | detected | 28876 |
| `single-no-nextseed` | forced Blur keeps _random | detected | 1989 |
| `rows-first` | forced Blur rows before columns | detected | 1080 |
| `column-backward-first` | column backward line first | detected | 1401 |
| `column-forward-no-pad` | column forward line ignores padding | detected | 1319100 |
| `column-backward-to-0` | column backward line runs to 0 | detected | 1528927 |
| `row-forward-no-pad` | row forward line ignores padding | detected | 549015 |
| `row-backward-to-0` | row backward line runs to 0 | detected | 1252290 |
| `negative-width-no-throw` | negative Width does not throw | detected | 1 |
| `index-row-major` | IndexOf row-major | detected | 74138 |
| `setsize-always-realloc` | SetSize always reallocates | detected | 8275 |
| `setsize-ge` | SetSize reallocates on >= | detected | 5419 |
| `clear-keeps-mask` | Clear leaves _mask | detected | 27 |
| `ctor-cracked-0.81` | ctor cracked-brick decay 0.81 | detected | 67204 |
| `rng-add-13` | LCG increment 13 | detected | 9643 |
| `rng-shift-47` | NextBits shift 47 - bits | detected | 101899 |
| `rng-pow2-shift-30` | power-of-two branch >> 30 | detected | 124054 |
| `rng-reject-le` | rejection on <= 0 | detected | 2 |
| `rng-xy-shift-5` | WithModifier(x, y) y << 5 | detected | 212 |
| `rng-int-ctor-zero-extend` | .ctor(int) zero-extends | detected | 2 |
| `rng-modifier-no-xor` | WithModifier adds instead of xor | detected | 62857 |
| `decay-style-11-default` | water style 11 resets water decay | detected | 8 |
| `decay-style-9-swizzle` | water style 9 channels | detected | 127 |
| `decay-nightvision-1.04` | night vision 1.04 | detected | 3537447 |
| `decay-scene-swapped` | SceneState air factor on solid | detected | 35 |
| `perframe-list-swapped` | same-count frames read current list | detected | 10964009 |
| `perframe-capture-ignored` | capturing still swaps/clears | detected | 373344 |
| `perframe-max-args` | Max(light, map) argument order | detected | 18 |
| `perframe-overwrite` | light overwrites instead of Max | detected | 7 |
| `getcolor-offset` | GetColor y offset + 1 | detected | 174 |
| `contains-inclusive` | Contains includes right edge | detected | 3006 |
| `area-padding-27` | ProcessScan Inflate(27, 27) | detected | 12557621 |
| `visible-padding-17` | NonVisiblePadding 17 | detected | 249884 |
| `present-keeps-area` | Present does not swap areas | detected | 907 |
| `state-mod-5` | IncrementState % 5 | detected | 419 |
| `lighting-256` | Lighting.GetColor * 256 | detected | 19 |
| `tovector-256` | Color.ToVector3 / 256 | detected | 38 |

## Private build

`build.py` copies the formal source into `OUT/src`, elaborates it there (`--root`), with
`LEAN_PATH = OUT/lib` only (the closure is the module itself plus core), compiles C with `leanc`,
links through `OUT/link.rsp`, and records source/olean/ilean/C/object/response/executable hashes
plus the toolchain binaries and static libraries in `receipt.json`. No shared `.lake/build`, no
Lake. Release build and hashes: `RELEASE.json`.

## Process notes

* I removed my own intermediate build directory `build-try1` twice while iterating (inside this
  task directory, before noticing the no-deletion rule); nothing else was deleted. Later builds use
  fresh directory names.
* Superseded capture directories are kept (earlier probe versions); only `capture-y61gsy_3` and
  `capture-76dp2qhi` are release evidence (`capture-y61gsy_3` for seed 20261119). Mutant executables are kept under `controls/`
  (about 1.7 GB in total); ask before removing.
