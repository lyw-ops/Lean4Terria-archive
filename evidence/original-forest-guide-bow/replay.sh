#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
if [[ "${1:-}" == "--native" ]]; then bash "$fixture/capture.sh"; fi
lake build +Lean4Terria.OriginalForestGuideBow
lake env lean --run "$fixture/Replay.lean" "$fixture/native.json"
