# Data assessment — OriginalNpcAiStyle64 (LEAFKIT 6.5), 2026-11-21 03:20

## 1. Occupancy

`df -k /System/Volumes/Data` (1 KiB blocks; the volume is shared with many other sessions, so df deltas include their work):

| moment | used | available |
| --- | ---: | ---: |
| task start (02:03, before `lk new`) | 413,622,228 | 528,866,272 |
| before cleanup (03:15, after verify ACCEPT-WITH-NOTES) | 408,702,152 | 534,834,920 |
| after manual deletion (03:16) | 408,406,188 | 535,130,884 |
| after `lk gc` (03:19) | 408,385,060 | 535,152,012 |

`du -sk` of the leaf `.lake/original-npc-ai-style64`: peak **1,714,000 KB** nominal (`du` counts every `vanilla-Terraria.exe` APFS clone in full:
about 60 capture directories × 26.6 MB) → **48,500 KB** after the manual deletion → **26,668 KB** after `lk gc`.
No clone, scratch or temporary directory outside the leaf was created; the session scratchpad holds a few tiny helper files (`cleanup.py`, `t*.lean`) and one 400 KB test build
(`t2`, deleted). The shared `leafkit/cache` got the content-addressed build units of this leaf (≈ 0.5 MB) and was not cleaned.

**Actual space freed by this task's cleanup** (not `du`): `lk gc` manifest — `freedBytesStatvfs` 15,335,424 B, `privateBytesFreed` 26,816,512 B (lower bound),
`sharedOrLinkedBytesNotFreed` 6,420,381 B. The manual deletion (808 files, 1,702,779,734 B nominal) is almost entirely APFS clones of the Steam `Terraria.exe` and freed
little real space: df −295,964 KB around it (noisy, other sessions write concurrently). Whole cleanup by df: 408,702,152 → 408,385,060 KB used (**≈ −317 MB**, includes other sessions);
the task's own net footprint is the 26.7 MB that remain in the leaf.

## 2. Classification

**Kept (evidence):** `RELEASE.json`, `source-sha256.json`, `INTERFACE.md`, `REPORT.md`, `leaf.json`, `negatives.json`, `make_negatives.py`, `negatives/n1/` (per-mutant source and logs, `results.json`),
`negatives-n1.log`, `builds/b4/{receipt.json,build.log,link.rsp,replay}`, the eight corpora `captures/*-20261121-0255*/corpus.ndjson.gz` with `capture.json`, `input-integrity.json`,
`native.log`, `Probe.cs`, `ProbeHost.cs`, `Fixtures.cs`, `Patch.cs`, `cases.ndjson`, `patch.log`, `compile.log`, `*.sb`, the sources `Probe.cs Patch.cs Replay.lean gen_cases.py stats.py`,
`cases*.ndjson`, `checks/` (equivalence proofs), `il/`, the capture logs, `stats-*.md`, and the formal module `Lean4Terria/OriginalNpcAiStyle64.lean`.

**Deleted (rebuildable), listed with path, size and sha256 in [deleted-manifest.json](deleted-manifest.json):**
- by hand (manifest first): 30 abandoned or superseded capture directories (3 `dbg-*` development runs, runs killed by a probe fix — a hit that killed the critter, the process-wide
  `netMode` leaking between cases — and four complete captures made with earlier probe versions), the duplicate `vanilla-Terraria.exe`, `Mono.Cecil.dll`, `Patch.dll` and
  `Patch.runtimeconfig.json` of the eight bound captures (hashes stay in `capture.json`), and the superseded builds `builds/b1`–`b3`: 808 files, 1.70 GB nominal;
- by `lk gc` (packed, read back, then removed): 20 build intermediates of `builds/b4` and 66 mutant executables, 33.2 MB.

**Archived (not cheaply rebuilt, kept packed):** `gc/GC-20261121-031722-000.tar.gz` (11.0 MB) with its manifest `gc/GC-20261121-031722.json` — `lk verify` pulls back what it needs
(`lk restore`, `lk rebuild-control`).

## 3. Result

`lk verify` after the cleanup: see the release note (ACCEPT-WITH-NOTES before and after; the only note is the scan hint `Float64` for the `double` `Main.worldSurface` compare).

## 4. Lessons

* `Main.netMode` (and any other process-wide static a probe sets for one case) must be reset by every case: a single `netMode = 1` single call silently turned the rest of a
  520-case chunk into client-mode calls, which the first negative-control run exposed as "survivors" of NaN-ordering mutants.
* `pkill` of `leafkit capture` leaves the native probe running (an orphan kept eating a core); kill the `LeafProbe` child too.
* Reuse the built fixture world between consecutive cases on the same fixture (and sort single calls by scene): single-call captures take 20 s instead of 20 min.
* Run the two architectures of the long trajectory capture as two parallel `--arch` processes.
