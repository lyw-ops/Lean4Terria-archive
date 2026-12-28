#!/bin/bash
# ITERATION ONLY (not evidence): the driver linked against the LIVE .lake/build, to find differences quickly.
# Every result that is reported comes from a frozen build made by ../pickup-dust-client/bound-build.py.
# usage (repository root): bash .lake/forest-desktop-integration/death-runtime/dev-replay.sh DRIVER.lean
set -euo pipefail
cd -- ~/Lean4Terria
out=.lake/forest-desktop-integration/death-runtime/dev
mkdir -p "$out"
# the application is only ever built by scripts/build-macos.sh (a bare `lake build lean4terria` cannot link it)
bash scripts/build-macos.sh > "$out/lake.log" 2>&1 || { grep -n "error" -A8 "$out/lake.log" | head -40; exit 1; }
lake env lean -c "$out/Replay.c" -o "$out/Replay.olean" "$1" > "$out/elab.log" 2>&1 || { head -30 "$out/elab.log"; exit 1; }
LEAN_CC=/usr/bin/clang lake env leanc -O3 -c "$out/Replay.c" -o "$out/Replay.o" -mmacosx-version-min=15.0 > "$out/cc.log" 2>&1
python3 - <<'PY'
from pathlib import Path
root=Path.cwd();out=root/'.lake/forest-desktop-integration/death-runtime/dev'
rsp=(root/'.lake/build/bin/lean4terria.rsp').read_text()
old=str(root/'.lake/build/ir/Main.c.o.export');assert rsp.count(old)==1
(out/'Replay.rsp').write_text(rsp.replace(old,str(out/'Replay.o'),1))
PY
LEAN_CC=/usr/bin/clang lake env leanc -o "$out/replay" @"$out/Replay.rsp" -mmacosx-version-min=15.0 > "$out/link.log" 2>&1
echo "dev replay built"
