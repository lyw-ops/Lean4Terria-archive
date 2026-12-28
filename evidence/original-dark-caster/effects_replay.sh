#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if (( $# == 0 )); then
  set -- particles "$fixture/combat-particles-dq4wwa6k/native.json" \
    draw "$fixture/combat-draw-uujtiuij/native.json"
fi
build="$(mktemp -d "$fixture/lean-build.XXXXXXXX")"
trap 'rm -rf -- "$build"' EXIT
mkdir "$build/Lean4Terria"
python3 -B -I - "$PWD/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
for artifact in source.rglob("*.olean"):
    relative = artifact.relative_to(source)
    if relative not in (Path("OriginalDarkCaster.olean"), Path("OriginalDarkCasterEffects.olean")):
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
export LEAN_PATH="$build:$PWD/.lake/build/lib/lean"
lean -o "$build/Lean4Terria/OriginalDarkCaster.olean" Lean4Terria/OriginalDarkCaster.lean
lean -o "$build/Lean4Terria/OriginalDarkCasterEffects.olean" Lean4Terria/OriginalDarkCasterEffects.lean
lean --run "$fixture/EffectsReplay.lean" "$@"
