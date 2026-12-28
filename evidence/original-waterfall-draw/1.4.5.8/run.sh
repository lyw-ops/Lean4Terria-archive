#!/bin/bash
# WaterfallManager (vanilla 1.4.5.8) vs Lean4Terria.OriginalWaterfallDraw.
#   ./run.sh            full: rebuild the private host, recapture every vanilla scene, build, replay, controls, evidence
#   ./run.sh replay     skip the vanilla captures (uses traces/ as they are)
# Private host and HOME under probe/ (Steam install and seed42 read-only); private build under build/ (shared .lake/build
# is only read); nothing outside this directory and Lean4Terria/OriginalWaterfallDraw.lean is written.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -f work/seed42_tree.wld ] || cp source/seed42_small.wld work/seed42_tree.wld
  bash tools/setup_host.sh .
  python3 capture.py > ../traces/capture.log 2>&1
  cat ../traces/capture.log
fi
cd "$HERE/replay"
python3 gen_inputs.py
"$HERE/build.sh"
./run_replay.sh got Replay.lean | tee replay.out
grep -Eq "^ALL ([0-9]+)/\1 elements, ([0-9]+)/\2 scenes" replay.out
cp got/coverage.log coverage.log; cat coverage.log
python3 stats.py | tee stats.out
python3 controls.py
for c in no_turn_flip lip_160 rain_no_mask; do
  ./run_replay.sh "ctl_$c" "controls/$c.lean" --quiet > "control_$c.out" || true
  tail -2 "control_$c.out"
  ! grep -Eq "^ALL ([0-9]+)/\1 elements" "control_$c.out"
done
cd "$HERE"
rm -rf evidence/final; mkdir -p evidence/final
cp traces/*.json traces/capture.log replay/replay.out replay/coverage.log replay/stats.out replay/control_*.out determinism.txt evidence/final/
cp "$HERE/../../../Lean4Terria/OriginalWaterfallDraw.lean" evidence/final/
(cd evidence/final && shasum -a 256 * > SHA256SUMS)
echo "run.sh OK"
