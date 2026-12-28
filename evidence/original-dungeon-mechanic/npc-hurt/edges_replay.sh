#!/usr/bin/env bash
# Replay the desktop death and rescue edges through OriginalDungeonMechanic.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
capture="${1:-$here/combat-edges-vq8c9xc2/native.json}"
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/EdgesReplay.lean" "$capture" "$here/mechanic-names.json"
