#!/bin/bash
# Vanilla 1.4.5.8 captures for foreground hammering (private Mono host over the read-only Steam install; per-case
# Program.SavePath, TMPDIR=home/, private world copies under work/).
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
rm -rf ./fg_*.save
python3 fg_tables.py > work/fg_tables.log
python3 fg_hammer.py  > work/fg_hammer.log
shasum -a 256 source/seed42_small.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
(cd work && shasum -a 256 fg_*.json) > work/outputs.sha256
