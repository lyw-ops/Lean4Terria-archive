#!/usr/bin/env bash
# Forest natural spawn (Green Slime) vs vanilla Terraria 1.4.5.8: build the Lean module privately and replay the captures.
#
#   replay.sh             build Lean4Terria.OriginalForestSpawn into build/ and replay cases/*.txt      -> results.txt, samples.txt
#   replay.sh --mutant    negative control: the same replay with a copy whose FindSpawnTile ignores the safe rectangle;
#                         it must report differences                                                     -> negative-control.txt
#   replay.sh --capture   first re-run the vanilla capture and the CIL-interpreter evidence (capture.sh)
#
# Read-only: the shared build, the Steam install and ~/Library/Application Support/Terraria.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"
if [ "$mode" = "--capture" ]; then bash "$here/capture.sh"; mode=""; fi
cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
if [ "$mode" = "--mutant" ]; then
  mut="$here/mutant"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  # the one change: a pick inside the safe rectangle is no longer refused
  sed 's/    if a.safe.contains x y then/    if false \&\& a.safe.contains x y then/' Lean4Terria/OriginalForestSpawn.lean > "$mut/src/Lean4Terria/OriginalForestSpawn.lean"
  diff Lean4Terria/OriginalForestSpawn.lean "$mut/src/Lean4Terria/OriginalForestSpawn.lean" > "$mut/mutation.diff" && { echo "mutation did not apply"; exit 2; } || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestSpawn.lean" "$mut/build" > /dev/null
  set +e
  LEAN_PATH="$mut/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" $(ls "$here"/cases/*.txt | grep -v '\.frames\.txt$') > "$mut/out.txt"
  set -e
  { grep -c "DIFFERENT" "$mut/out.txt" | sed 's/^/attempts reported DIFFERENT: /'; grep "DIFFERENT" "$mut/out.txt" | head -5; tail -n1 "$mut/out.txt";
    echo "# mutation:"; sed 's/^/# /' "$mut/mutation.diff"; } > "$here/negative-control.txt"
  cat "$here/negative-control.txt"
  if grep -q "different 0," "$here/negative-control.txt"; then echo "NEGATIVE CONTROL FAILED: the broken copy was not detected"; exit 1; fi
  echo "negative control ok: the broken copy is rejected"
  exit 0
fi
bash "$here/build.sh"
LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" $(ls "$here"/cases/*.txt | grep -v '\.frames\.txt$') | tee "$here/results.txt"
# continuous full-world runs: the stream carried across 6000 frames per run
set +e
LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Continuous.lean" "$here"/cases/*.frames.txt > "$here/continuous.txt"
set -e
grep -v '^event ' "$here/continuous.txt" | sed "s|$here/||g"
grep '^event ' "$here/continuous.txt" | sed "s|$here/cases/||g" > "$here/continuous-events.txt"
{ for s in 1796 4204 3758 2554 1; do LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" --show "$s" "$here/cases/spawnpoint.txt" | grep -E '^(---|    )'; done
  for s in 6612 146; do LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" --show "$s" "$here/cases/nearby_1.txt" | grep -E '^(---|    )'; done
  LEAN_PATH="$here/build/lib:$lakepath" lean --run "$here/replay/Replay.lean" --show 146 "$here/cases/nearby_5.txt" | grep -E '^(---|    )'; } > "$here/samples.txt"
(cd "$here" && shasum -a 256 cases/*.txt results.txt samples.txt continuous.txt continuous-events.txt $(ls negative-control.txt 2>/dev/null) REPORT.md ../../../Lean4Terria/OriginalForestSpawn.lean replay/Replay.lean replay/Continuous.lean build.sh replay.sh capture.sh disasm.sh probe/tolean.py > SHA256SUMS)
grep -q "different 0," "$here/results.txt"
! grep -q "^cases/.*different [1-9]" <(grep -v '^event ' "$here/continuous.txt" | sed "s|$here/||g")
