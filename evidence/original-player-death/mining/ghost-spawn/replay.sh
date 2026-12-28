#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../../../.."
fixture="$PWD/.lake/original-player-death/mining/ghost-spawn"
cases=(base moved platform edge scope occupied)
if [[ ${1:-} == --native ]]; then
  python3 -B "$fixture/capture_ghost.py" "${cases[@]}" | tee "$fixture/native.log"
  python3 -B "$fixture/capture_ghost.py" base --ai 200 | tee "$fixture/native-ai.log"
fi
mkdir -p "$fixture/lib/Lean4Terria"
for dependency in "$PWD"/.lake/build/lib/lean/Lean4Terria/*; do
  case "${dependency##*/}" in OriginalGhostSpawn.*) continue ;; esac
  link="$fixture/lib/Lean4Terria/${dependency##*/}"
  if [[ ! -L "$link" && ! -e "$link" ]]; then ln -s "$dependency" "$link"; fi
done
export LEAN_PATH="$fixture/lib"
lean -o "$fixture/lib/Lean4Terria/OriginalGhostSpawn.olean" Lean4Terria/OriginalGhostSpawn.lean
inputs=()
for name in "${cases[@]}"; do inputs+=("$fixture/$name.json"); done
if [[ -f "$fixture/base-ai.json" ]]; then inputs+=("$fixture/base-ai.json"); fi
lean --run "$fixture/ReplayGhost.lean" "${inputs[@]}"
