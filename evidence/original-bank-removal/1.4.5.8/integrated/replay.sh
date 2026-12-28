#!/usr/bin/env bash
set -euo pipefail
test_dir="$(cd "$(dirname "$0")" && pwd)"
source_dir="$test_dir/../claude-draft"
cd "$test_dir/../../../.."
lake build Lean4Terria.OriginalSession
lake env lean --run "$test_dir/CheckSession.lean" "$source_dir"/fixture/*.json
lake env lean --run "$test_dir/source-replay/Boundary.lean" "$source_dir"/fixture-boundary/*.json
