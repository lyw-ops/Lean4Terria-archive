# Data assessment — OriginalZombieVariants (2026-11-21 00:20)

## Disk (df -k /System/Volumes/Data; other sessions write to the same volume, so only the leaf numbers are exact)
| | volume used | volume free | leaf `du -sk` |
|---|---|---|---|
| task start (2026-11-20 22:09) | 427 198 932 KiB | 519 482 908 KiB | 245 776 KiB |
| peak, before `lk gc` (00:18) | 423 793 788 KiB | 519 742 264 KiB | 809 248 KiB |
| after `lk gc` + hand removal | 420 284 180 KiB | 523 251 872 KiB | 249 240 KiB |

- **Actually freed by this task's cleanup:** `lk gc` reports `freedBytesStatvfs` 429 522 944 B (≈ 410 MiB; `df` free grew 3.5 GiB over the same minutes, mostly other sessions), `privateBytesFreed` 389 308 416 B, `sharedOrLinkedBytesNotFreed` 377 600 014 B (APFS clones / hard links, not freed). The hand-removed duplicate captures added ≈ 10 MB.
- **Left in the leaf:** 249 240 KiB, of which 214 520 KiB are the two `gc/` archives (205 114 379 B, executables and intermediates, restorable with `lk restore`).

## Keep (evidence)
RELEASE.json, source-sha256.json, INTERFACE.md, REPORT.md, WIP.md, leaf.json, negatives.json, `negatives/n1` and `n2` (results.json, variant sources, patches, logs), `builds/b4` (receipt, replay program, link.rsp, build.log),
pinned captures (`main-arm64-20261120-234949`, `main-x86_64-20261120-235732`, `extra-*`, `scan-arm64-20261120-224719`), older-stage captures (`main-arm64-20261120-111814/112341/224719`, `main-x86_64-20261120-221012`, `scan-arm64-20261120-104942`, `debug-arm64-20261120-105544`, small, evidence of earlier probe versions), `il/`, cases, scripts (`gen_cases.py`, `gen_tables.py`, `tools/`), logs, `lootseeds.json`, `npc-textures.json`.

## Delete (rebuildable) — done, listed in deleted-manifest.json
- 94 mutant executables, 2 old Lean replay executables (builds b1, b3) and compile intermediates (`*.o *.olean *.ilean`, generated `.c`): packed by `lk gc` (read-back verified), then removed.
- Duplicate captures `main-arm64-20261120-230153`, `main-x86_64-20261120-230941` (corpus identical to the pinned ones), throwaway debug captures, failed build `b2`.
- Not in the leaf but cleaned: scratch decompressed corpus under the session scratchpad (`gt/`, `c.ndjson`, ≈ 30 MB).

## Archive
`gc/GC-20261121-001829-000.tar.gz`, `-001.tar.gz` (+ `GC-20261121-001829.json`).

## Not touched
Steam install and real saves (hash-checked by every capture), other leaves, shared sources and `.lake/build`.
