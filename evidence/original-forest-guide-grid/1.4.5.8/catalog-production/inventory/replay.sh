#!/usr/bin/env bash
# Build privately (../build.sh) and replay the vanilla ItemSlot.Draw capture -> results.txt
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; cp="$(cd "$here/.." && pwd)"; repo="$(cd "$cp/../../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
mkdir -p "$here/work"
"$cp/build.sh" "${BUILD:-$cp/build}" > "$here/work/build.log" 2>&1 || { cat "$here/work/build.log"; exit 1; }
cd "$repo"
LEAN_PATH="${BUILD:-$cp/build}/lib:$(lake env printenv LEAN_PATH)" lean --run "$here/replay/Inventory.lean" \
  "$APP/Contents/Resources/Terraria.exe" "$cp/cases" "$here/cases" "$cp/cases/grid/fonts" | tee "${RESULTS:-$here/results.txt}"
