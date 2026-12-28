#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(cd "$here/../../../.." && pwd -P)
if [[ "${1:-}" == --native ]]; then python3 "$here/capture.py" | tee "$here/native.log"; fi
python3 "$here/render-replay.py"
cd "$repo"
lake build Lean4Terria.OriginalSession
lake env lean "$here/Mixed.lean" | tee "$here/session.log"
