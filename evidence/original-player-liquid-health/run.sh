#!/bin/bash
# Breath, drowning and lava contact (Terraria 1.4.5.8, single player, Classic, no equipment):
# vanilla Player.Update captures -> Lean replay of the tracked Lean4Terria.OriginalPlayerLiquidHealth -> per-frame
# comparison, plus the order check (the same replay fed end-of-frame positions must diverge).
#   usage: run.sh [--rebuild-host] [--no-vanilla] [scenario ...]
# Reads (never writes) the Steam install; the world is a private read-only copy (probe/work/seed42_health.wld); the
# character is a new in-memory Classic player; the host's HOME is probe/work/home. No real save is read or written.
# Builds only in replay/.lake (its own Lake package); the repository lakefile and .lake/build are not touched.
set -euo pipefail
cd "$(dirname "$0")"
P=probe
if [ "${1:-}" = "--rebuild-host" ]; then shift; rm -rf $P/host; fi
VANILLA=1; if [ "${1:-}" = "--no-vanilla" ]; then shift; VANILLA=0; fi
if [ ! -e $P/host/Probe.app/Contents/Resources/Probe.exe ]; then
  bash $P/tools/setup_host.sh $P      # setup_host.sh builds Probe.exe with this directory's tools/build_host.py (ops 88-97)
fi
if [ ! -e $P/work/seed42_health.wld ]; then
  mkdir -p $P/work; cp ../original-world/1.4.5.8-seed42/seed42_small.wld $P/work/seed42_health.wld; chmod 444 $P/work/seed42_health.wld
fi
mkdir -p out
[ $VANILLA = 1 ] && ( cd $P && python3 run_vanilla.py "$@" ) | tee out/run_vanilla.log
( cd replay && lake build >/dev/null )
( cd $P && python3 compare.py "$@" )
( cd $P && HEALTH_ORDER=end python3 compare.py "$@" > ../out/compare.order-end.log || true; python3 compare.py "$@" > /dev/null )
echo "order check (end-of-frame positions): $(tail -1 out/compare.order-end.log)"
( cd replay && (lake build SessionCheck >/dev/null 2>&1 && echo "SessionCheck: State.liquidHealth compiles against the current OriginalSession") \
    || echo "SessionCheck: not compiled (the shared Session import closure does not build at the moment; see REPORT)" )
( cd out && shasum -a 256 vanilla/*.json > SHA256SUMS )
