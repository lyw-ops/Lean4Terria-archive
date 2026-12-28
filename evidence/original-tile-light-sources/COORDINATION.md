# OriginalTileLightSources handoff checkpoint (WIP; not released)

**Handover state:** Root transferred this leaf to another Claude session to conserve GPT/Codex quota. Per the handover, no new build or native run was started after the already-running/current attempt. This file is the final checkpoint for this worker.

## Current source identity

- Formal source: `Lean4Terria/OriginalTileLightSources.lean`
- SHA-256 at handoff: `2a3ac8e6f4c79ec5cf87d1a0ec2f46687646d5889959d1dc2d2f5243a216b523`
- Lines: 294
- Original executable identity: `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`
- Pinned released dependency intended: `OriginalLightMap` SHA `17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0`

The source is explicitly WIP. It must not be presented as complete or imported into shared game code. Earlier rejected 99-line source and all failed build directories remain preserved.

## Last build result

Latest attempt: supplied private builder, command equivalent to:

`python3 private_build.py sources .lake/original-tile-light-sources/build-r5`

Run from the assigned task directory. Result: **compile failed**; no native run was made. Build log:

- `build-r5/build.log`
- SHA-256 `885489e1c6d59f45f9975026e869c05613e8b035993b62c15a098e1577fce0ac`

The pinned `OriginalLightMap` unit built successfully in this attempt. The owned source failed before a valid olean/C/object closure or receipt was produced.

## Exact compile failures remaining

The build-r5 log reports:

1. `RGB.done` / `Vector3.done` unresolved at surface and hell return sites. The local `Result`/`Pending` definitions or constructor inference must be repaired; use explicit `Result.done`/`Result.pending` where necessary.
2. Mutable `r` is shadowed in `applySurface` (line 132 in the frozen build source); rename the final pattern result rather than shadowing the mutable binding.
3. Float32/Float mismatch remains in the altitude comparison: `y.toFloat` is `Float` while `worldSurface` is `Float32`; use the exact source model conversion consistently.
4. The private builder freezes the source at invocation, so a future attempt must use a fresh build directory after source repair. Existing `build-r3`, `build-r4`, and `build-r5` are immutable evidence and must remain.

## Known semantic incompleteness / wrong spots

Even after compile repair, this is not acceptance-ready:

- `staticTile` is only a coarse, partly guessed grouping, not the full 5,124-line ApplyTileLight switch. Several branches are explicitly `Pending`, and many grouped constants/frame checks are not faithful.
- `applyWall` only includes a subset of the complete wall switch, does not yet preserve every native branch’s exact `LightIsBlocked`, paint, dynamic, or random behavior.
- `applySurface` and `applyHell` do not yet exactly preserve all short-circuit order and neighboring-liquid checks. Their wall/invisible-wall logic requires review against complete CIL.
- RNG state is coordinate-modified with `withModifierXY`, but all native random sites and stream advancement are not yet transcribed. Current wall paths mostly return the input RNG unchanged.
- Dynamic dependencies (TorchColor, LiquidRenderer shimmer base colour, portal/HSL, cage mode, animation tables, day/weather/time, SolidTile3 and paint) are represented as required provider fields or pending markers, but not all are correctly invoked in branch order.
- No real native Mono driver, targeted positive/negative comparisons, current-runtime float-bit report, or native release evidence exists.
- No `RELEASE.json` was written; correctly so.

## Exact next work for successor (not started here)

1. Repair only the compile errors above, then rerun the supplied private builder in a fresh task subdirectory.
2. Replace coarse/guessed tile and wall groups with a complete readable transcription or provenance-bound generated constant tables; preserve explicit typed pending operations for genuinely unavailable dynamic callees.
3. Verify exact Float32 operations and FastRandom mutation/order against pinned `OriginalLightMap` and the complete IL.
4. Add a real native-comparison driver and private Mono validation with targeted branch-family positives and compiled negative controls; preserve all receipts and failures.
5. Produce release documents only if concrete native evidence supports them; otherwise retain truthful WIP.

**This worker stops here as instructed; no new build/native run was started after handover.**

---
## Claude takeover result (2026-11-19) — RELEASED leaf
The GPT checkpoint above is superseded (kept for history). The formal sources were rewritten from complete CIL;
see REPORT.md / RELEASE.json / INTERFACE.md / source-sha256.json. 270,782 native shipped-Mono calls (arm64 +
x86_64) with 0 failures; 31 compiled negative controls: 30 detected, 1 SURVIVED (hsl rounding, analysed).
Not integrated; Main owns any wiring.
