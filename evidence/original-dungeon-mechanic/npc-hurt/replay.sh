#!/usr/bin/env bash
# Replay original bound-Mechanic traces through OriginalDungeonMechanic.advanceAmong.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if (( $# == 0 )); then set -- "$here"/session-*/native.json; fi
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/Replay.lean" "$@"
