#!/bin/bash
# Rebuild the vanilla movement reference from the local Steam install.
# usage: run_all.sh <workspace-dir>      (writes only inside <workspace-dir>)
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd -P)"
W="$(mkdir -p "$1" && cd "$1" && pwd -P)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/TerrariaServer.exe"
mkdir -p "$W/out/il" "$W/work"
"$T/setup_host.sh" "$W"
for tm in "Player HorizontalMovement" "Player JumpMovement" "Player Update" "Player UpdateJumpHeight" \
          "Main Initialize" "Main Initialize_AlmostEverything" "Program RunGame"; do
  set -- $tm
  python3 -I "$T/cil_probe.py" "$EXE" il "$1" "$2" > "$W/out/il/$1.$2.il"
done
python3 -I "$T/movement_ref.py" --host "$W/host" --osx "$APP/Contents/MacOS/osx" --work "$W/work" \
        --out "$W/out/movement_reference.json" --summary "$W/out/movement_summary.txt"
shasum -a 256 "$W/out/movement_reference.json" "$W/work/run1.res.bin" "$W/work/run1.cmd.bin" \
              "$W/host/Probe.app/Contents/Resources/Probe.exe"
