#!/bin/bash
# Vanilla 1.4.5.8 captures for the bank removal round (private Mono host over the read-only Steam install).
# World: work/seed42_tree.wld = copy of source/seed42_small.wld. Outputs: work/cap_*.json, work/archive_check.txt, ...
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
cp source/seed42_small.wld work/seed42_tree.wld && chmod 644 work/seed42_tree.wld
rm -rf ./*.save
python3 capture.py   > work/capture.log
python3 check_archive.py
python3 rng_analyze.py > work/rng_analysis.txt
python3 probe_rng.py   > work/probe_rng.log
python3 capture2.py      > work/capture2.log
python3 probe_hitslots.py > work/probe_hitslots.log
python3 probe_support.py > work/probe_support.log
python3 persist_banks.py > work/persist_banks.log
python3 chest_capture.py > work/chest_capture.log     # own world copy work/chest_world.wld
shasum -a 256 source/seed42_small.wld work/seed42_tree.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
# persist_banks.json embeds .plr hashes, which include the save time; it is checked by its comparison fields instead
(cd work && shasum -a 256 cap_*.json cap2_*.json archive_check.txt rng_analysis.json probe_rng.json probe_hitslots.json support_matrix.json chest_*.json) > work/outputs.sha256
python3 - <<'PY'
import json; o = json.load(open("work/persist_banks.json"))
ok = all(o["banks_equal_P1_before_after_removal"].values()) and all(o["banks_equal_P1_after_P2_reload"].values()) and all(o["banks_equal_decode_P0_P1"].values())
print("persist_banks:", "OK" if ok else "FAILED")
PY
