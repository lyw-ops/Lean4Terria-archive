# Data assessment — OriginalNpcAiFloatingEye (LEAFKIT 6.5), 2026-11-20 23:50

## 1. Occupancy

`df -k /System/Volumes/Data` (1 KiB blocks; the volume is shared by many sessions, so the df deltas include other sessions' work):

| moment | used | available |
| --- | ---: | ---: |
| task start (22:12) | 427,626,596 | 519,055,244 |
| before cleanup (23:45, after verify ACCEPT-WITH-NOTES) | 421,272,120 | 522,264,960 |
| after cleanup (23:50) | 419,756,348 | 523,780,732 |

`du -sk` of the leaf directory `.lake/original-npc-ai-floating-eye`: **238,328 KB → 18,624 KB** (nominal; `du` counts APFS clones in
full). No clone, scratch or temporary directory outside the leaf was created (no private host copy survives a capture; the
shared `leafkit/cache` was only read and written content-addressed, 5.7 GB, not touched by this cleanup).

**Actual space freed by this task's cleanup** (not `du`): `lk gc` manifest — `freedBytesStatvfs` 2,322,432 B,
`privateBytesFreed` 8,437,760 B (lower bound), `sharedOrLinkedBytesNotFreed` 4,615,051 B. The eight `vanilla-Terraria.exe`
copies (8 × 26,597,376 B = 212.8 MB nominal) are APFS clones of the Steam file and share its blocks: deleting them freed ≈ 0.
The df drop between "before" and "after" (1.5 GB) is dominated by other sessions and is not attributable to this task.

## 2. Classification

**Kept (evidence):** `RELEASE.json`, `source-sha256.json`, `INTERFACE.md`, `REPORT.md`, `leaf.json`, `negatives.json`,
`negatives/n1/results.json` and per-mutant source/patch/logs (840 KB), `builds/b1/{receipt.json, replay, link logs}` (348 KB),
the eight corpora `captures/*/corpus.ndjson.gz` with `capture.json`, `input-integrity.json`, `native.log`, `Probe.cs`,
`ProbeHost.cs`, `Fixtures.cs`, `Patch.cs`, `cases.ndjson`, `patch.log`, `compile.log` (10.8 MB in total), the sources
`Probe.cs Patch.cs Replay.lean gen_cases.py stats.py`, the case files `cases*.ndjson`, `il/` (168 KB), the capture and
negative-control logs, `stats-arm64.md`, and the formal module `Lean4Terria/OriginalNpcAiFloatingEye.lean`.

**Deleted (rebuildable), listed with path, size and sha256 in [deleted-manifest.json](deleted-manifest.json):**
- by `lk gc` (packed, read back, then removed): 20 build intermediates and 25 mutant executables, 13.05 MB;
- by hand (manifest first): `captures/*/vanilla-Terraria.exe` ×8 (duplicate host clones, hash kept in `capture.json`),
  `Mono.Cecil.dll` ×8, `Patch.dll` ×8, `Patch.runtimeconfig.json` ×8 (copies / compiled from kept sources), 215.75 MB nominal;
- scratch: the development captures `captures/dev-*` and three aborted full-corpus capture attempts (no `capture.json`,
  never bound), two empty logs, `dev-cases.ndjson`, a throw-away summary script, the stale `WIP-CHECKPOINT.md`.

**Archived (not rebuildable cheaply, kept packed):** `gc/GC-20261120-234447-000.tar.gz` (3.98 MB) with its manifest — the
build intermediates and mutant executables that `lk verify` can pull back (`lk restore`, `lk rebuild-control`).

## 3. Result

`lk verify` after the cleanup: **ACCEPT-WITH-NOTES** (same as before; 16 bound hashes now resolve through the gc manifest, three
sampled controls re-run from the archive and stay DETECTED). Notes are the two scan hints: a comment wording hit ("not ported") and
the one `Float` (the original's `Main.worldSurface` is a `double`).
