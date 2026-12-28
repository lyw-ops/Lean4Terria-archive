#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../.." && pwd -P)"
build="$(mktemp -d "$here/lean-build.XXXXXXXX")"
trap 'rm -rf -- "$build"' EXIT
mkdir -p "$build/Lean4Terria"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY2'
from pathlib import Path
import sys
source,target=map(Path,sys.argv[1:])
for p in source.rglob('*.olean'):
 if p.name=='OriginalPlayerLiquidHealth.olean':continue
 q=target/p.relative_to(source);q.parent.mkdir(parents=True,exist_ok=True);q.symlink_to(p)
PY2
export LEAN_PATH="$build:$repo/.lake/build/lib/lean"
lean -o "$build/Lean4Terria/OriginalPlayerLiquidHealth.olean" "$here/proposed/Lean4Terria/OriginalPlayerLiquidHealth.lean"
lean -o "$build/Lean4Terria/OriginalPlayerCursed.olean" "$here/Status.lean"
lean --run "$here/Replay.lean" "$1"
