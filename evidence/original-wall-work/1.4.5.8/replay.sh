#!/bin/bash
# Background walls (1.4.5.8 Classic): vanilla capture -> Lean replay of Lean4Terria/OriginalWallWork*.lean.
# usage: replay.sh [--native]   --native re-runs the vanilla captures first; default replays the saved captures.
# Compiles against the repo's existing .lake/build oleans (read only, no lake build in the repo).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
if [ "${1:-}" = "--native" ]; then "$HERE/native/run.sh"; fi
cd "$HERE/lean"
rm -rf build && mkdir -p build/Lean4Terria/OriginalWallWork
for f in "$REPO"/.lake/build/lib/lean/Lean4Terria/*; do
  case "$(basename "$f")" in OriginalWallWork*) ;; *) ln -s "$f" "build/Lean4Terria/$(basename "$f")";; esac
done
for m in OriginalWallWork/Tables OriginalWallWork/Catalog OriginalWallWork/Frames OriginalWallWork; do
  (cd "$REPO" && LEAN_PATH="$HERE/lean/build" lean --root=. -o "$HERE/lean/build/Lean4Terria/$m.olean" "Lean4Terria/$m.lean")
done
LEAN_PATH="$HERE/lean/build" lean --run WallReplay.lean ../native/work/place_*.json | tee ../placement-results.txt | tail -1
if ls ../native/work/hammer_*.json > /dev/null 2>&1; then
  LEAN_PATH="$HERE/lean/build" lean --run WallReplay.lean ../native/work/hammer_*.json | tee ../hammer-results.txt | tail -1
fi
LEAN_PATH="$HERE/lean/build" lean --run SaveCheck.lean | tee ../save-results.txt | tail -1
(cd "$HERE/native" && python3 wall_save.py --verify-lean) | tee -a ../save-results.txt | tail -1
