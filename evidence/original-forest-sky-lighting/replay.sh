#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
lake build +Lean4Terria.OriginalForestSkyLighting +Lean4Terria.OriginalWorld
if [[ "${1:-}" == "--native" ]]; then bash "$fixture/capture.sh"; fi
lake env lean --run "$fixture/Replay.lean" "$fixture/native.json"
