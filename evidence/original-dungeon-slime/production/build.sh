#!/usr/bin/env bash
# Privately compile the modules touched by the NPC 71 wiring, in dependency order, against the
# project's existing build output. Prints the private LEAN_PATH root.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../.." && pwd -P)"
cd "$repo"
changed=(OriginalDungeonSlime OriginalCombat OriginalForest OriginalSession OriginalSkeletronPresentation)
build="$(mktemp -d "$here/lean-build.XXXXXXXX")"
mkdir "$build/Lean4Terria"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" "${changed[@]}" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:3])
skip = {Path(name + ".olean") for name in sys.argv[3:]}
for artifact in source.rglob("*.olean"):
    relative = artifact.relative_to(source)
    if relative not in skip:
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
for module in "${changed[@]}"; do
  LEAN_PATH="$build:$repo/.lake/build/lib/lean" lean -o "$build/Lean4Terria/$module.olean" "Lean4Terria/$module.lean" >&2
done
echo "$build"
