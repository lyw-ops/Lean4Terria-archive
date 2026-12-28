#!/usr/bin/env bash
# Vanilla 1.4.5.8 forest natural-spawn evidence: capture through the private Mono host, replay every attempt with the CIL
# interpreter, write traces for the sample seeds and the executed-IL coverage.
#   capture.sh            re-capture (needs the local Steam install; ~30 s) and rebuild every derived file
#   capture.sh --replay   only rebuild the derived files from probe/work/*.json (no Terraria needed)
# Read-only: the Steam install, ~/Library/Application Support/Terraria; the world is a private copy in probe/work.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  touch work/.run-start
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 capture.py spawnpoint spawnpoint_wide nearby_1 nearby_5 | cut -c1-200
  # continuous runs on the complete world (Guide and Old Man kept), 6000 frames each (~2 min each)
  python3 fullworld.py fw_desktop 6000 --scan --spawn-scan > work/fw_desktop.log
  python3 fullworld.py fw_noscan 6000 > work/fw_noscan.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
fi
cp work/spawnpoint.json work/spawnpoint_wide.json work/nearby_1.json work/nearby_5.json ../cases/
python3 tolean.py ../cases/spawnpoint.json ../cases/spawnpoint_wide.json ../cases/nearby_1.json ../cases/nearby_5.json
python3 fw_tolean.py work/fw_desktop.json work/fw_noscan.json
python3 replay_py.py work/spawnpoint.json > ../interp-spawnpoint.txt
python3 replay_py.py work/spawnpoint_wide.json > ../interp-spawnpoint_wide.txt
python3 replay_py.py work/nearby_1.json > ../interp-nearby_1.txt
python3 replay_py.py work/nearby_5.json > ../interp-nearby_5.txt
tail -n1 ../interp-*.txt
for s in 1796 146 4204 3758 2554 1; do python3 trace.py work/spawnpoint.json "$s"; done
python3 coverage_il.py work/spawnpoint.json work/spawnpoint_wide.json > /dev/null
python3 coverage_il.py --surface work/spawnpoint.json work/spawnpoint_wide.json > /dev/null
cd "$here"
shasum -a 256 cases/*.json cases/*.txt interp-*.txt traces/*.txt il-coverage/*.txt il-coverage-surface/*.txt probe/*.py probe/tools/spawninterp.py probe/tools/ilpath.py probe/needs.json > capture.SHA256SUMS
