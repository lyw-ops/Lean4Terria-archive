#!/bin/bash
set -euo pipefail
suite_dir="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$suite_dir/../../.." && pwd)"
cd "$repo"
lake build Lean4Terria.OriginalPlayerMovement Lean4Terria.OriginalSpawn Lean4Terria.OriginalTileRules
if [[ "${1:-}" == "--world" ]]; then
  probe_dir="$suite_dir/full-world-probe"
  python3 "$suite_dir/prepare.py" "$probe_dir/direct-reference.json" > "$probe_dir/replay.json"
  lake env lean --run "$suite_dir/Compare.lean" "$probe_dir/replay.json" \
    "$repo/.lake/original-world/1.4.5.8-seed42/seed42_small.wld"
else
  python3 "$suite_dir/prepare.py" "$suite_dir/movement_reference.json" > "$suite_dir/replay.json"
  lake env lean --run "$suite_dir/Compare.lean" "$suite_dir/replay.json"
fi
