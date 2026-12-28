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
    if rel==Path('OriginalDungeonSpikeBall.olean'):continue
    q=target/rel;q.parent.mkdir(parents=True,exist_ok=True)
    if not q.exists():q.symlink_to(p)
PY
export LEAN_PATH="$root/lean-build"
lean -o "$root/lean-build/Lean4Terria/OriginalDungeonSpikeBall.olean" Lean4Terria/OriginalDungeonSpikeBall.lean
lean --run "$root/Replay.lean" "${1:-$root/controlled-bxknj186/native.json}"
lean --run "$root/NaturalReplay.lean" "${2:-$root/session-3310-600-51c_400i/native.json}"

lean --run "$root/NearReplay.lean" "$root/drawing-near-723aau28/native.json"
lean --run "$root/DrawReplay.lean" "$root/drawing-draw-2imc8e7d/native.json"
lean --run "$root/ContactReplay.lean" "$root/combat-contact-kn8n6lbj/native.json"
lean --run "$root/WeaponReplay.lean" "$root/combat-blocked-weapons-xl25efsx/native.json"
