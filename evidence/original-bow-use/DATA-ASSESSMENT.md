# Data assessment — OriginalBowUse v2 revision 2 re-publication (2026-11-20, LEAFKIT.md 6.5)

## 1. Disk before / after

| | before (22:09) | after (22:40) |
|---|---|---|
| `df -k /System/Volumes/Data` used / available | 427,673,480 K / 519,008,360 K | 427,455,936 K / 502,449,648 K |
| `.lake/original-bow-use` apparent (du) | 10,886,044 K | 3,143,764 K |
| `.lake/original-bow-use` private APFS bytes | 5,643 MB | 2,618 MB (of which gc/ archives 2,671 MB) |
| `.lake/original-bow-arrow-audio` apparent (du) | 13,644,564 K | 7,588,148 K |
| `.lake/original-bow-arrow-audio` private APFS bytes | 6,910 MB | 3,823 MB |

**Actually released (private bytes, the only reliable measure):**
- lk gc of original-bow-use: 5,203 MB private freed, 2,542 MB written as 20 verified archives → net about 2.66 GB.
- manual cleanup (cleanup_v2.py + old private cache): 3,827 MB private freed, nothing written.
- Net for the two leaf directories: 12,553 MB → 6,441 MB private = **about 6.1 GB released**.
- `df` shows available space **down** by 16.6 GB over the task (519.0 → 502.4 GB), because other sessions wrote to the volume
  at the same time; df cannot isolate this task's effect. `du` counts APFS clones in full (apparent −10.9 GB) and is not the
  measure either. The private-byte figures above come from `getattrlist ATTR_CMNEXT_PRIVATESIZE` (as in lk gc) and a before/after
  df on the cleanup_v2.py step alone (+3.61 GB available vs 3.63 GB private bytes deleted) agree.

## 2. What was kept / deleted / archived

**Kept (evidence)**
- original-bow-use: RELEASE.json (rev 2), RELEASE.v2.0.json, RELEASE.v1.json, INTERFACE(.v1).md, REPORT.md, FAILURES.md,
  REPUBLISH-v2.md, scripts (release_v2_rev2.py, v2_controls_index.py, cleanup_v2.py, controls.py, private_build.py, …),
  controls/{r1,r2,v2}/ (results and mutant sources), runs/, logs, il/, root-review/, all 16 capture directories with native.json,
  capture.json, input-integrity.json, probe, logs (two bound silent captures keep their host/ too), adapter-v1.json.bak.
- original-bow-arrow-audio (shared with OriginalPlayerArrows v2, only touched as listed below): rel-bow, rel-audio, rel-arrows
  builds, r-arrows, all PlayerArrows controls (31 executables ≈ 3.2 GB private), the audible corpora, all results/sources/logs.
  Receipts, link.rsp and build.log of every deleted build stay.
- `.lake/leafkit/legacy/original-bow-use.json` (new adapter).

**Archived (lk gc, gc/GC-20261120-221941.json, 9,309 files, all read back before deletion, restorable with `lk restore`)**
- v1 builds b01–b07 (4 Lean executables, compile intermediates, 9,259 files, 4.7 GB), 46 v1 mutant executables (runs r1 and r2
  on the v1 source, 4.7 GB). Kept: gc/ 2.54 GB.

**Deleted (rebuildable; every file listed with sha256 in deleted-manifest.json before deletion)**
- A. 6,081 files: executables and intermediates of the 29 BowUse controls (builds/ctl-r1-use-sound-*, ctl-g1-OriginalBowUse-*)
  and the superseded scratch builds a02 and r-bow in original-bow-arrow-audio (3,233 MB private). Each control rebuilds from its
  stored mutant source in about 35 s (`lk rebuild-control`; `lk verify --all-negatives` rebuilt all 29 and got 29 DETECTED).
- B. 174 files: host/ duplicate Terraria host clones of the five failed captures and diag-arm64 in original-bow-use (393 MB).
- C. 5 files: scratch of `lk rebuild-control` created during this task (3 MB).
- D. 420 files: old private_build.py compile cache of the v1 closure, original-bow-use/cache (198 MB).

**Not touched, open question for Root**
- original-bow-arrow-audio holds 3.8 GB private that belongs to OriginalPlayerArrows v2 (23 + 8 arrow mutant executables
  ≈ 3.2 GB, rel-arrows and r-arrows ≈ 0.2 GB, cache 148 MB). This directory has no RELEASE.json of its own, so lk gc cannot be
  run on it. Whoever re-publishes PlayerArrows should gc or delete them (they rebuild the same way).
- The two bound silent captures still keep host/ (clones, 9.5 MB private each).

## 3. After the cleanup
`lk verify .lake/original-bow-use --all-negatives` (rebuilds the 29 deleted control executables into scratch): ACCEPT-WITH-NOTES.
