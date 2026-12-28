# DATA-ASSESSMENT — worldgen passes Wavy Caves + Generate Ice Biome (2026-11-21)

## Occupancy
| moment | `df -k /System/Volumes/Data` used KB | free | leaf dir `du -sk` |
|---|---|---|---|
| task start 02:09 | 413,615,960 | 504.4 GiB | (no leaf) |
| before leaf gc 02:50 | 407,927,388 | 510.8 GiB | 246,796 KB |
| after gc + clone removal 02:57 | 408,556,420 | 510.2 GiB | 174,160 KB |

The volume is shared with other running sessions (their captures/builds move `df` by several GB either way), so the task-start→end difference of `df` is **not** attributable to this task.
Attributable numbers: lk gc `privateBytesFreed` 15,437,824 B (statvfs 4,808,704 B; 13,088,878 B shared/linked, not freed); removing the duplicated vanilla exe copies freed ≈0 (APFS clones: df moved 0.7 MB).
Transient peak: each capture wrote a ~1.2 GB plaintext `corpus.ndjson` (31 worlds × 3 snapshots) that lk gzip-compresses (72 MB) and deletes after read-back; one aborted first capture (1.18 GB plaintext, killed before compression, from a probe bug: KillTile threw without `isGeneratingOrLoadingWorld`) and two probe-compile failures were deleted at once (≈1.2 GB, no manifest: they never produced evidence; recorded here).

## Keep (evidence)
RELEASE.json, source-sha256.json, INTERFACE.md, REPORT.md, leaf.json, negatives.json, `negatives/n1/results.json` + variant sources/patches, Probe.cs, ProbeLeaf.cs, Patch.cs, Replay.lean, gen_cases.py, make_probe.py, cases.ndjson, `il/` IL dumps, `captures/*/{corpus.ndjson.gz (2 × 82 MB, the replay inputs), capture.json, input-integrity.json, native.log, compile.log, Probe/ProbeHost/Fixtures/Patch.cs, cases.ndjson}`, `builds/b1/receipt.json` + the released `builds/b1/replay` (dynamic, 0.4 MB), `gc/GC-20261121-025221.*`.

## Deleted (rebuildable, manifests written before deletion)
* lk gc `gc/GC-20261121-025221.json`: 56 files / 28,526,702 B (20 build intermediates 13.2 MB, 36 mutant executables 15.3 MB) → archived in `gc/GC-20261121-025221-000.tar.gz` (8.1 MB), read back before deletion.
* `deleted-manifest.json`: 6 files / 53,933,056 B in `captures/*` (vanilla-Terraria.exe copy of the Steam exe, Patch.dll, Mono.Cecil.dll; sha256 recorded).
* scratch: `/tmp/.../scratchpad` logs and a small analysis script (< 1 MB, left to the OS temp cleanup).

## Archived
`gc/GC-20261121-025221-000.tar.gz` (mutant executables + build intermediates; `lk restore` / `lk rebuild-control` can recreate).

## Left alone
Steam install and real saves (hashes unchanged: `input-integrity.json` unchanged = true in both captures), other leaves, shared `.lake/build`, leafkit cache.
Question for Root: none; the two 82 MB corpora are the main remaining mass (they are the replay inputs).
