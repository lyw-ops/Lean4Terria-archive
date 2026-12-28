#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$here/../.." && pwd -P)"
cd "$repo"
export LEAN_PATH="$here/lean-build:$repo/.lake/build/lib/lean"
lean -o "$here/lean-build/Lean4Terria/OriginalHeldItemLight.olean" Lean4Terria/OriginalHeldItemLight.lean
lean -o "$here/lean-build/Reference.olean" "$here/Reference.lean"
lean --run "$here/CreationReplay.lean" "${1:-$here/removal-8a30wera/native.json}"
