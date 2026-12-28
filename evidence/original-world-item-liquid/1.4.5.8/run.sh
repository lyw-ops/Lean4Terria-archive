#!/bin/bash
# Rerun the vanilla captures (private Mono host with SETLIQUID, independent HOME probe/home, read-only seed42 copy plus
# private fixtures, Main.rand seeded 4242) and the Lean replay of Lean4Terria.OriginalWorldItemLiquid through production OriginalSession.
# usage: ./run.sh [replay]     (replay: skip the vanilla captures)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCEN="i_water_fall i_water_spawn_inside i_water_surface_pop i_water_wall i_puddle_65 i_puddle_64 i_water_combine h_honey_fall h_honey_surface l_lava_burn l_film_65 l_film_64"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  [ -f host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 capture_items.py > ../traces/capture_all.log 2>&1          # all scenarios, including s_shimmer_boundary
  python3 dump_item_lava.py > ../traces/item_lava_table.log 2>&1
fi
cd "$HERE/replay"
python3 gen_replay.py ItemLiquidReplay $SCEN
cd "$HERE/../../.."
lake build Lean4Terria.OriginalSession
lake env lean "$HERE/replay/ItemLiquidReplay.lean" | tee "$HERE/session-replay.log"
grep -q "^TOTAL 1430/1430 frames" "$HERE/session-replay.log"
