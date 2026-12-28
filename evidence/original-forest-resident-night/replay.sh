#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
if [[ "${1:-}" == "--native" ]]; then python3 -I "$fixture/capture.py"; fi
python3 -I "$fixture/build_harness.py"
# This private Lean import overlay only reads the shared build. The
# native probe and patch files use the separate checked run directory.
python3 -I - "$PWD/.lake/build/lib/lean/Lean4Terria" "$fixture/lean/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
for item in source.rglob("*.olean"):
    out = target / item.relative_to(source)
    if out.name == "OriginalForestResidentNight.olean":
        continue
    out.parent.mkdir(exist_ok=True, parents=True)
    if not out.exists() and not out.is_symlink():
        out.symlink_to(item)
for output in (target / "OriginalForestResidentNight.olean", target.parent / "NightHarness.olean"):
    if output.is_symlink():
        raise RuntimeError(f"refusing symlink as a Lean build output: {output}")
PY
lake env bash -c '
  set -e
  export LEAN_PATH="$1/lean:$LEAN_PATH"
  lean -o "$1/lean/Lean4Terria/OriginalForestResidentNight.olean" Lean4Terria/OriginalForestResidentNight.lean
  lean -R "$1" -o "$1/lean/NightHarness.olean" "$1/NightHarness.lean"
  lean --run "$1/Replay.lean" "$1/native.json"
' bash "$fixture"
