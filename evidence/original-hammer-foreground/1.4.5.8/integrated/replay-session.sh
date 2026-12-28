#!/bin/bash
# Replay Terraria 1.4.5.8 foreground hammering and wall work through the production session.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/../../../.."
wall=.lake/original-wall-work/1.4.5.8
fixtures=()
for path in "$HERE"/../native/work/fg_*.json; do
  if [[ "$(basename "$path")" != fg_tables.json ]]; then
    fixtures+=("$path")
  fi
done
lake env lean --run "$HERE/SessionReplay.lean" "${fixtures[@]}" | tee "$HERE/session-replay-final.log"
lake env lean --run "$wall/integrated/SessionReplay.lean" "$wall"/native/work/place_*.json \
  "$wall"/native/work/hammer_*.json | tee "$HERE/old-wall-replay-final.log"
