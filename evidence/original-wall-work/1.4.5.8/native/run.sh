#!/bin/bash
# Vanilla 1.4.5.8 captures for background walls (private Mono host over the read-only Steam install; per-case
# Program.SavePath, TMPDIR=home/, private world copies under work/).
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
cp source/seed42_small.wld work/seed42_tree.wld && chmod 644 work/seed42_tree.wld
rm -rf ./*.save
python3 wall_tables.py > work/wall_tables.log
python3 wall_place.py  > work/wall_place.log
[ -e wall_hammer.py ] && python3 wall_hammer.py > work/wall_hammer.log
[ -e wall_save.py ] && python3 wall_save.py > work/wall_save.log
shasum -a 256 source/seed42_small.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
(cd work && shasum -a 256 wall_tables.json place_*.json hammer_*.json wall_save.json) > work/outputs.sha256
