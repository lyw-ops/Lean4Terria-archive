# Data assessment — main A2 (G02/S00–S05 freeze, B-ZONEs, EoC wiring), 2026-11-20

Volume /System/Volumes/Data, available KiB: start 520394056 (22:12) → after deletion 524695340 (~23:50).
The +4.1 GiB net change includes other sessions' activity; this task's own deletion freed **2428 MiB** (statvfs delta
measured around the deletion, deleted-manifest.json: 81 files, 2574 MiB st_size).

## Kept (evidence)
- pickup-dust-client/g02-frozen-build (1.12 GiB du; frozen closure, receipt, tested app) — bound by RELEASE.
- g02-release/: RELEASE.md, logs, captures.txt, negatives.py, run-replays.py, chain-1.sh, results.json of both
  negative runs + mutant sources/rsp/logs, the 4 SURVIVED mutant executables (verify reruns them), the bound replay
  (replay/client-replay + rsp/binding), client-replay-* result dirs, frozen-verify JSONs (~763 MiB du after cleanup).
- eoc-wiring/: NOTES.md and all logs (56 KiB).
## Deleted (rebuildable; manifest with sha256 first)
- mutant .o/.c/.olean of both negative runs, the 9 detected run-2 mutant executables and all run-1 (INVALID) mutant
  executables — rebuild: `python3 g02-release/negatives.py` (ONLY=name) from the frozen closure.
- eoc-wiring/replay (dev replay copy, 120 MB) — rebuild: death-runtime/dev-replay.sh.
## Not touched (shared / not this task's alone)
- death-runtime/dev (shared dev replay dir, also used by B), .lake/build, other leaves, Steam install, saves.
## Archived
- none (nothing un-rebuildable is cold).
