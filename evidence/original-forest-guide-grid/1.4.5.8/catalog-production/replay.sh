#!/usr/bin/env bash
# Build the catalogue privately (build.sh) and replay the vanilla dump against it (replay/Catalog.lean).
# The installed Terraria.exe is only read (language); fonts and texture sizes come from cases/ (XNB-derived).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
mkdir -p "$here/work"
"$here/build.sh" "$here/build" > "$here/work/build.log" 2>&1 || { cat "$here/work/build.log"; exit 1; }
cd "$repo"
export LEAN_PATH="$here/build/lib:$(lake env printenv LEAN_PATH)"
lean --run "$here/replay/Catalog.lean" "$APP/Contents/Resources/Terraria.exe" "$here/cases" "$here/cases/grid/fonts" | tee "$here/results.txt"
