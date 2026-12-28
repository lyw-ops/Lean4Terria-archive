#!/bin/bash
# Rerun the vanilla 1.4.5.8 water-style captures (private Mono host, independent HOME probe/work/home, private copy of
# the read-only seed42 world) and the frame-by-frame Lean comparison of Lean4Terria.OriginalSceneWaterStyle.
# usage: ./run.sh            capture (and compare with the previous capture byte for byte), replay, compare
#        ./run.sh replay     skip the vanilla capture (uses traces/)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -f host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  mkdir -p work && cp -f source/seed42_small.wld work/seed42_sws.wld && chmod u+w work/seed42_sws.wld
  rm -rf ../traces.prev; [ -d ../traces ] && cp -R ../traces ../traces.prev
  ./il_client_server.sh > ../traces/client_server_il.txt
  python3 capture.py > ../traces/capture.log 2>&1 || { cat ../traces/capture.log; exit 1; }
  if [ -d ../traces.prev ]; then
    for g in thresholds fountains transitions extras; do cmp "../traces/$g.json" "../traces.prev/$g.json"; done
    echo "determinism: traces identical to the previous capture" | tee ../traces/determinism.txt
    rm -rf ../traces.prev
  fi
fi
cd "$HERE/replay"
python3 gen_replay.py
cd "$HERE"
./build.sh
SWS_REPLAY_DIR="$HERE/replay" ./build.sh run "$HERE/replay/Replay.lean"
python3 replay/compare.py            # exits non-zero unless every field matches and both failure controls fail
python3 replay/gen_coverage.py
tail -4 replay/compare.out
echo "run.sh OK"
