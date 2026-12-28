#!/usr/bin/env bash
# Controlled Dungeon Slime fights through OriginalSession.step, then save and reload.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
out="$(mktemp -d "$here/combat-session.XXXXXXXX")"
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/CombatSession.lean" \
  "$here/post-skeletron-open.wld" "$here/base-character.plain" \
  "$out/Fixture-49.wld" "$out/Slime-After.wld" "$out/Slime-After.plain" | tee "$out/session.log"
echo "$out"
