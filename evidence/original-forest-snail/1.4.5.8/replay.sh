#!/usr/bin/env bash
# Snail (type 359) vs vanilla Terraria 1.4.5.8: build Lean4Terria.OriginalForestSnail privately and replay.
#   replay.sh            build into build/ and replay cases/natural.txt, box.txt, drop.txt -> results.txt
#   replay.sh --mutant   negative controls (dropped draw, desktop frame height, mutated module copies) -> negative-control.txt
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"
bash "$here/build.sh" > /dev/null
cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
export LEAN_PATH="$here/build/lib:$lakepath"
run() { lean --run "$here/replay/Snail.lean" "$@"; }
if [ "$mode" != "--mutant" ]; then
  {
    echo "== natural.txt (seed-42 Guide run, slot 11, born frame 3832; the stream at its turn comes from the capture)"
    run "$here/cases/natural.txt"
    echo "== box.txt (arena: closed 3 x 2 room, floor -> wall -> ceiling -> wall; stream chained through Lean)"
    run --chain "$here/cases/box.txt"
    echo "== drop.txt (arena: drop from 10 tiles, landing, slope tile; stream chained through Lean)"
    run --chain "$here/cases/drop.txt"
  } | tee "$here/results.txt"
  exit 0
fi
: > "$here/negative-control.txt"
check() {   # label, args...: must report a difference
  local label="$1"; shift
  echo "== $label" >> "$here/negative-control.txt"
  set +e; "$@" >> "$here/negative-control.txt"; local rc=$?; set -e
  [ $rc -ne 0 ] || { echo "negative control $label reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
}
check "drop-draw natural" run --mutant drop-draw "$here/cases/natural.txt"
check "drop-draw-all natural" run --mutant drop-draw-all "$here/cases/natural.txt"
check "drop-draw box" run --chain --mutant drop-draw "$here/cases/box.txt"
check "desktop frame height natural" run --desktop "$here/cases/natural.txt"
src="$repo/Lean4Terria/OriginalForestSnail.lean"
mutate() {   # name, sed expression, case args...
  local g="$1" expr="$2"; shift 2
  local mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  sed "$expr" "$src" > "$mut/src/Lean4Terria/OriginalForestSnail.lean"
  if cmp -s "$src" "$mut/src/Lean4Terria/OriginalForestSnail.lean"; then echo "mutation $g did not apply"; exit 2; fi
  diff "$src" "$mut/src/Lean4Terria/OriginalForestSnail.lean" > "$mut/mutation.diff" || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestSnail.lean" "$mut/build" > /dev/null
  LEAN_PATH="$mut/build/lib:$lakepath" check "mutant $g (mutant/$g/mutation.diff)" lean --run "$here/replay/Snail.lean" "$@"
}
mutate rotation-step 's/    let step : Float32 := 0.1/    let step : Float32 := 0.2/' --chain "$here/cases/box.txt"
mutate resize 's/single (n.width.tdiv 2) - single w - 2, width := w/single (n.width.tdiv 2) - single w, width := w/' "$here/cases/natural.txt"
mutate slope-drop 's/    n := { n with ai2 := 2, directionY := 1, rotation := 0 }/    n := { n with directionY := 1, rotation := 0 }/' --chain "$here/cases/drop.txt"
mutate fall-frames 's/    if n.frameCounter < 6 then n := { n with frameY := frameHeight \* 4 }/    if n.frameCounter < 7 then n := { n with frameY := frameHeight * 4 }/' --chain "$here/cases/drop.txt"
grep "^==\|^TOTAL" "$here/negative-control.txt"
