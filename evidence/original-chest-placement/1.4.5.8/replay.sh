#!/bin/bash
# World chests / dressers (1.4.5.8 Classic): vanilla capture -> fixtures -> Lean replay of Lean4Terria/OriginalChestMining.lean.
# usage: replay.sh [--native]    --native re-runs the vanilla captures first (~3 min); default replays the saved captures.
# Compiles against the repo's existing .lake/build oleans (read only, no lake build in the repo).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
if [ "${1:-}" = "--native" ]; then "$HERE/native/run.sh"; fi
cd "$HERE/native" && python3 export_fixture.py > /dev/null
cd "$HERE/lean"
rm -rf build && mkdir -p build/Lean4Terria
for f in "$REPO"/.lake/build/lib/lean/Lean4Terria/*; do      # files and module subdirectories
  case "$(basename "$f")" in OriginalChestMining.*) ;; *) ln -s "$f" "build/Lean4Terria/$(basename "$f")";; esac
done
(cd "$REPO" && LEAN_PATH="$HERE/lean/build" lean --root=. -o "$HERE/lean/build/Lean4Terria/OriginalChestMining.olean" Lean4Terria/OriginalChestMining.lean)
LEAN_PATH="$HERE/lean/build" lean --run ChestReplay.lean ../fixture/*.json | tee ../results.txt | tail -1
LEAN_PATH="$HERE/lean/build" lean Integration.lean && echo "Integration.lean compiles against the current OriginalSession" | tee ../integration-check.txt
LEAN_PATH="$HERE/lean/build" lean --run SaveCheck.lean | tee ../save-results.txt | tail -1
(cd "$HERE/native" && python3 verify_lean_saves.py) | tee -a ../save-results.txt | tail -1
