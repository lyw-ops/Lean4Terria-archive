#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$work/../../.." && pwd -P)"
cd "$repo"
world="$repo/.lake/original-world/1.4.5.8-seed42/seed42_small.wld"
python3 "$work/prepare.py" "$work/native-drop-traces.json" > "$work/drop-reference.json"
lake build Lean4Terria.OriginalSession
lake env lean --run "$work/Compare.lean" "$work/drop-reference.json" "$world" "$work/native-seed-spawn.json" "$work/native-merge.json" | tee "$work/results.txt"
