#!/bin/bash
# main-b3: compile + link one driver against the LIVE .lake/build (after scripts/build-macos.sh) — run under the build lock.
# usage (repo root): lockf -k .lake/root-brain/build.lock bash .lake/main-b3/entry/link.sh DRIVER.lean
set -euo pipefail
cd -- ~/Lean4Terria
n=$(basename "$1" .lean); out=.lake/main-b3/entry/bin-$n; mkdir -p "$out"
lake env lean -c "$out/$n.c" -o "$out/$n.olean" "$1" > "$out/elab.log" 2>&1 || { head -30 "$out/elab.log"; exit 1; }
LEAN_CC=/usr/bin/clang lake env leanc -O3 -c "$out/$n.c" -o "$out/$n.o" -mmacosx-version-min=15.0 > "$out/cc.log" 2>&1
python3 - "$out" "$n" <<'PY'
import sys
from pathlib import Path
root=Path.cwd(); out=root/sys.argv[1]; n=sys.argv[2]
rsp=(root/'.lake/build/bin/lean4terria.rsp').read_text()
old=str(root/'.lake/build/ir/Main.c.o.export'); assert rsp.count(old)==1
(out/f'{n}.rsp').write_text(rsp.replace(old,str(out/f'{n}.o'),1))
PY
LEAN_CC=/usr/bin/clang lake env leanc -o "$out/$n" @"$out/$n.rsp" -mmacosx-version-min=15.0 > "$out/link.log" 2>&1
shasum -a 256 "$1" "$out/$n" Lean4Terria/OriginalSession.lean Lean4Terria/OriginalPlayerActions.lean > "$out/receipt.txt"
echo "$out/$n"
