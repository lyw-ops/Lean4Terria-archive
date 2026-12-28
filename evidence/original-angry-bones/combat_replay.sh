#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if (( $# == 0 )); then
  set -- strike "$fixture/combat-strike-y76z1ejk/native.json" \
    loot "$fixture/combat-loot-q_2meoox/native.json" \
    contact "$fixture/combat-contact-19ca0adt/native.json" \
    banner "$fixture/combat-banner-i0jeyg3d/native.json"
fi
build="$(mktemp -d "$fixture/lean-build.XXXXXXXX")"
trap 'rm -rf -- "$build"' EXIT
mkdir "$build/Lean4Terria"
python3 -B -I - "$PWD/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
for path in source.rglob("*.olean"):
    relative = path.relative_to(source)
    if relative == Path("OriginalAngryBones.olean"):
        continue
    out = target / relative
    out.parent.mkdir(exist_ok=True, parents=True)
    out.symlink_to(path)
PY
export LEAN_PATH="$build:$PWD/.lake/build/lib/lean"
lean -o "$build/Lean4Terria/OriginalAngryBones.olean" Lean4Terria/OriginalAngryBones.lean
lean --run "$fixture/CombatReplay.lean" "$@"
