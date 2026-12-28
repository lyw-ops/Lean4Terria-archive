#!/bin/bash
# Bank furniture removal (1.4.5.8 Classic): vanilla capture -> fixtures -> Lean replay of Lean4Terria/OriginalBankMining.lean.
# usage: replay.sh [--native]   --native re-runs the vanilla capture (~60 s); default replays the saved capture.
# Compiles OriginalBankMining.lean and Replay.lean against the repo's existing .lake/build oleans (read only, no lake build).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
if [ "${1:-}" = "--native" ]; then "$HERE/native/run.sh"; fi
cd "$HERE/native" && python3 export_fixture.py > /dev/null && python3 export_boundary.py > /dev/null 2>&1 || true
cd "$HERE/lean"
rm -rf build && mkdir -p build/Lean4Terria
for f in "$REPO"/.lake/build/lib/lean/Lean4Terria/*.olean; do
  [ "$(basename "$f")" = OriginalBankMining.olean ] || ln -s "$f" "build/Lean4Terria/$(basename "$f")"
done
(cd "$REPO" && LEAN_PATH="$HERE/lean/build" lean --root=. -o "$HERE/lean/build/Lean4Terria/OriginalBankMining.olean" Lean4Terria/OriginalBankMining.lean)
LEAN_PATH="$HERE/lean/build" lean --run Replay.lean ../fixture/*.json | tee ../results.txt | tail -1
if [ -e Boundary.lean ] && ls ../fixture-boundary/*.json > /dev/null 2>&1; then
  LEAN_PATH="$HERE/lean/build" lean --run Boundary.lean ../fixture-boundary/*.json | tee ../boundary-results.txt | tail -1
fi
