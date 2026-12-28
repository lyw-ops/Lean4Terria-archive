#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixture="$PWD/.lake/original-player-rng"
if [[ ${1:-} == --native ]]; then
  python3 -B "$fixture/trace.py" quiet --ticks 3
  python3 -B "$fixture/trace.py" quiet --ticks 3 --mana-heat 1
  python3 -B "$fixture/trace.py" quiet --ticks 3 --floor-type 1
  python3 -B "$fixture/trace.py" quiet --ticks 46 --jump
  python3 -B "$fixture/trace.py" wooden_sword --ticks 65
fi
mkdir -p "$fixture/lib/Lean4Terria"
for dependency in "$PWD"/.lake/build/lib/lean/Lean4Terria/*; do
  case "${dependency##*/}" in OriginalPlayerRandom.*) continue ;; esac
  link="$fixture/lib/Lean4Terria/${dependency##*/}"
  if [[ ! -L "$link" && ! -e "$link" ]]; then ln -s "$dependency" "$link"; fi
done
export LEAN_PATH="$fixture/lib"
lean -o "$fixture/lib/Lean4Terria/OriginalPlayerRandom.olean" Lean4Terria/OriginalPlayerRandom.lean
lean --run "$fixture/Replay.lean" "$fixture"/{quiet,quiet-mana-1,quiet-floor-1,quiet-jump,wooden_sword}.json
