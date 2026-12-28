#!/usr/bin/env bash
# Privately compile OriginalDungeonMechanic against the project's build output; prints the root.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../../.." && pwd -P)"
cd "$repo"
build="$(mktemp -d "$here/lean-build.XXXXXXXX")"
mkdir "$build/Lean4Terria"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:3])
for artifact in source.rglob("*.olean"):
    relative = artifact.relative_to(source)
    if relative != Path("OriginalDungeonMechanic.olean"):
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
LEAN_PATH="$build:$repo/.lake/build/lib/lean" lean -o "$build/Lean4Terria/OriginalDungeonMechanic.olean" \
  Lean4Terria/OriginalDungeonMechanic.lean >&2
echo "$build"
