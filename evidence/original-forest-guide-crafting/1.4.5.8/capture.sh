#!/usr/bin/env bash
# Vanilla 1.4.5.8 Guide Crafting button / material slot / recipe list / leaving, through the private Mono host.
#   capture.sh            re-capture (needs the local Steam install; about 10 s), then rebuild cases/crafting.txt
#   capture.sh --replay   only rebuild cases/crafting.txt from probe/work/gc.json
# Binaries and saves are written only inside probe/: probe/tools/private_binary.py checks, before anything is written,
# that the installed Terraria.exe / TerrariaServer.exe still hash to vanilla and that every target is a regular file
# (no symlink) whose resolved path lies inside probe/. The Steam install and ~/Library/Application Support/Terraria are
# read-only; both are checked again afterwards.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  res=host/Probe.app/Contents/Resources
  python3 -I tools/private_binary.py check                      # Steam install still vanilla (read-only)
  touch work/.run-start
  if [ -L "$res/TerrariaServer.exe" ] || [ ! -e "$res/TerrariaServer.exe" ]; then
    rm -f "$res/TerrariaServer.exe"                              # removes a link only, never its target
    cp "$APP/Contents/Resources/TerrariaServer.exe" "$res/TerrariaServer.exe"; chmod u+w "$res/TerrariaServer.exe"
  fi
  python3 -I tools/patch_loadnpc.py "$res/TerrariaServer.exe"    # guard + vanilla source check inside
  [ -e "$res/Probe.exe" ] || python3 -I tools/build_host.py "$res/Probe.exe"
  python3 -I tools/private_binary.py check "$res/TerrariaServer.exe" "$res/Probe.exe" > work/private-binaries.txt
  python3 -I tools/extract_lang.py "$APP/Contents/Resources/Terraria.exe" work/lang > /dev/null
  python3 gc_capture.py gc > work/gc.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
  python3 -I tools/private_binary.py check >> work/real-saves-check.txt && echo "Steam Terraria.exe / TerrariaServer.exe unchanged" | tee -a work/real-saves-check.txt
fi
python3 gc_tolean.py work/gc.json ../cases/crafting.txt
