#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$fixture/../.."
build="$(mktemp -d "$fixture/lean-build.XXXXXXXX")"
trap 'rm -rf -- "$build"' EXIT
mkdir "$build/Lean4Terria"
python3 -B -I - "$PWD/.lake/build/lib/lean/Lean4Terria" "$build/Lean4Terria" <<'PY'
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:])
rebuild = {'OriginalStorage.olean', 'OriginalForestGuideCrafting.olean', 'OriginalDesktopGuideGrid.olean'}
for artifact in source.rglob('*.olean'):
    relative = artifact.relative_to(source)
    if str(relative) not in rebuild:
        destination = target / relative
        destination.parent.mkdir(exist_ok=True, parents=True)
        destination.symlink_to(artifact)
PY
export LEAN_PATH="$build:$PWD/.lake/build/lib/lean"
for module in OriginalStorage OriginalForestGuideCrafting OriginalDesktopGuideGrid; do
  lean -o "$build/Lean4Terria/$module.olean" "Lean4Terria/$module.lean"
done
review="$build/patch-review"
mkdir -p "$review/Lean4Terria"
cp Lean4Terria/OriginalDesktop.lean "$review/Lean4Terria/OriginalDesktop.lean"
lean -o "$build/PatchedDesktop.olean" "$review/Lean4Terria/OriginalDesktop.lean"
printf 'PASS current desktop source elaborates\n'
lean --run "$fixture/Replay.lean" "$1"

if [[ "${2:-}" == "--bridge" ]]; then
  bridge="$PWD/.lake/forest-desktop-integration/guide-grid"
  lean --run "$bridge/BridgeReplay.lean" "$bridge/bridge-cases/grid.txt" "$bridge/bridge-cases/fonts"
  lean --run "$fixture/BridgeAdvancedReplay.lean" "$bridge/bridge-cases/grid.txt" "$bridge/bridge-cases/fonts"
  lean --run "$bridge/RightReplay.lean" "$bridge/right-cases/grid.txt" "$bridge/right-cases/fonts"
  lean --run "$fixture/RightAdvancedReplay.lean" "$bridge/right-cases/grid.txt" "$bridge/right-cases/fonts"
fi
