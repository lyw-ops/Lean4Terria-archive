#!/usr/bin/env bash
# Replay the desktop bound-Mechanic hurt cases through OriginalDungeonMechanic.advanceAmong.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
capture="${1:-$here/combat-hurt-w1y2ueit/native.json}"
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/HurtReplay.lean" "$capture"
