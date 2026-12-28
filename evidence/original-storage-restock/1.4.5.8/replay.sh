#!/usr/bin/env bash
set -euo pipefail
test_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$test_dir/../../.."
world="${1:-.lake/original-world/1.4.5.8-seed42/seed42_small.wld}"
lake build Lean4Terria.OriginalSession
lake env lean --run "$test_dir/CheckRestock.lean" "$world" "$test_dir"/fixtures/*.json
lake env lean --run "$test_dir/CheckAmmo.lean" "$test_dir/native-item-ammo.json"
lake env lean --run "$test_dir/CheckSplit.lean" "$test_dir/native-split-replay.json"
