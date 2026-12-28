#!/usr/bin/env bash
# Vanilla ItemSlot.DrawItemIcon for every reachable item (probe/cp_icons.py) through the grid round's private host.
# Same guards as capture.sh: Steam binaries hash-checked before and after, the real save folder checked, transient host
# files removed.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
real="$HOME/Library/Application Support/Terraria"
cd "$here"; mkdir -p work; rm -f work/icons_*.json
( cd ../probe && python3 -I tools/private_binary.py check ) > work/icons-guards-before.txt
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/icons-steam-sha-before.txt
touch work/.icons-run-start
n=$(python3 probe/cp_icons.py count | cut -d' ' -f1)
for a in $(seq 0 800 $((n - 1))); do python3 probe/cp_icons.py $a $((a + 799)); done
python3 probe/cp_icons.py extra
rm -rf ../probe/cp*.save ../probe/work/cp*.wld ../probe/cp*.cmd.bin ../probe/cp*.res*.bin
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/icons-steam-sha-after.txt
cmp work/icons-steam-sha-before.txt work/icons-steam-sha-after.txt && echo "Steam Terraria.exe / TerrariaServer.exe / FNA.dll unchanged" | tee work/icons-real-saves-check.txt
echo "files under the real Terraria save directory newer than this capture: $(find "$real" -newer work/.icons-run-start -type f 2>/dev/null | wc -l | tr -d ' ')" | tee -a work/icons-real-saves-check.txt
