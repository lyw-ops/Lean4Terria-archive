# OriginalTileLightSources — report (RELEASED leaf, not integrated)

Formal sources and hashes: `source-sha256.json`; evidence binding: `RELEASE.json`; API: `INTERFACE.md`.

## What was transcribed
`TileLightScanner.GetTileLight / ApplySurfaceLight / ApplyHellLight / ApplyWallLight / ApplyTileLight (all 5,124 IL
lines, 110 dispatch labels for 147 tile types) / ApplyLiquidLight / Update`, plus every callee these reach (see
INTERFACE). Hand-written readable Lean with IL labels; the 327 constant arms of the five big frame switches are a
generated table (`claude/gen_arms.py`, exact `ldc.r4` bits). Static checks: dispatch type sets == CIL decision tree
(`claude/dispatch_map.py`); 145 Float32 + 16 Double literals elaborate to the IL bits (`claude/litcheck`).

## Native comparison (shipped Mono 6.13, unmodified physical copies, sandbox, install/save hashes unchanged)
| corpus | arch | calls | failures | NaN-payload-only |
|---|---|---|---|---|
| mono-arm64-uzixoocd (seed 20261119, tiles) | arm64 | 25,694 | 0 | 33 |
| mono-arm64-qfscu513 (seed 4242, all) | arm64 | 59,112 | 0 | 88 |
| mono-x86_64-6nxq3gru (seed 4242, all) | x86_64 Rosetta | 59,112 | 0 | 88 |
| mono-arm64-l7a9h3vw (seed 777, + frames) | arm64 | 63,432 | 0 | 80 |
| mono-x86_64-gdj21j6b (seed 777, + frames) | x86_64 Rosetta | 63,432 | 0 | 80 |

270,782 calls, 0 failures. Families: every arm of the lamp/candle/candelabra/chandelier (64+default) and lantern
(71+default) switches and torch frames; 153 lit types; all walls incl. paint; surface/middle/hell regimes; liquid
thresholds 199/200/254/255 and lava/honey/shimmer/water; tint walls 88–93/241; paint override/flag; −0.0 and NaN
inputs; all FastRandom/`Main.rand` draw sites with carried streams; faults NRE/IOR/DivideByZero.
Coverage counts: `claude/replay-r3-*.txt`, replays `claude/replay-r4-*.txt`.

## Boundaries (counted separately, never widened)
* `conv.i4` of NaN/out-of-range float (types 719, 350; `worldSurface`): module returns
  `runtimeDependentConversion`. Natively arm64 and x86_64 really differ (seed-777 case 25419, GTWH≈1.5e31).
* `Main.rand == null`: module returns `mainRandNullTimeSeeded`; native seeds from `TickCount` (22 cases differ
  between the two seed-777 runs, all with null `Main.rand`).
* NaN payloads: Lean `Float32.ofBits/toBits` canonicalize NaN, so those channels compare as "both NaN".

## Negative controls (compiled, linked, replayed on seed-777 arm64 + seed-4242 x86_64)
31 single-edit mutants (`claude/negatives.py`, `claude/negatives.ndjson`, `claude/negatives-run1/`): 30 detected,
0 build failures, 1 SURVIVED: `hsl-round-away-from-zero` (see RELEASE.json `survivedAnalysis`).

Notes added after Root review (`root-review/REVIEW.md`, verdict ACCEPT-WITH-NOTES):
- `hsl-round-away-from-zero` is **untested / unproven**, not "equivalent". It gave 0 failures on both corpora
  because no replayed `hslToRgb` input produced an exact `x*255 = k+0.5` tie with even `k` (Root also enumerated
  dyadic hues up to denominator 4096 for both in-scope lightness values and found none besides 127.5, where both
  rules give 128). Half-even rounding of `Math.Round(double)` is therefore assumed from the Mono ToEven contract,
  not demonstrated natively. This is a known coverage hole.
- `raise-le` (`cur < v` → `cur <= v`) is detected **only on the arm64 seed-777 corpus** (`mono-arm64-l7a9h3vw`,
  1855 failures, which contains the −0.0 light inputs). On the x86_64 seed-4242 corpus (`mono-x86_64-6nxq3gru`) it
  gives 0 failures. The `detected` status in `negatives.ndjson` is the union over the two corpora.
A real bug found during validation and fixed before release: GetTileLight dropped the advanced `Main.rand` when a
later fault occurred (mutant `getTileLight-drop-rand-on-fault` now detected).

## Builds
`claude/build.py` (released-leaf recipe) → `claude/build-r4` (linked replay). Root's `private_build.py`
compiles the closure (`claude-b3/receipt.json`) but cannot link a driver: its response file lacks
`-L <toolchain>/lib` (`claude-b2/build.log`, `ld: library 'gmp' not found`). Earlier failed builds
(build-r3..r5, claude-b1, claude-b2) are preserved.

## Pending (not this leaf)
ExportTo/scan loop, Update call site, LightingEngine phases, AddLight, minimap, renderer/GPU,
TorchID.Initialize call site (probe had to call it), shared integration by Main.
