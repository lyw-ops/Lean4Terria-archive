#!/bin/bash
# Vanilla 1.4.5.8 captures for world chests / dressers (private Mono host over the read-only Steam install; isolated
# Program.SavePath per case and TMPDIR=home/; worlds are private copies under work/).
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
rm -rf ./*.save
python3 chest_capture.py  > work/chest_capture.log
python3 chest_capture2.py > work/chest_capture2.log
shasum -a 256 source/seed42_small.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
# chest_world_saved.wld / chest2_save_reopen*.json embed save-time fields; the reload checks compare their contents instead
(cd work && shasum -a 256 $(ls chest_*.json chest2_*.json | grep -v save_reopen)) > work/outputs.sha256
python3 - <<'PY'
import json; r = json.load(open("work/chest2_save_reopen_reload.json"))["reloaded"]
ok = (not r["loadFailed"]) and r["chest_at_B"] == 174 and r["first_free"] == 175 and \
     [(i["type"], i["stack"], i["prefix"]) for i in r["chest_B_reloaded"]["items"]] == [(3507, 1, 1), (3506, 1, 38), (9, 5, 0)]
print("vanilla save/reopen:", "OK" if ok else "FAILED")
PY
