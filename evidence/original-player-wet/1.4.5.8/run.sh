#!/bin/bash
# Rerun the vanilla captures (private Mono host, independent HOME probe/home, read-only seed42 copy probe/source plus
# private pool fixtures) and the Lean replay of Lean4Terria.OriginalPlayerWet (production OriginalSession).
# usage: ./run.sh [replay]   (replay: skip the vanilla captures)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCEN="w_walk_in w_fall_in w_bottom_jumps w_surface_100 w_shallow_161 w_shallow_160 w_shallow_exit h_walk_in h_fall_in h_bottom_jumps h_shallow_161"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -f host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 capture_wet.py $SCEN > ../traces/capture.log 2>&1
fi
cd "$HERE/replay"
python3 gen_replay.py LiquidReplay $SCEN
cd "$HERE/../../.."
lake build Lean4Terria.OriginalSession
lake env lean "$HERE/replay/LiquidReplay.lean" | tee "$HERE/session-replay.log"
grep -q "^TOTAL 1845/1845 frames" "$HERE/session-replay.log"
