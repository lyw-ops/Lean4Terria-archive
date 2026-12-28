#!/bin/bash
# Vanilla 1.4.5.8 captures for the starter melee weapons (Copper Shortsword 3507, Wooden Sword 24): private Mono host
# over the read-only Steam install (TerrariaServer.exe copied into host/ with the four documented patches,
# tools/patch_drawhitbox.py), per-case Program.SavePath, TMPDIR=home/, private world copies under work/.
# usage: run.sh [--rebuild-host]
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_melee_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
mkdir -p work home
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
rm -rf ./*.save
python3 -I tools/xnb_size.py Item_24 Item_3507 Projectile_938 > work/texture_sizes.txt
python3 item_stats.py   > work/item_stats.log
python3 strike_probe.py > work/strike_probe.log
python3 melee_capture.py > work/melee_capture.log
python3 melee_npc.py     > work/melee_npc.log
shasum -a 256 source/seed42_small.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
(cd work && shasum -a 256 texture_sizes.txt item_stats.json strike_probe.json melee_*.json npc_*.json) > work/outputs.sha256
