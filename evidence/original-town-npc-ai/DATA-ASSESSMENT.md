# OriginalTownNpcAI — data assessment (LEAFKIT 6.5), 2026-11-21

## Usage (df -k /System/Volumes/Data, KB; du -sk of the leaf)
| when | df used | df avail | leaf du |
|---|---|---|---|
| task start (2026-11-20 23:21) | 417,917,492 | 525,619,588 | 1,723,052 |
| before cleanup (after n4 + release + verify, 00:0x) | 423,403,896 | 520,132,156 | 2,624,220 |
| after cleanup (00:3x) | 419,248,116 | 524,287,936 | 1,108,292 |

Other sessions write to the same volume at the same time, so the df deltas are not this task's alone.
- `lk gc` (gc/GC-20261121-001734.json): packed 1,917,958,437 B into 4 archives (501,220,220 B);
  privateBytesFreed 1,711,132,672 B (lower bound), freedBytesStatvfs 1,409,519,616 B, sharedOrLinked not freed 206,825,765 B.
- Host copies deleted (deleted-manifest.json): 10 files, 134,794,240 B by st_size, but they were APFS clones of the
  host files: df changed by about 1 MB. du dropped, real free space did not.
- Leaf: 1.72 GB at the start, 1.11 GB now (−615 MB); the volume shows about 524 GB free.

## Kept (evidence)
RELEASE.json (n4, build b2), source-sha256.json, INTERFACE.md, REPORT.md, leaf.json, negatives.json, Probe.cs, Patch.cs,
Replay.lean, gen_cases.py, gen_extra.py, cases*.ndjson, checks/ (3 scripts + .out), tools/, il/, every *.log, the pinned
captures (main + extra, both arches), negatives/n2..n4 + s1..s4 results/mutant sources/logs, builds/b2/replay (bound),
receipts of b1/dev/b2, superseded-RELEASE-n2.json, superseded-captures/ (corpora, capture.json, logs of 5 iteration
captures, 19 MB), gc/ archives + manifest.

## Deleted
- Through `lk gc` (archived, restorable with `lk restore`): mutant executables of n2/n3/n4/s1–s4, the old Lean
  executables (builds/b1, builds/dev replay), build intermediates.
- Host copies in superseded-captures/ (vanilla-Terraria.exe, Mono.Cecil.dll; listed with sha256 in deleted-manifest.json).

## Deleted after Root's approval (2026-11-21)
- failed-captures/ (94 files, 120,464,834 B st_size / du 117,856 KB; gzip'd debug captures from the earlier session
  town-ai-homeless). Not referenced by RELEASE.json, source-sha256.json, leaf.json, receipts or verify logs; listed with
  sha256 in deleted-manifest.json. df used 418,510,260 → 418,496,396 KB right after `rm` (−13,864 KB; other sessions write
  concurrently, so this is approximate). Leaf du 1,108,292 → 990,472 KB. `lk verify . --read-only` afterwards:
  ACCEPT-WITH-NOTES (verify-after-failed-captures.log).

## Still undecided
- captures/main-* hold plain corpus.ndjson (163 MB each, older capture format); they are bound by RELEASE as is.
