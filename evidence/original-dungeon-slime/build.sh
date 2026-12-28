#!/usr/bin/env bash
# Compile OriginalDungeonSlime privately against the project's existing build output.
# Usage: source-free; prints the private LEAN_PATH root on stdout.
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$fixture/../.." && pwd -P)"
cd "$repo"
build="$(mktemp -d "$fixture/lean-build.XXXXXXXX")"
mkdir "$build/Lean4Terria"
python3 -B -I - "$repo/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
for artifact in source.rglob("*.olean"):
    relative = artifact.relative_to(source)
    if relative != Path("OriginalDungeonSlime.olean"):
        out = target / relative
        out.parent.mkdir(exist_ok=True, parents=True)
        out.symlink_to(artifact)
PY
LEAN_PATH="$build:$repo/.lake/build/lib/lean" lean -o "$build/Lean4Terria/OriginalDungeonSlime.olean" \
  Lean4Terria/OriginalDungeonSlime.lean >&2
echo "$build"
