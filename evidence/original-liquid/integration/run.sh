#!/bin/bash
# Full-size seed42 liquid integration: vanilla 1.4.5.8 captures -> Lean replay of the tracked
# Lean4Terria.OriginalLiquid -> per-stage / per-tick comparison and timing.
#   usage: run.sh [--rebuild-host] [--tables] [--traces] [fixture ...]
#   --tables  also re-read the liquid-death tables from the runtime (out/death_tables.json); regenerating
#             Lean4Terria/OriginalLiquid/Objects.lean from them is a separate, explicit step (probe/gen_objects.py)
# Reads (never writes) the Steam install; the world is a private read-only copy; no game save is written.
set -euo pipefail
cd "$(dirname "$0")"
P=probe
if [ "${1:-}" = "--rebuild-host" ]; then shift; rm -rf $P/host; fi
TABLES=0; if [ "${1:-}" = "--tables" ]; then shift; TABLES=1; fi
TRACES=0; if [ "${1:-}" = "--traces" ]; then shift; TRACES=1; fi   # re-measure KillTile / dust draws in vanilla
[ -e $P/host/Probe.app/Contents/Resources/Probe.exe ] || bash $P/tools/setup_host.sh $P
if [ ! -e $P/work/seed42_full.wld ]; then
  mkdir -p $P/work; cp ../../original-world/1.4.5.8-seed42/seed42_small.wld $P/work/seed42_full.wld; chmod 444 $P/work/seed42_full.wld
fi
mkdir -p out
( cd $P && python3 run_vanilla.py "$@" ) | tee out/run_vanilla.log
[ $TABLES = 1 ] && ( cd $P && python3 death_tables.py )
if [ $TRACES = 1 ]; then ( cd $P && python3 trace_killtile_all.py && python3 trace_dust.py ); fi
( cd replay && lake build >/dev/null && lake build kill-check >/dev/null )
./replay/.lake/build/bin/kill-check $P/work/seed42_full.wld trace/killtile_all.vanilla.json trace/killtile_all.lean.json
python3 -c "
import json
v=json.load(open('trace/killtile_all.vanilla.json')); l=json.load(open('trace/killtile_all.lean.json'))
n=sum(a['draws']==b['draws'] and [list(i) for i in a['items']]==[list(i) for i in b['items']] for a,b in zip(v,l))
print('kill-check: %d/%d vanilla KillTile calls match (draws, created items)' % (n, len(v)))" | tee kill-check.log
( cd $P && python3 compare.py "$@" )
cp compare.log compare.mining-edits.log
( cd $P && LIQUID_EXTERNAL_EDITS=1 python3 compare.py pond_a_shaft pond_b_breach > /dev/null ) && cp compare.log compare.external-edits.log
( cd $P && python3 compare.py "$@" > /dev/null )   # leave compare.log / compare.json for the default path
( cd $P && python3 timing.py 3 > /dev/null )   # out/timing.json: best of 3 runs per fixture
( cd out && shasum -a 256 *.vanilla.liq.gz *.vanilla.json death_tables.json > SHA256SUMS )
