#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$work/../../.." && pwd)"
cd "$repo"
world="$repo/.lake/original-world/1.4.5.8-seed42/seed42_small.wld"
if [[ "${1:-}" == "--regenerate" ]]; then
  app="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
  "$work/tools/setup_host.sh" "$work"
  python3 "$work/tools/mining_ref.py" "$work" "$app/Contents/MacOS/osx"
  python3 "$work/tools/replay_ref.py" "$work" "$app/Contents/MacOS/osx" > "$work/native-summary.txt"
  python3 "$work/tools/itemcheck_ref.py" "$work" "$app/Contents/MacOS/osx"
  cp "$world" "$work/seed42_small.wld"
  python3 "$work/tools/world_mining_ref.py" "$work" "$app/Contents/MacOS/osx" "$work/seed42_small.wld"
fi
lake build Lean4Terria.OriginalSession
lake env lean --run "$work/Compare.lean" "$work/native-reference.json" | tee "$work/results.txt"
python3 "$work/prepare_session.py" "$work" > "$work/session-replay.json"
lake env lean --run "$work/Integration.lean" "$work/session-replay.json" "$world" | tee "$work/session-results.txt"
