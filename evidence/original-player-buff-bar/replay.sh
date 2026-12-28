#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../.." && pwd -P)"
cd "$repo"
export LEAN_PATH="$here/lean-build:$repo/.lake/build/lib/lean"
lean -o "$here/lean-build/Lean4Terria/OriginalPlayerBuffBar.olean" Lean4Terria/OriginalPlayerBuffBar.lean
lean --run "$here/Replay.lean" "$1" "$here/fonts" "${@:2}"
