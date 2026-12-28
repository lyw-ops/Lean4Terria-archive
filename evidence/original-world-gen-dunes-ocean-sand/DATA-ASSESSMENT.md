# Data assessment (LEAFKIT 6.5) — world-gen-dunes-ocean-sand, 2026-11-20 ~22:50

| | start | end |
|---|---|---|
| `df` Data volume avail (shared with other running sessions, so noisy ±10 GiB) | 495 GiB (`df -h` 15:2x-session start: 926Gi total, 408Gi used) / 517 826 532 KiB at `lk new` | see report (measured after cleanup) |
| `du -sk` leaf dir | 0 (new) | 22 400 KiB |
| leaf peak (before gc) | — | 51 060 KiB |

Realised by `lk gc`: privateBytesFreed 29 515 776 B (28.1 MiB), freedBytesStatvfs 14 700 544 B (14.0 MiB, other processes were writing),
sharedOrLinkedBytesNotFreed 12 938 570 B (APFS clones of the toolchain objects). Per-member hashes: `gc/GC-20261120-225059.json`.

## Kept (evidence)
RELEASE.json, source-sha256.json, INTERFACE.md, REPORT.md, leaf.json, negatives.json, negatives/n1-n3 (results + variant sources/patches),
captures/main-arm64-*, main-x86_64-* (`corpus.ndjson.gz` 60 records each, capture.json, input-integrity.json, native.log, Probe/ProbeHost/Fixtures sources),
builds/b3 (receipt + the bound replay program 0.45 MB, dynamically linked), Probe.cs/ProbeLeaf.cs/make_probe.py/gen_cases.py/cases.ndjson/Replay.lean, gc/ archive.
## Deleted (rebuildable)
Mutant executables (63 files, 29.3 MB) and build intermediates (20 files, 13.2 MB) via `lk gc` (archived: gc/GC-…-000.tar.gz, 12.9 MB);
superseded corpora/builds of earlier iterations, failed capture dirs, early `formal/` copy and scratch IL dumps — listed in `deleted-manifest.json`
(the hand-removed items were small and are listed with approximate sizes; their sha256 were not recorded before removal).
## Archived
`gc/GC-20261120-225059-000.tar.gz` (mutant executables + intermediates; `lk restore` / `lk rebuild-control`).
## Not touched
Steam install, real saves (input-integrity.json: unchanged), other leaves, shared build dir, `leafkit/cache` (content-addressed unit cache shared by all leaves),
`leafkit/toolchain/il/out.txt` (leafkit's own work file).
