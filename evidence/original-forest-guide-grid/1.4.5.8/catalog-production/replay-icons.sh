#!/usr/bin/env bash
# Build privately and replay the icon captures: replay/Icons.lean (every DrawItemIcon draw, the clocks) and
# replay/Specials.lean (grid frames with special materials) -> results-icons.txt
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
mkdir -p "$here/work"
"$here/build.sh" "$here/build" > "$here/work/build.log" 2>&1 || { cat "$here/work/build.log"; exit 1; }
cd "$repo"
export LEAN_PATH="$here/build/lib:$(lake env printenv LEAN_PATH)"
{ lean --run "$here/replay/Icons.lean" "$APP/Contents/Resources/Terraria.exe" "$here/cases" "$here/cases/grid/fonts"
  lean --run "$here/replay/Specials.lean" "$APP/Contents/Resources/Terraria.exe" "$here/cases" "$here/cases/grid/fonts" || true
} | tee "$here/results-icons.txt"
