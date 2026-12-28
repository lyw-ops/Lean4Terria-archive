#!/usr/bin/env bash
# Vanilla 1.4.5.8 en-US resident dialogue text through the private Mono host (no window, no game install writes).
#   capture.sh            re-capture (local Steam install, read only; a few minutes) and rebuild cases/text.txt
#   capture.sh --replay   only rebuild cases/text.txt from probe/work/rt.json
# Binaries are written only inside probe/: before anything is written, probe/tools/private_binary.py checks that the
# installed Terraria.exe / TerrariaServer.exe still hash to vanilla, and that every target is a regular, singly linked
# file whose resolved path lies inside probe/ and that shares no inode with a file of the Steam install. The Steam install
# and ~/Library/Application Support/Terraria are read only; both are checked again afterwards. The world and the host's
# *.save folders are private copies inside probe/, removed after each run.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  res=host/Probe.app/Contents/Resources
  python3 -I tools/private_binary.py check                       # Steam install still vanilla (read only)
  touch work/.run-start
  if [ -L "$res/TerrariaServer.exe" ] || [ ! -e "$res/TerrariaServer.exe" ]; then
    rm -f "$res/TerrariaServer.exe"                               # removes a link only, never its target
    cp "$APP/Contents/Resources/TerrariaServer.exe" "$res/TerrariaServer.exe"; chmod u+w "$res/TerrariaServer.exe"
  fi
  python3 -I tools/patch_loadnpc.py "$res/TerrariaServer.exe"     # guard + vanilla source check inside
  python3 -I tools/build_host.py "$res/Probe.exe"                 # guard inside
  python3 -I tools/private_binary.py check "$res/TerrariaServer.exe" "$res/Probe.exe" "$res/ReLogic.dll" > work/private-binaries.txt
  python3 rt_capture.py rt > work/rt.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
  python3 -I tools/private_binary.py check >> work/real-saves-check.txt && echo "Steam Terraria.exe / TerrariaServer.exe unchanged" | tee -a work/real-saves-check.txt
fi
mkdir -p ../cases
python3 -I rt_tolean.py work/rt.json "$APP/Contents/Resources/Terraria.exe" ../cases/text.txt
