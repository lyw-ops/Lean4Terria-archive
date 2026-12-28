#!/bin/bash
# Re-run the vanilla 1.4.5.8 liquid captures and the Lean replay comparison.
#   usage: run.sh [--rebuild-host] [scenario ...]
# Reads (never writes) the Steam install; the world is a private read-only copy in work/.
# Outputs: out/<scenario>.json|.csv|.queue.csv (vanilla), out/<scenario>.lean.json, compare.log, compare.json,
#          out/SHA256SUMS
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = "--rebuild-host" ]; then shift; rm -rf host; fi
[ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
if [ ! -e work/seed42_liquid.wld ]; then
  mkdir -p work
  cp ../../original-world/1.4.5.8-seed42/seed42_small.wld work/seed42_liquid.wld
  chmod 444 work/seed42_liquid.wld
fi
mkdir -p out
python3 run_vanilla.py "$@" | tee out/run_vanilla.log
(cd ../draft && lake build >/dev/null)
python3 compare.py "$@"
(cd out && shasum -a 256 $(ls *.json | grep -v '\.lean\.json$') > SHA256SUMS)
