#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$root/../.." && pwd)
cd "$repo"
python3 - "$root" "$repo" <<'PY'
from pathlib import Path
import sys
root,repo=map(Path,sys.argv[1:])
target=root/'lean-build/Lean4Terria';target.mkdir(parents=True,exist_ok=True)
deps=repo/'.lake/build/lib/lean/Lean4Terria'
for p in deps.rglob('*.olean'):
    rel=p.relative_to(deps)
    if rel==Path('OriginalOldSlime.olean'):continue
    q=target/rel;q.parent.mkdir(parents=True,exist_ok=True)
    if not q.exists():q.symlink_to(p)
PY
export LEAN_PATH="$root/lean-build"
lean -o "$root/lean-build/Lean4Terria/OriginalOldSlime.olean" Lean4Terria/OriginalOldSlime.lean
lean --run "$root/Replay.lean" "${1:-$root/controlled-awfzi6a2/native.json}"
lean --run "$root/NaturalReplay.lean" "${2:-$root/session-3310-600-v24xh0z1/native.json}"
