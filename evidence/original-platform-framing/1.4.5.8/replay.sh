#!/bin/bash
# Platform framing (1.4.5.8): vanilla capture -> Lean replay of Lean4Terria/OriginalPlatformFraming.lean.
# usage: replay.sh [--native] [--mutations]
#   --native     re-run the vanilla captures first (private host, ~1 min); default replays the saved captures
#   --mutations  also run the negative controls (lean/mutate.py, ~3 min)
# Compiles against the repo's existing .lake/build oleans (read only, no lake build in the repo).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
NATIVE=0; MUT=0
for a in "$@"; do case "$a" in --native) NATIVE=1;; --mutations) MUT=1;; esac; done
if [ $NATIVE = 1 ]; then "$HERE/native/run.sh"; fi
"$HERE/lean/build.sh"
cd "$HERE/lean"
LEAN_PATH="$HERE/lean/build" lean --run PlatformReplay.lean ../native/work > ../platform-results.txt
grep -E "^(ok|FAIL|total)" ../platform-results.txt
if [ $MUT = 1 ]; then python3 mutate.py > ../mutation-run.log 2>&1; grep "^==" ../mutation-results.txt; fi
