#!/bin/bash
# Build the private host bundle inside <workspace>/host from the local Steam install (read-only use).
# usage: setup_host.sh <workspace-dir>
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd -P)"
W="$(mkdir -p "$1" && cd "$1" && pwd -P)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
RES="$APP/Contents/Resources"
B="$W/host/Probe.app/Contents"
mkdir -p "$B/MacOS" "$B/Resources"
cp -f "$APP/Contents/MacOS/TerrariaServer.bin.osx" "$B/MacOS/Probe.bin.osx"      # private copy of the game's Mono launcher
for f in "$RES"/*.dll "$RES"/*.config "$RES/monoconfig" "$RES/monomachineconfig" "$RES/TerrariaServer.exe"; do
  ln -sf "$f" "$B/Resources/"
done
python3 -I "$T/extract_embedded.py" "$RES/TerrariaServer.exe" "$B/Resources" > /dev/null
python3 -I "$T/build_host.py" "$B/Resources/Probe.exe"
