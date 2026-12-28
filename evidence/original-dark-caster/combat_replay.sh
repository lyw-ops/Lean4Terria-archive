#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if (( $# == 0 )); then
  set -- contact "$fixture/combat-contact-lrzbj0d7/native.json" \
    weapons "$fixture/combat-weapons-vv6wn6j7/native.json" \
    survival "$fixture/combat-survival-pjw8jyo6/native.json" \
    strike "$fixture/combat-strike-bjp1dj95/native.json" \
    loot "$fixture/combat-loot-shb7mgbi/native.json" \
    banner "$fixture/combat-banner-hcdcczue/native.json"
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
    if relative != Path("OriginalDarkCaster.olean"):
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
export LEAN_PATH="$build:$PWD/.lake/build/lib/lean"
lean -o "$build/Lean4Terria/OriginalDarkCaster.olean" Lean4Terria/OriginalDarkCaster.lean
lean --run "$fixture/CombatReplay.lean" "$@"
