#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture/../.."
lake build +Lean4Terria.OriginalForestAmbience
if [[ "${1:-}" == "--native" ]]; then
    python3 -B "$fixture/capture.py" > "$fixture/forest-native.log"
    python3 -B "$fixture/capture.py" --reuse-host --name residents --load-seed 20261139 --frames 1210 > "$fixture/residents-native.log"
    python3 -B "$fixture/capture_edges.py" > "$fixture/edges-native.log"
fi
for name in residents forest; do
    lake env lean --run "$fixture/Replay.lean" "$fixture/$name.wld" "$fixture/$name.json"
done
lake env lean --run "$fixture/Replay.lean" --edges "$fixture/edges.json"
