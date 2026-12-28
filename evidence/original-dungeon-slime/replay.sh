#!/usr/bin/env bash
# Replay every captured original NPC 71 trace through Lean4Terria.OriginalDungeonSlime.
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if (( $# == 0 )); then
  set -- "$fixture"/natural-*/native.json "$fixture"/controlled-*/native.json "$fixture"/arena-*/native.json
fi
build="$("$fixture/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$fixture/../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$fixture/Replay.lean" "$@"
