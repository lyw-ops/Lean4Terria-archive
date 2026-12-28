#!/bin/bash
# dump.sh <Type> <Method> [server]  -> private read-only IL dump of the installed 1.4.5.8 assembly
R="$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources"
H="$(cd "$(dirname "$0")" && pwd -P)/../../original-item-sorting/1.4.5.8/harness/ilp.sh"
if [ "$3" = server ]; then P=TerrariaServer; EXE="$R/TerrariaServer.exe"; else P=Terraria; EXE="$R/Terraria.exe"; fi
TERRARIA_EXE="$EXE" bash "$H" il "$1" "$2" > "$(dirname "$0")/$P.${1#Terraria.}.$2.il" 2>&1
