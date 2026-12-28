#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
cd "$repo"
lake build Lean4Terria.OriginalDesktopGuideGrid
for name in holding shift; do
  lake env lean --run .lake/original-forest-guide-grid/1.4.5.8/replay/GridLayout.lean "$here/$name-cases/grid.txt" "$here/$name-cases/fonts"
done
lake env lean --run "$here/BridgeReplay.lean" "$here/bridge-cases/grid.txt" "$here/bridge-cases/fonts"
