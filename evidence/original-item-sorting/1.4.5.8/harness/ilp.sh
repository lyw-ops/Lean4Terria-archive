#!/bin/bash
# ilp.sh <Type> <Method>  : disassemble one method of the local read-only TerrariaServer.exe (1.4.5.8)
H="$(cd "$(dirname "$0")" && pwd -P)"
EXE="${TERRARIA_EXE:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/TerrariaServer.exe}"
python3 -I "$H/tools/cil_probe.py" "$EXE" "$@"
