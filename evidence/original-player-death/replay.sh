#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
fixture="$PWD/.lake/original-player-death"
if [[ ${1:-} == --native ]]; then
  python3 -B "$fixture/capture.py"
  python3 -B "$fixture/capture.py" empty_right one_copper mixed_small seed_0_empty seed_1_empty seed_4_empty \
    eleven_gold seed_0_gold seed_1_gold seed_17_gold seed_81_gold --flight 8 --break-graves
  python3 -B "$fixture/capture.py" empty_right eleven_gold --air 64 --flight 80 --break-graves
  python3 -B "$fixture/capture.py" empty_right --air 64 --layout wall --flight 80 --break-graves
  python3 -B "$fixture/capture.py" seed_81_gold --air 64 --layout short-anchor --flight 100
  python3 -B "$fixture/capture.py" empty_right --flight 8 --break-graves --language en-US
  python3 -B "$fixture/capture.py" empty_right --flight 8 --break-graves --language en-US --visible
  python3 -B "$fixture/capture.py" empty_right --flight 8 --break-graves --language en-US --offscreen
  python3 -B "$fixture/capture.py" eleven_gold --flight 8 --break-graves --language en-US --visible
fi
mkdir -p "$fixture/lib/Lean4Terria"
for dependency in "$PWD"/.lake/build/lib/lean/Lean4Terria/*; do
  case "${dependency##*/}" in OriginalPlayerDeath.*) continue ;; esac
  link="$fixture/lib/Lean4Terria/${dependency##*/}"
  if [[ ! -L "$link" && ! -e "$link" ]]; then ln -s "$dependency" "$link"; fi
done
export LEAN_PATH="$fixture/lib"
lean -o "$fixture/lib/Lean4Terria/OriginalPlayerDeath.olean" Lean4Terria/OriginalPlayerDeath.lean
lean --run "$fixture/Replay.lean" "$fixture/matrix.json" "$fixture"/*-flight-break.json \
  "$fixture"/seed_81_gold-air64-short-anchor-flight.json
