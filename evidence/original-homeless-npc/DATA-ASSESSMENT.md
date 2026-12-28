# OriginalHomelessNpc — data assessment (LEAFKIT 6.5), 2026-11-21

## Usage (KiB)
| point | df used (/System/Volumes/Data) | du leaf |
|---|---|---|
| prior session start (checkpoint baseline) | 428399916 | 4789440 |
| this session start (23:13) | 419680620 | 4981684 |
| after release, before cleanup | 423853024 | 5863528 |
| after cleanup + gc | 424324876 (other sessions writing) | 4651280 |

Actually freed (private bytes):
- manifest deletion: df changed by 509480 KiB (423853024 → 423343544), measured immediately around the deletion.
- `lk gc`: `privateBytesFreed` 132513792 B (statvfs 88399872 B; `sharedOrLinkedBytesNotFreed` 55648830 B).
- Total about 0.63 GiB. The du drop (1.16 GiB) is larger because the deleted capture dirs held APFS clones of Terraria.exe.

## Deleted (manifest: `deleted-manifest.json`, 617 files, path/size/sha256; gc manifest `gc/GC-20261121-001411.json`)
- captures: smoke-arm64-* (4), smoke2-*, smoke3-* (own smoke runs); main-arm64-20261120-221705 (first full corpus, made with the faulty
  v1 patch: 58 town-pet NREs; superseded); 4 capture dirs aborted to change Patch/Probe.
- builds/dev1, builds/dev2 (own dev builds; the release uses builds/b1).
- legacy compiled builds: build-replay, build-replay-h2, build-smoke (Mach-O, .olean, .o, generated .c; the legacy replay binary
  sha is kept in legacy-release/source-sha256.json).
- gc archive: negative-control executables and intermediates, in gc/GC-20261121-001411-000.tar.gz (55 MB, restorable with `lk restore`).

## Kept
- Evidence of this release: RELEASE.json, source-sha256.json, INTERFACE.md, REPORT.md, leaf.json, Probe.cs, Patch.cs, Replay.lean,
  negatives.json, gen_cases.py, cases.ndjson, town-survey.json, il-*.txt, compare_legacy.py, make_negatives.py,
  captures/main-arm64-20261120-232103 + main-x86_64-20261120-232106, builds/b1, negatives/n1 (results, sources), logs, *.bak.
- Legacy evidence (pre-leafkit release, superseded; NOT bound by the new release), awaiting Root's decision:
  - controls-run2-superseded (2.45 GiB .gz), controls-v1-superseded (1.25 GiB .gz), superseded (147 MiB .gz): packed legacy control runs.
  - failed-captures (227 MiB: host .exe/.dll copies + json), hspawn-*/hunspawn-*/hdbg-* (≈30 MiB each, mostly Terraria.exe copies;
    their native.json rows are read by compare_legacy.py), controls/, legacy-release/, the legacy scripts and scenario files.
  - If Root OKs, those legacy directories (≈4.1 GiB by du) can be deleted after a manifest. Keep the hspawn-* native.json files if the legacy cross-check should stay reproducible.
