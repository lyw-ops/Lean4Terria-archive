#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../.." && pwd -P)"
cd "$repo"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$here/lean-build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source,target=map(Path,sys.argv[1:]);target.mkdir(parents=True,exist_ok=True)
for path in source.rglob('*.olean'):
    relative=path.relative_to(source)
    if relative in [Path('OriginalDoor.olean'),Path('OriginalAngryBones.olean')]:continue
    out=target/relative;out.parent.mkdir(parents=True,exist_ok=True)
    if not out.exists():out.symlink_to(path)
PY
export LEAN_PATH="$here/lean-build"
lean -o "$here/lean-build/Lean4Terria/OriginalDoor.olean" Lean4Terria/OriginalDoor.lean
lean -o "$here/lean-build/Lean4Terria/OriginalAngryBones.olean" Lean4Terria/OriginalAngryBones.lean
if (( $# == 0 )); then
  set -- "$here/native-6mo_syit/native.json" "$here/knocks-hkb27qa8/native.json"
fi
lean --run "$here/Replay.lean" "$@"
