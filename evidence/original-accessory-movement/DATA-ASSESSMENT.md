# OriginalAccessoryMovement — data assessment at task end (LEAFKIT 6.5), 2026-11-20 ~22:50

## 1. Occupancy
| | before the task (21:5x) | after cleanup (22:50) |
|---|---|---|
| `df -k /System/Volumes/Data` available | 519 057 716 KB (495.0 GiB) | 513 859 260 KB (490.1 GiB) |
| leaf dir `du -sk` (counts APFS clones in full) | 13 358 320 KB (12.7 GiB) | 4 952 856 KB (4.7 GiB) |
| leaf dir APFS private bytes (getattrlist privatesize) | not measured at the start; ≈ 9.5 GB (reconstructed: 11.84 GB before cleanup minus ~2.3 GB this task added) | 0.79 GB (st_size 5.04 GB, the rest are clones) |

**Actual release: ≥ 11.05 GB of private bytes** (10.787 GB from the log compression + 0.259 GB from `lk gc`; gc's own
`freedBytesStatvfs` 1.19 GB is polluted by other sessions). `df` cannot be used to attribute the change: during this task
free space swung 511.4 → 524.8 → 513.9 GB because other sessions were capturing / cleaning at the same time, and this task
itself added ≈ 2.3 GB first (two new captures of ~1 GB each, builds, 48 mutant builds) before removing them. The statvfs
delta during the log compression alone was +19.2 GB (other sessions included); the private-bytes numbers are the reliable ones.

## 2. What was done, per class
**Deleted (rebuildable), manifest first:**
* `lk gc` (`gc/GC-20261120-224026.json`, archive `gc/GC-20261120-224026-000.tar.gz`, 90 MB, readback verified): build
  intermediates of `builds/b1` (src/ir/lib, 220 MB), 47 mutant executables (139 MB), 3 other Lean executables (15.6 MB). 1516 files,
  374.96 MB, private bytes freed 259.4 MB, 115.5 MB were shared/linked and freed nothing. Kept: the released
  `builds/b1/replay`, receipt, link.rsp, build.log, linkcheck.json.
* `native.log` of the 45 legacy capture / micro runs (`traj-*`, `micro-*`): 99.9 % identical `Invariant Failed: WorldItem
  index desync` lines. Compressed with `gzip -n -9` (lossless): 10.82 GB → 31.5 MB, sha256 of every plain file in
  `cleanup-logs-manifest.json` (`cleanup_logs.py`: manifest written before any delete, gz read back before the plain file
  was removed). `native.log.gz` replaces `native.log` in place. (Judgement call: LEAFKIT 6.5 lists "日志" as keep; they are
  kept, only compressed. The `legacyNativeLog` field in `captures/*/capture.json` still names `native.log`.)
* Deleted by hand: `INTERFACE.draft.md` (byte-identical copy of the stale INTERFACE.md that was rewritten); `RELEASE.json` /
  `source-sha256.json` of the reviewed version e761969b… were overwritten by the `leafkit/1` release (the reviewed
  hashes live on in `root-review/REVIEW.md`; `WIP-CHECKPOINT.md` describes the state in between).

**Kept (evidence):** `RELEASE.json`, `source-sha256.json`, `INTERFACE.md`, `REPORT.md`, `leaf.json`, `negatives.json`,
`DATA-ASSESSMENT.md`, `deleted-manifest.json`, `WIP-CHECKPOINT.md`, `root-review/`, `NOTES.md`; all corpora
(`traj-*/corpus.txt`, `captures/*/` wrappers with clones of the corpora), capture.json / input-integrity.json / jail and
mono profiles / host clone dirs (private bytes ≈ 0: APFS clones of the Steam files), `builds/b1/{replay,receipt.json,
link.rsp,build.log,linkcheck.json}`, `negatives/n1/results.json` + mutant sources + per-mutant logs, `negatives/t1`
(first 5-mutant trial run), legacy negatives (`negatives-run1/2/2b/3`, 570 MB private: per-mutant
`build-products.tar.zst` archives of the reviewed release's controls), `negatives.ndjson`, probe / capture / build
scripts, IL dumps (`*.flat`, `upd.flat`), `checks/`, `micro-*`, `feas-*`, `dump-*` (small after the log compression),
`build-r*` receipts and deleted-manifests of earlier cleanups.
**Archived (not rebuildable without effort):** the gc tarball above (mutant executables and `b1` intermediates; rebuildable
from sources, kept as a hash-checked shortcut for `lk verify`).

## 3. Remaining
Leaf: 4.95 GB `du` / 0.79 GB private. Largest private: `negatives-run1` 285 MB, `negatives-run2` 271 MB, `gc` 102 MB,
`negatives-run2b` 15 MB, the legacy `traj-*` capture dirs ~ 3–11 MB each. Nothing outside the leaf was created by this task
(scratch files in the session scratchpad only: TrajProbe.r13.cs, REPORT.r10.md, a few hundred KB).

## 4. Follow-up cleanup approved by Root (22:5x)
Legacy `negatives-run1/2/2b`: the 76 `build-products.tar.zst` (565.3 MB, private 565.5 MB; statvfs +565.0 MB) were deleted after
`deleted-manifest-legacy-negatives.json` (path, bytes, sha256, privateBytes; script `cleanup_legacy_negatives.py`). Kept there:
mutant sources, results, logs, receipt.json, link.rsp and each `build-products.manifest.json` (member list of the deleted archive).
Total private bytes released by this task: ≥ 11.62 GB. Leaf private now ≈ 0.22 GB.
