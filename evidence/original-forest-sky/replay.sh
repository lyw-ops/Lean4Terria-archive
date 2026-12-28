#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
if [[ "${1:-}" == "--native" ]]; then "$fixture/build_probe.sh"; fi
lake build +Lean4Terria.OriginalForestSky
lake env lean --run "$fixture/Replay.lean" "$fixture/native.json"
