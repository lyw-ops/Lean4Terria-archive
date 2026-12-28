#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../.." && pwd -P)"
cd "$repo"
lake build Lean4Terria.OriginalSelectedItemState
lake env lean --run "$here/Replay.lean" "${1:-$here/selection-wb4a63qa/native.json}"
