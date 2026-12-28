#!/usr/bin/env bash
# Replay a session-matched original capture through the normal startArchive/step entry.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
run="${1:-$here/session-3246-566-g0cppsch}"
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/SessionReplay.lean" "$run/dungeon.wld" "$run/native.json"
