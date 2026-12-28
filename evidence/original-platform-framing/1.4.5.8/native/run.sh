#!/bin/bash
# Vanilla 1.4.5.8 platform-framing captures (private Mono host over the read-only Steam install; per-run Program.SavePath,
# TMPDIR=home/, private world copies under work/).
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ] || [ ! -e host/Probe.app/Contents/Resources/Probe.exe ]; then bash tools/setup_host.sh .; fi
REAL="$HOME/Library/Application Support/Terraria"
touch work/.run-start
shasum -a 256 source/seed42_small.wld | tee work/source.sha256
rm -rf ./pf_*.save ./pfh_*.save
python3 pf_tables.py > work/pf_tables.log
python3 plat_grid.py  > work/plat_grid.log
python3 pf_hammer.py  > work/pf_hammer.log
python3 pf_digest.py
shasum -a 256 source/seed42_small.wld | tee work/after.sha256
n=$(find "$REAL" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
echo "files under the real Terraria save dir newer than this run: $n" | tee work/real-saves-check.txt
# pf_square.json itself carries genRand frame numbers of non-platform tiles (unseeded in the host): compare the digest
(cd work && shasum -a 256 pf_flat.json pf_s1.json pf_s2.json pf_square.platforms.json pf_tables.json hammer/pf_*.json) > work/outputs.sha256
