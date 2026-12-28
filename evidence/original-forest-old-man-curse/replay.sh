#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if [[ "${1:-}" == "--native" ]]; then python3 -I "$fixture/capture.py"; fi
# The Lean import overlay only reads the workspace's built dependencies.
# The native patcher uses a separate physical directory.
python3 -I - "$PWD/.lake/build/lib/lean/Lean4Terria" "$fixture/lean-replay/Lean4Terria" <<'PY'
from pathlib import Path
import sys

source, target = map(Path, sys.argv[1:])
built_here = ("OriginalForestGuideDialogue.olean", "OriginalForestOldManCurse.olean")
for item in source.rglob("*.olean"):
    out = target / item.relative_to(source)
    if out.name in built_here:
        continue
    out.parent.mkdir(exist_ok=True, parents=True)
    if not out.exists() and not out.is_symlink():
        out.symlink_to(item)
for name in built_here:
    if (target / name).is_symlink():
        raise RuntimeError("refusing symlink as a Lean build output")
PY
lake env bash -c '
  export LEAN_PATH="$1/lean-replay:$LEAN_PATH"
  lean -o "$1/lean-replay/Lean4Terria/OriginalForestGuideDialogue.olean" Lean4Terria/OriginalForestGuideDialogue.lean
  lean -o "$1/lean-replay/Lean4Terria/OriginalForestOldManCurse.olean" Lean4Terria/OriginalForestOldManCurse.lean
  lean --run "$1/Replay.lean" "$1/native.json"
' bash "$fixture"
