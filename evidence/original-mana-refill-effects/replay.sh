#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$root/../.." && pwd)
cd "$repo"
python3 -B - "$root" <<'PY'
from pathlib import Path
import sys
r=Path(sys.argv[1]);target=r/'lean-build/Lean4Terria';target.mkdir(parents=True,exist_ok=True)
deps=r.parent/'build/lib/lean/Lean4Terria'
for p in deps.rglob('*.olean'):
    rel=p.relative_to(deps)
    if rel==Path('OriginalManaRefillEffects.olean'):continue
    q=target/rel;q.parent.mkdir(parents=True,exist_ok=True)
    if not q.exists():q.symlink_to(p)
PY
export LEAN_PATH="$root/lean-build"
lean -o "$root/lean-build/Lean4Terria/OriginalManaRefillEffects.olean" Lean4Terria/OriginalManaRefillEffects.lean
data="${1:-$root/refill-w7q1sdii/native.json}"
lean --run "$root/Replay.lean" "$data"
lean --run "$root/DrawReplay.lean" "$data"
