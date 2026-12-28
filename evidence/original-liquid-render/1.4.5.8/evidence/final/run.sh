#!/bin/bash
# Rerun the vanilla LiquidRenderer captures (private Mono host with ops 84-88, independent HOME probe/home,
# read-only seed42 copy plus private fixtures) and the bit-exact Lean replay of Lean4Terria.OriginalLiquidRender.
# usage: ./run.sh [replay]     (replay: skip the vanilla captures)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCEN="w_pool_surface w_pool_sky w_half_slope w_half_slope_low w_fall l_pool_sky h_pool_sky s_pool_sky l_fall h_fall w_two_frames"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -f host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 capture_render.py > ../traces/capture.log 2>&1           # all scenes and the clock
fi
cd "$HERE/replay"
python3 gen_replay.py RenderReplay $SCEN
python3 controls.py
python3 sanity.py
cd "$HERE"
./build.sh
./build.sh run "$HERE/replay/RenderReplay.lean" | tee replay/RenderReplay.out
./build.sh run "$HERE/replay/NegControl.lean" > replay/NegControl.out
./build.sh run "$HERE/replay/FreshControl.lean" > replay/FreshControl.out
./build.sh run "$HERE/replay/Sanity.lean" > replay/Sanity.out          # IL-only parts: structural checks, not a vanilla comparison
tail -1 replay/NegControl.out; grep "^w_two_frames" replay/FreshControl.out
grep -q "^TOTAL 9582/9582 cache elements, clock 230/230" replay/RenderReplay.out
! grep -q "^TOTAL 9582/9582" replay/NegControl.out
! grep -q "^w_two_frames: 961/961" replay/FreshControl.out
grep -q "^SANITY OK" replay/Sanity.out
echo "run.sh OK"
