#!/bin/sh
# Syntax/type iteration only (not an acceptance build): compiles the owned modules into claude/iter
# against the pinned dependency oleans produced by the private builder in claude-b1/lib.
set -e
R=~/Documents/ChatGPT/Lean4Terria
T=$R/.lake/original-tile-light-sources
L=$T/claude/iter/lib; mkdir -p $L/Lean4Terria/OriginalTileLightSources
cp -R $T/claude-b1/lib/Lean4Terria/OriginalLightMap.* $T/claude-b1/lib/Lean4Terria/OriginalTileLightMask.* $L/Lean4Terria/ 2>/dev/null || true
LEAN=~/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean
for m in OriginalTileLightSources/Basic OriginalTileLightSources/Arms OriginalTileLightSources "$@"; do
  LEAN_PATH=$L $LEAN --root=$R -o $L/Lean4Terria/$m.olean $R/Lean4Terria/$m.lean
done
echo ITER-OK
