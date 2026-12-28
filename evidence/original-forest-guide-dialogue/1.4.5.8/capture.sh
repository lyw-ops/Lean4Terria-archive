#!/usr/bin/env bash
# Vanilla 1.4.5.8 Guide right-click / Help / close, through the private Mono host.
#   capture.sh            re-capture (needs the local Steam install; a few minutes), then rebuild cases/guide.txt
#   capture.sh --replay   only rebuild cases/guide.txt from probe/work/gd.json
# Read-only: the Steam install and ~/Library/Application Support/Terraria. The host runs a private copy of
# TerrariaServer.exe whose Main.LoadNPC is a no-op (probe/tools/patch_loadnpc.py, which refuses symlinks and any path
# inside steamapps); every other host file is a symlink to the install, and the world is a private copy.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  steam_sum() { shasum -a 256 "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/Terraria.exe" | cut -d' ' -f1; }
  before="$(steam_sum)"
  touch work/.run-start
  exe=host/Probe.app/Contents/Resources/TerrariaServer.exe
  if [ -L "$exe" ] || [ ! -e "$exe" ]; then rm -f "$exe"; cp "$APP/Contents/Resources/TerrariaServer.exe" "$exe"; chmod u+w "$exe"; fi
  python3 -I tools/patch_loadnpc.py "$exe"
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || python3 -I tools/build_host.py host/Probe.app/Contents/Resources/Probe.exe
  python3 -I tools/extract_lang.py "$APP/Contents/Resources/Terraria.exe" work/lang > /dev/null
  python3 guide_capture.py gd > work/gd.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
  [ "$before" = "$(steam_sum)" ] && echo "Steam Terraria.exe / TerrariaServer.exe unchanged" | tee -a work/real-saves-check.txt \
    || { echo "STEAM ASSEMBLY CHANGED" | tee -a work/real-saves-check.txt; exit 3; }
fi
python3 guide_tolean.py work/gd.json ../cases/guide.txt
