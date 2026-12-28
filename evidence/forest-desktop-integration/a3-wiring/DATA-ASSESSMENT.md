# main-a3 data assessment (LEAFKIT 6.5), 2026-11-21

df avail (KiB, /System/Volumes/Data): task start 525,623,952 → before cleanup 520,992,328 → after cleanup 522,875,752.
Freed by the cleanup (df delta): 1,883,424 KiB (≈1.80 GiB). Net change over the task: −2,748,200 KiB, shared with other
sessions writing concurrently (captures, leaf builds), so not all attributable to A3.

Deleted (manifest with path/size/sha256: g02-release/coverage-2/deleted-manifest.json): 52 files, the negatives run 3
build products (`*.c *.o *.olean`, linked `replay` executables) of 13 mutants — rebuildable with coverage-2/negatives.py.
Also deleted by the coverage subagent: 7 position-search capture dirs (scenarios + sha256 manifests kept, see coverage-2/NOTES.md).

Kept (evidence):
- 3 new captures (vanilla, not rebuildable): run-g02_cavern_spawn-og6h1i7b (251,520 KiB),
  run-g02_cavern_spawn_chest-2cv2i15o (255,000), run-g02_prefixed_stab-nsr0xrv2 (186,136) in .lake/original-player-death-client/.
- coverage-2/ (7,752 KiB): NOTES.md, negatives.py, negatives-run-3.log, results.json, per-case logs/setups/mutated sources,
  timeline.py.before-coverage-2; frozen replay run client-replay-20261120-234435-38222/.
- a3-wiring/ (48 KiB): NOTES.md, build/dev/full-test logs, captures-3.txt, chain-1.sh.
- The rebuilt capture host template .lake/original-forest-spawn/1.4.5.8/probe/host (needed by every capture; matches its
  deletion manifest).
Not touched: death-runtime/dev/ (shared dev build, overwritten by every dev run), other sessions' directories.
Ask Root: the stray g02-release/client-replay-20261120-233934-31985/ (only binary-receipt.json) — left in place.
- Stray client-replay-20261120-233934-31985/ (receipt only) deleted on Root's OK; recorded in coverage-2/deleted-manifest.json.
