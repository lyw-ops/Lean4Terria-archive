#!/bin/bash
# Compile and link the headless production replay against the existing root oleans/objects.
# usage: build-replay.sh [out-dir]   (default: .lake/client-caller-integration/build)
set -euo pipefail
cd -- ~/Documents/ChatGPT/Lean4Terria
here=.lake/client-caller-integration
out=${1:-$here/build}
mkdir -p "$out"
lake env lean -c "$out/Replay.c" -o "$out/Replay.olean" "$here/Replay.lean" > "$out/elab.log" 2>&1
LEAN_CC=/usr/bin/clang lake env leanc -O3 -c "$out/Replay.c" -o "$out/Replay.o" -mmacosx-version-min=15.0 > "$out/cc.log" 2>&1
python3 - "$out" <<'PYGEN'
import sys
from pathlib import Path
out = Path(sys.argv[1])
s = Path('.lake/build/bin/lean4terria.rsp').read_text()
a = str(Path('.lake/build/ir/Main.c.o.export').resolve())
assert a in s
(out / 'Replay.rsp').write_text(s.replace(a, str((out / 'Replay.o').resolve()), 1))
PYGEN
LEAN_CC=/usr/bin/clang lake env leanc -o "$out/client-replay" @"$out/Replay.rsp" -mmacosx-version-min=15.0 > "$out/link.log" 2>&1
shasum -a 256 Lean4Terria/OriginalSession.lean Lean4Terria/OriginalForest.lean Lean4Terria/OriginalSelectedItemState.lean \
  Lean4Terria/OriginalSceneMetricsClock.lean Lean4Terria/OriginalCandleBuffs.lean Lean4Terria/OriginalSceneWaterStyle.lean \
  .lake/build/lib/lean/Lean4Terria/OriginalSession.olean "$here/Replay.lean" > "$out/source-sha256.txt"
echo "built $out/client-replay"
