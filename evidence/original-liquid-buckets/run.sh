#!/bin/bash
# Buckets and sponges (Player.ItemCheck_UseBuckets, 1.4.5.8 single player): vanilla probe captures ->
# Lean replay of the tracked Lean4Terria.OriginalLiquidBuckets -> per-frame comparison.
#   usage: run.sh [--rebuild-host] [--no-vanilla] [scenario ...]
# Reads (never writes) the Steam install; the world is a private read-only copy (probe/work/seed42_buckets.wld);
# the probe's HOME is probe/home; no real world or player save is read or written.
set -euo pipefail
cd "$(dirname "$0")"
P=probe
if [ "${1:-}" = "--rebuild-host" ]; then shift; rm -rf $P/host; fi
VANILLA=1; if [ "${1:-}" = "--no-vanilla" ]; then shift; VANILLA=0; fi
[ -e $P/host/Probe.app/Contents/Resources/Probe.exe ] || bash $P/tools/setup_host.sh $P
if [ ! -e $P/work/seed42_buckets.wld ]; then
  mkdir -p $P/work; cp ../original-world/1.4.5.8-seed42/seed42_small.wld $P/work/seed42_buckets.wld; chmod 444 $P/work/seed42_buckets.wld
fi
mkdir -p out
( cd $P && python3 item_stats.py > /dev/null )
[ $VANILLA = 1 ] && ( cd $P && python3 run_vanilla.py "$@" ) | tee out/run_vanilla.log
( cd replay && lake build >/dev/null )
( cd $P && python3 compare.py "$@" )
# Re-run the same cases through the integrated desktop world simulation.
./integrated/replay-session.sh "$@"
( cd out && shasum -a 256 *.vanilla.json item_stats.json > SHA256SUMS )
