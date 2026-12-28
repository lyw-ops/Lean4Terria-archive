#!/bin/bash
# ildump.sh <Type> <Method> <outname> : disassemble one method of the read-only game assembly into il/<outname>.il
cd "$(dirname "$0")"
python3 -I tools/cil_probe.py host/Probe.app/Contents/Resources/TerrariaServer.exe il "$1" "$2" > "il/$3.il"
