#!/usr/bin/env bash
# Replay the desktop rescued-Mechanic / Guide town runs through OriginalTownCombat.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
capture="${1:-$here/../combat-town-qc68d76z/native.json}"
build="$("$here/build.sh" OriginalDungeonMechanic OriginalForestGuide)"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/TownReplay.lean" "$capture" "$here/../mechanic-names.json"
