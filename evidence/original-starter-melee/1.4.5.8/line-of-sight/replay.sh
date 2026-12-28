#!/bin/bash
# Compile Lean4Terria/OriginalStarterMelee/LineOfSight.lean into the private build dir (symlinks to the shared
# .lake/build oleans; nothing is written to .lake/build) and replay every recorded vanilla case.
#   usage: replay.sh            (recapture first with: cd native && python3 los_capture.py [batch ...])
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$D/../../../.." && pwd -P)"
B="$D/build"
mkdir -p "$B/Lean4Terria/OriginalStarterMelee"
for f in "$REPO/.lake/build/lib/lean/Lean4Terria/"*; do
  n="$(basename "$f")"
  [ "$n" = OriginalStarterMelee ] && continue
  [ -e "$B/Lean4Terria/$n" ] || ln -s "$f" "$B/Lean4Terria/$n"
done
cd "$REPO"
LEAN_PATH="$B" lean --root=. -o "$B/Lean4Terria/OriginalStarterMelee/LineOfSight.olean" Lean4Terria/OriginalStarterMelee/LineOfSight.lean
cd "$D"
LEAN_PATH="$B" lean --run LosReplay.lean results/*.json
