#!/usr/bin/env bash
set -euo pipefail
test_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$test_dir/../../.."
world="${1:-.lake/original-world/1.4.5.8-seed42/seed42_small.wld}"
lake build Lean4Terria.OriginalSession
lake env lean --run "$test_dir/CheckLocks.lean" "$world" "$test_dir"/*.csv
lake env lean --run "$test_dir/CheckTransfers.lean" "$world"
lake env lean --run "$test_dir/CheckWorldGate.lean" "$world" "$test_dir/plantera-gate.wld"
lake env lean --run "$test_dir/CheckEdges.lean"
lake env lean --run "$test_dir/CheckVoidLoot.lean" "$world"
lake env lean --run "$test_dir/CheckDefaults.lean" "$test_dir/storage-item-defaults.tsv"
