#!/usr/bin/env bash
# Vanilla 1.4.5.8 reference for the production crafting-grid catalogue (every item type, every recipe), read through
# the grid round's private host (../probe/host: private TerrariaServer.exe / FNA.dll / Probe.exe copies). The Steam
# install and ~/Library/Application Support/Terraria are read only and checked before and after; worlds and *.save
# folders are private copies inside ../probe, removed after each run.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
real="$HOME/Library/Application Support/Terraria"
cd "$here"; mkdir -p work; rm -f work/items_*.json work/recipes_*.json
( cd ../probe && python3 -I tools/private_binary.py check \
    && python3 -I tools/private_binary.py check host/Probe.app/Contents/Resources/TerrariaServer.exe host/Probe.app/Contents/Resources/FNA.dll host/Probe.app/Contents/Resources/Probe.exe ) > work/guards-before.txt
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/steam-sha-before.txt
touch work/.run-start
python3 probe/cp_dump.py env
for a in 1 1001 2001 3001 4001 5001 6001; do b=$((a + 999)); [ $b -gt 6195 ] && b=6195; python3 probe/cp_dump.py items $a $b; done
python3 probe/cp_dump.py recipes 0 1799
python3 probe/cp_dump.py recipes 1800 3602
python3 probe/cp_dump.py tiles
python3 probe/cp_dump.py tipkeys
python3 probe/cp_dump.py anim
python3 probe/cp_dump.py texalias
python3 -I probe/cp_tolean.py work cases
python3 -I probe/gen_data.py work ../../../../Lean4Terria/OriginalForestGuideCraftGridCatalog/Data.lean
# the grid round's 1123-frame script again, client start-up order (cases/grid: the regression fixture of replay/Catalog.lean)
cp ../probe/work/gg_lang.json work/gg_lang.grid-round.json
python3 probe/cp_grid.py capture > work/cpgg.log
python3 probe/cp_grid.py data > work/cpggd.log
cp work/gg_lang.grid-round.json ../probe/work/gg_lang.json        # gg_data.py rewrites it (same strings)
mv ../probe/work/cpgg.json ../probe/work/cpggd.json work/
mkdir -p cases/grid
( cd ../probe && python3 -I gg_tolean.py ../catalog-production/work/cpgg.json ../catalog-production/work/cpggd.json ../catalog-production/cases/grid )
rm -rf ../probe/cp*.save ../probe/work/cp*.wld ../probe/cp*.cmd.bin ../probe/cp*.res*.bin
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" "$APP/Contents/Resources/FNA.dll" > work/steam-sha-after.txt
cmp work/steam-sha-before.txt work/steam-sha-after.txt && echo "Steam Terraria.exe / TerrariaServer.exe / FNA.dll unchanged" | tee work/real-saves-check.txt
n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save directory newer than this capture: $n" | tee -a work/real-saves-check.txt
