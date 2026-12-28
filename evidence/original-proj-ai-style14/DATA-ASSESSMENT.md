# Data assessment — OriginalProjAiStyle14 (LEAFKIT 6.5), 2026-11-21 02:20

## 1. Occupancy

`df -k /System/Volumes/Data` (1 KiB blocks; the volume is shared with many other sessions, so df deltas include their work):

| moment | used | available |
| --- | ---: | ---: |
| task start (02:03, before `lk new`) | 413,613,612 | 528,874,888 |
| before cleanup (02:19, after verify ACCEPT-WITH-NOTES) | 413,884,880 | 529,652,196 |
| after manual deletion (02:19) | 413,877,568 | 529,659,508 |
| after `lk gc` (02:19) | 413,866,844 | 529,670,232 |

`du -sk` of the leaf directory `.lake/original-proj-ai-style14`: peak **235,332 KB** (nominal; `du` counts the eight 26.6 MB
`vanilla-Terraria.exe` APFS clones in full) → **10,876 KB** after cleanup. Three development / aborted capture directories were
already deleted before the assessment (26,448 + 26,484 + 103,380 KB nominal, listed in the manifest). No clone, scratch or temporary
directory outside the leaf was created; the session scratchpad holds one 1 KB helper script. The shared `leafkit/cache` got the
content-addressed build units of this leaf (≈ 0.2 MB) and was not cleaned.

**Actual space freed by this task's cleanup** (not `du`): `lk gc` manifest — `freedBytesStatvfs` 4,485,120 B, `privateBytesFreed`
5,042,176 B (lower bound), `sharedOrLinkedBytesNotFreed` 2,644,921 B. The manual deletion (211 files, 223,958,224 B nominal, of
which 212.8 MB are the eight `vanilla-Terraria.exe` clones that share blocks with the Steam file) freed ≈ 0 beyond ~7 MB of
private files (df: −7,312 KB around it). Whole cleanup by df: 413,884,880 → 413,866,844 KB used (**≈ −18 MB**, noisy because other
sessions write concurrently); the task's own net footprint is the 10.9 MB that remain in the leaf.

## 2. Classification

**Kept (evidence):** `RELEASE.json`, `source-sha256.json`, `INTERFACE.md`, `REPORT.md`, `leaf.json`, `negatives.json`,
`negatives/n2/` (bound run: per-mutant source/patch/logs, `results.json`), `negatives/n1/results.json` and `negatives-n1.log`
(first run, two survivors explained in REPORT), `builds/b2/` (bound build: `receipt.json`, `replay`, link logs),
`builds/b1/{receipt.json,build.log,link.rsp}`, the eight corpora `captures/*/corpus.ndjson.gz` with `capture.json`,
`input-integrity.json`, `native.log`, `Probe.cs`, `ProbeHost.cs`, `Fixtures.cs`, `Patch.cs`, `cases.ndjson`, `patch.log`,
`compile.log`, `*.sb` (3.9 MB), the sources `Probe.cs Patch.cs Replay.lean gen_cases.py stats.py`, `cases*.ndjson`, `il/`
(2.4 MB), the capture and negative-control logs, `stats-arm64.md`, `runs/` (replay logs) and the formal module
`Lean4Terria/OriginalProjAiStyle14.lean`.

**Deleted (rebuildable), listed with path, size and sha256 in [deleted-manifest.json](deleted-manifest.json):**
- by `lk gc` (packed, read back, then removed): 20 build intermediates and 24 mutant executables, 7.69 MB;
- by hand (manifest first): `captures/*/vanilla-Terraria.exe` ×8 (duplicate host clones, hash kept in `capture.json`),
  `Mono.Cecil.dll` ×8, `Patch.dll` ×8, `Patch.runtimeconfig.json` ×8, the superseded build `builds/b1` (all but its receipt and
  logs) and the superseded negative run `negatives/n1` (all but `results.json`): 211 files, 223.96 MB nominal;
- scratch deleted earlier: two development captures `captures/t-arm64-*` and the aborted full-corpus capture
  `captures/main-arm64-20261121-021049` (killed at 534 of 3228 records; never bound).

**Archived (not rebuildable cheaply, kept packed):** `gc/GC-20261121-021909-000.tar.gz` (2.26 MB) with its manifest — the build
intermediates and the mutant executables that `lk verify` can pull back (`lk restore`, `lk rebuild-control`).

## 3. Result

`lk verify` after the cleanup: **ACCEPT-WITH-NOTES** (same as before). Notes: the replay driver's pass line contains the word
"refusals" (it counts the 17 `step = none` records, which are not original refusals), so verify prints "reports refusals/skips";
and two scan hints — one comment wording hit ("not ported") and `Float64` for the two `double` seam literals `±0.01`.

## 4. Lessons

* A scene rebuild (200×150) per probe case dominates capture time (~1 s each); reusing the world across consecutive direct-call
  cases of one fixture cut a 3 228-case capture from ~1 h to ~20 s per architecture. Chunk captures and start the architectures in
  parallel with `(nohup … &)`.
