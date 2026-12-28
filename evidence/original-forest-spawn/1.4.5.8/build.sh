#!/usr/bin/env bash
# Compile Lean4Terria.OriginalForestSpawn into build/ (private; the module imports only Std, so the shared build is not needed).
# usage: build.sh [SOURCE.lean [BUILD_DIR]]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
src="$(cd "$(dirname "${1:-$repo/Lean4Terria/OriginalForestSpawn.lean}")" && pwd)/$(basename "${1:-OriginalForestSpawn.lean}")"
out="${2:-$here/build}"
mkdir -p "$out/lib/Lean4Terria"
cd "$repo"
lean -R "$(dirname "$(dirname "$src")")" -o "$out/lib/Lean4Terria/OriginalForestSpawn.olean" -i "$out/lib/Lean4Terria/OriginalForestSpawn.ilean" "$src"
echo "built $out/lib/Lean4Terria/OriginalForestSpawn.olean from $src"
