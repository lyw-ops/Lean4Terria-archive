#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../../.."
base="$PWD/.lake/original-player-death"
mining="$base/mining"
if [[ ${1:-} == --native ]]; then
  python3 -B "$mining/capture_mining.py" | tee "$mining/native-matrix.log"
  python3 -B "$mining/capture_mining.py" --ghost-matrix | tee "$mining/native-ghosts.log"
fi
"$base/replay.sh" > "$mining/launch-regression.log" 2>&1
export LEAN_PATH="$base/lib"
lean --run "$mining/ReplayMining.lean" "$mining/desktop-played-copy.wld" "$mining"/style-*.json
