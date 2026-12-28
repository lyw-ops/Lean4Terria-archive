#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(cd "$here/../../../.." && pwd -P)
if [[ "${1:-}" == --native ]]; then
  python3 "$here/capture-crafts.py" | tee "$here/native-crafts-final.log"
  python3 "$here/biome-cases.py" | tee "$here/biomes.native.log"
  python3 "$here/check-prefixes.py" | tee "$here/prefix-verify-native.log"
fi
python3 "$here/render-crafts.py"
cd "$repo"
lake build Lean4Terria.OriginalSession
lake env lean "$here/CraftReplay.lean" | tee "$here/craft-replay-final.log"
lake env lean --run "$here/CheckEnvironmentAndPrefixes.lean" "$here/../probe/work/seed42_recipes.wld" \
  "$here/biomes.native.json" "$here/prefix-verify.tsv" | tee "$here/environment-prefix-replay.log"
