#!/usr/bin/env bash
# Guide-path bunny (type 46) vs vanilla Terraria 1.4.5.8: build the Lean transcription privately and replay it.
#
#   replay.sh             build Lean4Terria.OriginalForestCritter into build/ and replay every cases/*.txt -> results.txt
#   replay.sh --capture   first re-run the vanilla capture (capture.sh: private Mono host over the read-only Steam install)
#   replay.sh --mutant    negative controls (dropped stream draw, desktop-style dust draws, desktop frame height);
#                         each must report differences                                                 -> negative-control.txt
#
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"
if [ "$mode" = "--capture" ]; then bash "$here/capture.sh"; mode=""; fi
bash "$here/build.sh" > /dev/null
cd "$repo"
export LEAN_PATH="$here/build/lib:$(lake env printenv LEAN_PATH)"
if [ "$mode" = "--mutant" ]; then
  : > "$here/negative-control.txt"
  for m in "--mutant drop-draw" "--mutant dust-draw" "--frame-height 40"; do
    echo "== $m" >> "$here/negative-control.txt"
    set +e
    # shellcheck disable=SC2086
    for c in bunny edge; do
      [ "$m" = "--mutant dust-draw" ] && [ $c = edge ] && continue      # no water in the arena
      echo "-- $c" >> "$here/negative-control.txt"
      chain=""; [ $c = edge ] && chain="--chain"
      lean --run "$here/replay/Bunny.lean" $m $chain "$here/cases/$c.txt" >> "$here/negative-control.txt"
      rc=$?
      [ $rc -ne 0 ] || { echo "negative control $m on $c reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
    done
    set -e
  done
  # danger-scan gates: a mutated copy of the module per gate, built privately; each must break its trace
  src="$repo/Lean4Terria/OriginalForestCritter.lean"
  for g in los distance both direction; do
    mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
    case $g in
      los) sed 's/    if !o.noTileCollide \&\& !canHit g me oc then continue/    if false then continue/' "$src" ;;
      distance) sed 's/    if !(dist < 200) then continue/    if false then continue/; s/    if dist ≥ 200 then continue/    if false then continue/' "$src" ;;
      both) sed 's/    if !(dist < 200) then continue/    if false then continue/; s/    if dist ≥ 200 then continue/    if false then continue/; s/    if !o.noTileCollide \&\& !canHit g me oc then continue/    if false then continue/' "$src" ;;
      direction) sed 's/let away : Int := if left == -1 then 1 else if right == -1 then -1 else if right < -left then 1 else -1/let away : Int := if left == -1 then -1 else if right == -1 then 1 else if right < -left then -1 else 1/' "$src" ;;
    esac > "$mut/src/Lean4Terria/OriginalForestCritter.lean"
    if cmp -s "$src" "$mut/src/Lean4Terria/OriginalForestCritter.lean"; then echo "mutation $g did not apply"; exit 2; fi
    diff "$src" "$mut/src/Lean4Terria/OriginalForestCritter.lean" > "$mut/mutation.diff" || true
    bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestCritter.lean" "$mut/build" > /dev/null
    case $g in los) cs="danger_wall";; distance) cs="danger_far";; both) cs="bunny-1090";; direction) cs="danger_clear danger_idle";; esac
    for c in $cs; do
      echo "== mutant $g (mutant/$g/mutation.diff)" >> "$here/negative-control.txt"; echo "-- $c" >> "$here/negative-control.txt"
      chain="--chain"; [ $c = bunny-1090 ] && chain=""
      set +e
      LEAN_PATH="$mut/build/lib:$(lake env printenv LEAN_PATH)" lean --run "$here/replay/Bunny.lean" $chain "$here/cases/$c.txt" >> "$here/negative-control.txt"
      rc=$?
      set -e
      [ $rc -ne 0 ] || { echo "mutant $g on $c reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
    done
  done
  grep "^==\|^--\|^TOTAL" "$here/negative-control.txt"
  exit 0
fi
{
  echo "== bunny.txt (Guide-path run: the stream at the bunny's turn is taken from the capture, the Old Man and the Guide draw first)"
  lean --run "$here/replay/Bunny.lean" "$here/cases/bunny.txt"
  echo "== edge.txt (arena: the bunny is the only NPC, so the stream is chained from the seeded table through the Lean updates)"
  lean --run "$here/replay/Bunny.lean" --chain "$here/cases/edge.txt"
  echo "== bunny-1090.txt (the same Guide run continued to frame 1090: a Green Slime in slot 3 from frame 534, the bird of frame 1069, the despawn)"
  lean --run "$here/replay/Bunny.lean" "$here/cases/bunny-1090.txt"
  for c in danger_clear danger_wall danger_far danger_idle; do
    echo "== $c.txt (arena, a fixed hostile Blue Slime in slot 1; stream chained through the Lean updates)"
    lean --run "$here/replay/Bunny.lean" --chain "$here/cases/$c.txt"
  done
  echo "== birds.txt (NPC.NewNPC states of the five birds of the Guide run, in spawn order, and the XNB frame sizes)"
  lean --run "$here/replay/Bunny.lean" "$here/cases/birds.txt"
} | tee "$here/results.txt"
