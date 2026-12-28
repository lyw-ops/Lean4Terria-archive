#!/bin/bash
# Void Bag / Void Vault pickup overflow, vanilla Terraria 1.4.5.8 Classic, private Mono host over the read-only Steam install.
# World: work/seed42_tree.wld = copy of source/seed42_small.wld; player: fresh Classic player 1 built by vanilla code in memory.
# usage: run.sh [--rebuild-host] [--il]      outputs: work/case_*.json, work/cases_summary.json, work/item_*.json, il/*.il
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh . ; shift || true; fi
mkdir -p work
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
cp source/seed42_small.wld work/seed42_tree.wld && chmod 644 work/seed42_tree.wld
rm -rf ./*.save
if [ "${1:-}" = "--il" ]; then bash ildump_void.sh; fi
python3 iteminfo.py    > work/iteminfo.log
python3 scan_unique.py > work/scan_unique.log
rm -f work/case_*.json work/cases_summary.json
python3 cases.py       > work/cases.log
shasum -a 256 source/seed42_small.wld work/seed42_tree.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
(cd work && shasum -a 256 case_*.json cases_summary.json item_info.json item_scan.json) > work/outputs.sha256
grep -c " ok$" work/cases.log | sed 's/^/cases ok: /'
