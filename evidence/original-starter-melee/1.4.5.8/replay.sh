#!/bin/bash
# Lean differential replay of the archived vanilla traces (no game needed).
#   replay.sh            compile Lean4Terria/OriginalStarterMelee*.lean into ./build (symlinks to the repo's .lake/build
#                        for every other module; .lake/build itself is not written), index the RNG streams, replay
#                        every trace; exit 0 only if every check agrees
#   replay.sh --mutants  also run the negative controls (lean/mutants.sh)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$HERE/../../.." && pwd -P)"
B="$HERE/build"
mkdir -p "$B/Lean4Terria/OriginalStarterMelee"
for f in "$REPO/.lake/build/lib/lean/Lean4Terria/"*; do
  n=$(basename "$f"); case "$n" in OriginalStarterMelee*) continue;; esac
  [ -e "$B/Lean4Terria/$n" ] || ln -s "$f" "$B/Lean4Terria/$n"
done
for f in "$REPO/.lake/build/lib/lean/"Lean4Terria.*; do [ -e "$B/$(basename "$f")" ] || ln -s "$f" "$B/"; done
cd "$REPO"
if [ -e Lean4Terria/OriginalStarterMelee/LineOfSight.lean ]; then
  LEAN_PATH="$B" lean --root=. -o "$B/Lean4Terria/OriginalStarterMelee/LineOfSight.olean" Lean4Terria/OriginalStarterMelee/LineOfSight.lean
fi
LEAN_PATH="$B" lean --root=. -o "$B/Lean4Terria/OriginalStarterMelee.olean" Lean4Terria/OriginalStarterMelee.lean
(cd "$HERE/native" && python3 export_replay.py)
cd "$HERE/lean"
LEAN_PATH="$B" lean --run MeleeReplay.lean | tee "$HERE/replay-results.txt"
status=${PIPESTATUS[0]}
if [ "${1:-}" = "--mutants" ]; then bash "$HERE/lean/mutants.sh" | tee "$HERE/mutant-results.txt"; fi
exit $status
