#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
trace="${1:-$here/../combat-prefix-l8vokg5h/native.json}"
build="$("$here/build.sh" OriginalTownCombat)"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../../.."
LEAN_PATH="$build" lean --run "$here/PrefixReplay.lean" "$trace"
