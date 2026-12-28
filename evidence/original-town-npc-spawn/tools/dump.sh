#!/usr/bin/env bash
# dump IL of Type Method pairs from the read-only installed desktop Terraria.exe into il/
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
EXE="$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Terraria.exe"
while [ $# -ge 2 ]; do
  python3 -I "$here/tools/cil_probe.py" "$EXE" il "Terraria.$1" "$2" > "$here/il/$1.$2.il"
  shift 2
done
