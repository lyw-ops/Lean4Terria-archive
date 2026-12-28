# OriginalPlayerArmorDraw — report (RELEASED leaf, not integrated)

Formal sources/hashes: `source-sha256.json`; evidence binding: `RELEASE.json`; API: `INTERFACE.md`; working notes
with the CIL readings: `NOTES.md`.

## What was transcribed
Hand-written Lean of the ordinary unmounted branches of `PlayerDrawSet.BoringSetup` (+ `CreateCompositeData`),
`PlayerDrawLayers.DrawPlayer_13_Leggings`, `DrawPlayer_17_Torso`, `DrawPlayer_17_TorsoComposite`
(+ `DrawCompositeArmorPiece`), `DrawPlayer_21_Head` (+ `_TheFace`, `_TheFace_Eyelid`), the armor/vanity
selection of `Player.PlayerFrame` (`GetEffectiveArmor` loadout sharing, `CanEquipInArmorSlot`,
`HasSameItemInSlot`, `SetMatch`) and every callee they reach (immune alpha, light sampling, hair colour, helmet/
hair/legs offsets, colour constructors). `Tables.lean` is generated from the CIL (`gen_tables.py`). Every
other branch is an explicit `OutOfScope` result (list in INTERFACE).

## Native comparison (shipped Mono 6.13, private physical/cloned copies, sandbox; install/save hashes unchanged)
The probe (`ArmorProbe.cs`) runs the real `Player.PlayerFrame` (selection + real idle/walk/jump frames), then
`BoringSetup` and the three layers, with stand-in `TextureAssets` (identity + size, `State = Loaded`) and a
recording `ILightingEngine`; it captures `DrawDataCache` in order. The Lean replay (`ReplayArmor.lean`, build-r6)
recomputes selection from the equipment and compares head/body/legs/wearsRobe, then every `DrawData` field
(texture identity, position bits, source rect, colour, rotation, origin, scale, effect, shader) and checks that
`Main.rand` is not consumed.

| corpus | arch | cases | in scope | failures |
|---|---|---|---|---|
| mono-arm64-4kx0y80o (seed 20261119) | arm64 | 800 | 642 | 0 |
| mono-x86_64-xeo7vd3f (same seed) | x86_64 | 800 | 642 | 0 |
| mono-arm64-ein8tnn9 (4242, + direct-body) | arm64 | 200 | 167 | 0 |
| mono-x86_64-g88jfj2n (same) | x86_64 | 200 | 167 | 0 |
| mono-arm64-q_pszkae (20261120, + jump, direct-head, negative coords) | arm64 | 1200 | 1024 | 0 |
| mono-x86_64-68omi2qg (same) | x86_64 | 1200 | 1024 | 0 |

4,400 cases, 3,666 in scope, 0 failures; x86_64 case lines byte-identical to arm64. Families: bare, armor,
vanity over armor, loadout-shared favorite armor, direct old-framing bodies (107–164, unreachable from items,
exercising the non-composite torso), direct heads (incl. UseSkinColor 274/277). Both facings, idle/walking/jump
frames (body frame indices 0, 5, 7, 19), reversed gravity, robes, invisibility, shadow > 0, immune alpha,
shimmer transparency, `gameMenu`, global brightness, hat hair and plain hair. Out-of-scope reasons are counted
in `replay-r6-*.txt`; a few native probe errors (NullReferenceException inside the real draw code from stand-in
asset arrays the probe left null) are excluded and counted.

## Negative controls (compiled, linked, replayed; `negatives.ndjson`)
Run 2 (final corpora): 24 single-edit mutants, 19 detected, 0 build failures, 5 survived:
- `armor-light-sample-double-y` — **equivalent (proved)**: trunc(trunc(a)/16) = trunc(a/16) for all real a.
- `immune-alpha-shadow` — equivalent **inside BoringSetup only** (the six GetImmuneAlpha colours are overwritten when
  shadow > 0). The public `immuneAlpha` / `immuneAlphaPure` shadow factor is now covered directly — see
  "Public immune-alpha functions" below, where this mutant is **detected**.
- `hatHair-table-entry` — unreachable within scope (head 13 is out of scope).
- `legs-offset-dropped` — unreachable within scope (legs 226 is out of scope).
- `hair-dye-packed-head0` — **unreachable (untestable here)**: needs `player.head == 0`; no item in the captured
  item table (650 head/body/legs items) produces head 0, so it is reachable only by direct writes.
Run 1 (first corpora) is kept: 17/24 detected; two of its survivors (`composite-frame5-column`,
`helmet-skin-colour`) were corpus gaps, fixed by adding jump frames and direct heads, and are detected in run 2.

## Public immune-alpha functions (Root review follow-up, 2026-11-20)
`ImmuneProbe.cs` calls the real `Player.GetImmuneAlpha(Color, float)` and `GetImmuneAlphaPure(Color, float)` in the
shipped Mono (APFS clones, sandbox, install/save hashes unchanged); `ReplayImmune.lean` (build-i1) replays the
**released, unchanged** `immuneAlpha` / `immuneAlphaPure` (formal hashes 1c557f8b… / 99866acd… / e9afc4e9…).
Inputs: immuneAlpha incl. edges (−5, 0, 124–127, 254, 255, 300), shimmerTransparency incl. 0.8f and its neighbours,
alphaReduction (shadow) incl. 0, 1e-7, 0.5, 0.99999994, 1, 1.25, −0.25, random colours/alpha.

| corpus | arch | cases | shadow > 0 | failures |
|---|---|---|---|---|
| immune-arm64-zhit4upz (seed 20261121) | arm64 | 20000 | 19368 | 0 |
| immune-x86_64-scoh66y3 (same) | x86_64 | 20000 | 19368 | 0 |

x86_64 corpus byte-identical to arm64. Compiled negative controls (`immune_negatives.py`, `immune-negatives.ndjson`):
5/6 detected, including the run-2 survivor `immune-alpha-shadow` and the
same edit on the Pure variant. Survivor `immune-alpha-shadow-ge` (`shadow > 0` → `shadow >= 0`) is **equivalent
(proved)**: at shadow = ±0 the factor is 1 − 0 = 1 and a·1 = a exactly; NaN fails both comparisons.
Build note: `OriginalPlayerArmorDraw/Tables.lean` is evicted to `dataless` by the file provider (reads block);
build-i1 used a byte copy of build-r6's copy, checked against the released hash e9afc4e9…; per Root's rule
(2026-11-20) **build-i2** clones it with `cp -c -p` and records source + sha256 (`mirroredDataless` in the receipt).
build-i2's ReplayImmune executable is byte-identical to build-i1's (6639e171…) and its replays equal build-i1's.
Each immune run directory has a post-hoc `runtimeconfig-record.json` (copy hash e901732d…).

## Bugs found during validation (fixed before release)
- Female-only `+2` composite row shift (first transcription applied it always).
- Probe: `Main.gameMenu` defaulted to true in the bootstrapped game (lighting bypassed); now set per case.

## Builds
`build.py` (released-leaf recipe, links with `-L <toolchain>/lib`) → build-r1…r6 (all kept). Root's
`private_build.py` is not used here (it cannot link a driver, see the TileLightSources report).
Since Root's disk policy, new Mono run directories clone binaries with `cp -c -p` (APFS copy-on-write, hash
verified, distinct inode). A capture that failed with ENOSPC (`mono-arm64-63zk7j6d`) is kept.

## Pending (not this leaf)
Frame animation itself (input), other draw layers (arms, accessories, wings, held items), DrawDataCache
rendering and shaders, `Main.rand` effect spawns, Main's session wiring.
