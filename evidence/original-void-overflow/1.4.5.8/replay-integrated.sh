#!/usr/bin/env bash
set -euo pipefail
test_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$test_dir/../../.."
world="${1:-.lake/original-world/1.4.5.8-seed42/seed42_small.wld}"
lake build Lean4Terria.OriginalSession
lake env lean --run "$test_dir/CheckIntegrated.lean" "$test_dir/native-steps.json"
lake env lean --run "$test_dir/CheckLootAll.lean" "$test_dir/native-loot-all.json" "$world"
