# Data assessment — OriginalPlayerArrows v2 revision 2 re-publication (2026-11-20, LEAFKIT.md 6.5)

## 1. Disk before / after

| | before (23:24) | after (23:36) |
|---|---|---|
| `df -k /System/Volumes/Data` used / available | 417,915,008 K / 525,622,072 K | 417,818,256 K / 525,718,824 K |
| `.lake/original-bow-arrow-audio` apparent (du) | 7,588,148 K | 2,295,608 K |
| same directory, private APFS bytes | ≈ 3.82 GB (measured 22:40 by the BowUse task; untouched since) | 2.13 GB (of which gc/ archives 1.75 GB) |

**Actually released (private bytes; `du` counts APFS clones in full and is not the measure):**
- `lk gc` (gc/GC-20261120-232827.json): 6.76 GB packed → 14 verified chunks, 1.75 GB written; `privateBytesFreed` 3.34 GB, `sharedOrLinkedBytesNotFreed` 3.42 GB.
- manual: old compile cache `cache/` 0.44 GB private (deleted-manifest.json).
- Net for the directory: 3.82 GB → 2.13 GB private = **about 1.7 GB released** (the 3.82 figure is carried over from the previous task, not re-measured today).
- `df`: available +96 MB over the task (used −97 MB). That is the net of the above and of other sessions writing at the same time
  (the cleanup step alone: statvfs +445 MB for the 441 MB cache), so df cannot isolate this task. Freed bytes of the gc step by statvfs were 0.74 GB while it wrote 1.75 GB of archives.

## 2. Kept / deleted / archived

**Kept (evidence)**
- RELEASE.json (v2 rev 2), REPUBLISH-arrows-v2.md, REPORT.md, FAILURES.md, COORDINATION.md, WIP.md, scripts (release_arrows_v2_rev2.py, release_v2.py,
  cleanup_arrows_v2.py, controls.py, controls_regress.py, private_build.py, capture_audio.py, safeio.py), ReplayAudio/BowUse/PlayerArrows .lean, AudioProbe/AudioPatch .cs,
  controls/{r1,g1,arrows}/ (results, the 45 + 14 mutant sources, the index), runs/, logs, the three capture directories (audible corpora, capture.json, probe, logs; host/ clones are 1 MB private each and stay),
  builds/{rel-arrows,rel-audio,rel-bow}: replay executable, receipt, link.rsp, build.log and the restored src/ (119 small .lean files, 2.9 MB; BowUse's verify binds them),
  builds/ctl-* and s01/s02/a01/a02/r-*: receipts, link.rsp, build.log only.
- original-player-arrows/ (v2.0 RELEASE, silent corpora) and original-bow-use/ were not written.

**Archived (lk gc, restorable with `lk restore`; verify takes the mutant executables from the archive)**
- 31 PlayerArrows control executables (3.19 GB, ≈ 100 MB each), 3 other Lean executables (s01, s02, r-arrows, 0.11 GB), 7,481 build intermediates (3.45 GB: src/ir/lib of every build).
- Why the controls were archived and not deleted: `lk rebuild-control` rebuilds with ONE driver per adapter (ReplayAudio.lean). The 23 g1 mutants need ReplayPlayerArrows.lean
  and fail ReplayAudio on the silent corpus for an unrelated reason ("uncaught exception: Item.base 39 …"; the same line for three different mutants), so a rebuilt control would
  "detect" the wrong thing. The archive keeps the original executables, whose own proper-corpus runs (index field `first`) were taken by release_arrows_v2_rev2.py.

**Deleted (rebuildable, listed with sha256 in deleted-manifest.json before deletion)**
- cache/ — 975 files, 439 MB (old private_build.py content-addressed compile cache; not bound by RELEASE.json).
- 3 `lk rebuild-control` probe rebuilds in .lake/leafkit/scratch (≈ 8 MB, made by me, removed before the manifest; noted there).

## 3. After the cleanup
`lk verify .lake/original-bow-arrow-audio` (default sample): ACCEPT-WITH-NOTES; `--all-negatives` (all 31 executables from the gc archive, hash-checked): 31 DETECTED, ACCEPT-WITH-NOTES.
Only notes: two scan hints in OriginalPlayerArrows.lean (a comment containing "immune" wording; `def flags : Flags := {}`), unchanged since v2.0.
`lk verify .lake/original-bow-use` is byte-identical to its 23:24 result (ACCEPT-WITH-NOTES) after restoring the three builds' src/.
