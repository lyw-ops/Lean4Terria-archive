#!/bin/bash
# usage: run_all_captures.sh ARCH  -> captures every corpus on ARCH sequentially (log: runs-arm/capture-ARCH.log)
cd "$(dirname "$0")"
for n in granite-natural granite-focus granite-mixed granite-expert bat-flight granite-flight bat-mixed bat-loot granite-loot; do
  echo "== $n $1 $(date +%T)"
  python3 -I capture_mono.py $n $1 2>&1 | tail -15
done
echo "ALL DONE $1 $(date +%T)"
