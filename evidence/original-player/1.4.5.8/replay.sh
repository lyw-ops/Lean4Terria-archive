#!/usr/bin/env bash
set -euo pipefail
trial_dir=$(cd "$(dirname "$0")" && pwd)
repo_dir=$(git -C "$trial_dir" rev-parse --show-toplevel)
steam_app="${TERRARIA_STEAM_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
world_dir="$repo_dir/.lake/original-world/1.4.5.8-seed42"
cd "$repo_dir"
lake build Lean4Terria.OriginalPlayerCollision
python3 "$trial_dir/prepare.py" "$trial_dir"
lake env lean --run "$trial_dir/Compare.lean" "$trial_dir/input.json" | tee "$trial_dir/results.txt"
python3 "$trial_dir/parts-tools/cases.py" "$trial_dir"
python3 "$trial_dir/parts-tools/build_host.py" "$trial_dir/parts-host/Probe.app/Contents/Resources/Probe.exe"
mkdir -p "$trial_dir/parts-save"
(
    cd "$trial_dir/parts-host/Probe.app/Contents/MacOS"
    DYLD_LIBRARY_PATH="$steam_app/Contents/MacOS/osx" ./Probe.bin.osx \
      "$trial_dir/parts-commands.bin" "$trial_dir/parts-native.bin" "$trial_dir/parts-save" < /dev/null
)
lake env lean --run "$trial_dir/Parts.lean" "$trial_dir/parts-cases.json" "$trial_dir/parts-lean.json"
python3 "$trial_dir/parts-tools/compare.py" "$trial_dir" | tee "$trial_dir/parts-results.txt"
lake env lean --run "$world_dir/TerrainEditChecks.lean" "$world_dir/seed42_small.wld" | tee "$world_dir/terrain-edit-results.txt"
