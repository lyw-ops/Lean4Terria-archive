#!/usr/bin/env bash
# Replay the desktop original combat captures of NPC 71 through Lean.
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if (( $# == 0 )); then
  set -- rules "$fixture/combat-rules-_lvw7avg/native.json" loot "$fixture/combat-loot-xxn8v14h/native.json" \
    strike "$fixture/combat-strike-sn33xtu_/native.json" contact "$fixture/combat-contact-ktzufjkf/native.json" \
    banner "$fixture/combat-banner-s06o8cwi/native.json" draw "$fixture/combat-draw-gp9fsw9k/native.json" \
    animate "$fixture/combat-animate-yo25sv_x/native.json"
fi
build="$("$fixture/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$fixture/../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$fixture/CombatReplay.lean" "$@"
