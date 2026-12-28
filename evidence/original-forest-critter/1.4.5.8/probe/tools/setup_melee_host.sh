#!/bin/bash
# setup_host.sh, then replace the host's TerrariaServer.exe symlink by the GetDrawHitbox-patched private copy
# (tools/patch_drawhitbox.py; the Steam file is only read).   usage: setup_melee_host.sh <workspace-dir>
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd -P)"
bash "$T/setup_host.sh" "$1"
R="$(cd "$1" && pwd -P)/host/Probe.app/Contents/Resources"
SRC="$(readlink "$R/TerrariaServer.exe" || echo "$R/TerrariaServer.exe")"
rm -f "$R/TerrariaServer.exe"
python3 -I "$T/patch_drawhitbox.py" "$SRC" "$R/TerrariaServer.exe"
