#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixture="$PWD/.lake/original-player-rng"
combat="$PWD/.lake/original-starter-melee/1.4.5.8/integrated"
"$fixture/replay.sh"
export LEAN_PATH="$fixture/lib"
target="$fixture/lib/Lean4Terria/OriginalSession.olean"
if [[ -L "$target" ]]; then unlink "$target"; fi
lean -o "$target" Lean4Terria/OriginalSession.lean
lean --run "$fixture/ProductionFloor.lean" "$fixture"/{quiet,quiet-floor-1,quiet-jump,quiet-mana-1}.json
if [[ $# -eq 0 ]]; then
  set -- "$combat"/cases/*.json
fi
lean --run "$combat/SessionReplay.lean" "$combat/contact-boundary.json" "$@"
