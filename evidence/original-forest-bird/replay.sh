#!/usr/bin/env bash
set -euo pipefail
probe_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$probe_dir/../.."
lake build +Lean4Terria.OriginalForestBird
if [[ "${1:-}" == "--capture" ]]; then
    python3 -B "$probe_dir/capture_bird.py" opening > "$probe_dir/opening-native.log"
    for route in approach blue blue-approach; do
        python3 -B "$probe_dir/capture_bird.py" "$route" --reuse-host > "$probe_dir/$route-native.log"
    done
    python3 -B "$probe_dir/capture_edges.py" > "$probe_dir/edges-native.log"
fi
python3 -B "$probe_dir/verify_opening.py"
for route in opening approach blue blue-approach; do
    lake env lean --run "$probe_dir/ReplayBird.lean" "$probe_dir/$route.wld" "$probe_dir/$route.json"
    lake env lean --run "$probe_dir/ReplayBird.lean" "$probe_dir/$route.wld" "$probe_dir/$route.json" --saved-terrain
done
lake env lean --run "$probe_dir/ReplayBird.lean" --edges "$probe_dir/edges.wld" "$probe_dir/edges.json"
