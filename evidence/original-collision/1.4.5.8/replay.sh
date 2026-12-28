#!/usr/bin/env bash
set -euo pipefail
trial_dir=$(cd "$(dirname "$0")" && pwd)
repo_dir=$(git -C "$trial_dir" rev-parse --show-toplevel)
world_dir="$repo_dir/.lake/original-world/1.4.5.8-seed42"
steam_app="${TERRARIA_STEAM_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$repo_dir"
lake build Lean4Terria.OriginalCollision
python3 "$trial_dir/fuzz.py" "$trial_dir" "$world_dir"
lake env lean --run "$trial_dir/Fuzz.lean" "$trial_dir/fuzz-input.json" "$trial_dir/fuzz-lean.json" \
  "$world_dir/seed42_small.wld" "$trial_dir/effective-tile-rules.json"
mkdir -p "$trial_dir/probe-save"
cd "$trial_dir/host/Probe.app/Contents/MacOS"
DYLD_LIBRARY_PATH="$steam_app/Contents/MacOS/osx" ./Probe.bin.osx \
  "$trial_dir/fuzz.in.bin" "$trial_dir/fuzz-vanilla.bin" "$trial_dir/probe-save" < /dev/null
cd "$trial_dir"
python3 compare.py | tee results.txt
