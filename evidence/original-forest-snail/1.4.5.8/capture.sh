#!/usr/bin/env bash
# Vanilla 1.4.5.8 natural Snail (type 359) of the continuous seed-42 Guide run (born frame 3832, slot 11) and two arena samples.
#   capture.sh            re-capture through the private Mono host (needs the local Steam install; ~15 min), then rebuild
#   capture.sh --replay   only rebuild the derived files from probe/work/*.json
# Read-only: the Steam install, ~/Library/Application Support/Terraria, the archive trace; worlds are private copies.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  touch work/.run-start
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 bird_capture.py snailslot 3832 3832 > work/snailslot.log          # which slot NewNPC gives the snail: 11
  python3 snail_capture.py sn_original 3980 original 11 > work/sn_original.log
  python3 snail_capture.py sn_replica 3980 replica 11 > work/sn_replica.log
  python3 edge_capture.py snail_box 600 0 20261117 snail_box > work/snail_box.log
  python3 edge_capture.py snail_drop 520 0 20261117 snail_drop > work/snail_drop.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
fi
python3 critter_compare.py work/sn_replica.json work/sn_original.json | tee ../compare.txt
python3 archive_check.py | tee ../archive-check.txt
python3 critter_coverage.py work/sn_replica.json > /dev/null      # also writes work/sn_replica.interp.json
for n in snail_box snail_drop; do COVERAGE_OUT=../il-coverage-$n python3 critter_coverage.py work/$n.json > /dev/null; done
for n in sn_replica snail_box snail_drop; do
  python3 -c "import json,sys; r=json.load(open('work/$n.interp.json')); print('$n: CIL interpreter vs host, frames %d, identical %d (every captured NPC field and the stream table)' % (len(r), sum(x['same'] for x in r)))"
done | tee ../interp.txt
for n in sn_replica:natural snail_box:box snail_drop:drop; do
  python3 snail_tolean.py work/${n%%:*}.json ../cases/${n#*:}.txt
  python3 critter_trajectory.py work/${n%%:*}.json > ../trajectory-${n#*:}.txt
done
