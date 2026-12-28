#!/bin/bash
# ildump.sh <Type> <Method> <outname> : disassemble one method of the read-only Steam game assembly into il/<outname>.il
# (the host copy is patched in Item.GetDrawHitbox, tools/patch_drawhitbox.py, so dumps read the Steam file)
cd "$(dirname "$0")"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
python3 -I tools/cil_probe.py "$APP/Contents/Resources/TerrariaServer.exe" il "$1" "$2" > "il/$3.il"
