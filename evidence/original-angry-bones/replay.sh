#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if (( $# == 0 )); then
  inputs=("$fixture/controlled-42-nvwhahqo/births.json")
  while IFS= read -r run; do inputs+=("$fixture/$run/native.json"); done < "$fixture/cases.txt"
  set -- "${inputs[@]}"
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
lean --run "$fixture/Replay.lean" "$@"
