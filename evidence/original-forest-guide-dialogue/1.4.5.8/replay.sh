#!/usr/bin/env bash
# Guide right-click / Help / close vs vanilla Terraria 1.4.5.8: build Lean4Terria.OriginalForestGuideDialogue privately
# and replay cases/guide.txt.
#   replay.sh            build into build/ and replay -> results.txt
#   replay.sh --mutant   negative controls (replay-side mutants and mutated module copies) -> negative-control.txt
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"
bash "$here/build.sh" > /dev/null
cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
export LEAN_PATH="$here/build/lib:$lakepath"
run() { lean --run "$here/replay/GuideDialogue.lean" "$@"; }
if [ "$mode" != "--mutant" ]; then
  run "$here/cases/guide.txt" | tee "$here/results.txt"
  exit "${PIPESTATUS[0]}"
fi
: > "$here/negative-control.txt"
check() {   # label, args...: must report a difference
  local label="$1"; shift
  echo "== $label" >> "$here/negative-control.txt"
  set +e; "$@" >> "$here/negative-control.txt" 2>&1; local rc=$?; set -e
  [ $rc -ne 0 ] || { echo "negative control $label reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
}
for m in frame-w chat-draw chat-phase help-bartender no-drop; do
  check "replay mutant $m" run --mutant "$m" "$here/cases/guide.txt"
done
src="$repo/Lean4Terria/OriginalForestGuideDialogue.lean"
mutate() {   # name, sed expression
  local g="$1" expr="$2"
  local mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  sed "$expr" "$src" > "$mut/src/Lean4Terria/OriginalForestGuideDialogue.lean"
  if cmp -s "$src" "$mut/src/Lean4Terria/OriginalForestGuideDialogue.lean"; then echo "mutation $g did not apply"; exit 2; fi
  diff "$src" "$mut/src/Lean4Terria/OriginalForestGuideDialogue.lean" > "$mut/mutation.diff" || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestGuideDialogue.lean" "$mut/build" > /dev/null
  LEAN_PATH="$mut/build/lib:$lakepath" check "module mutant $g (mutant/$g/mutation.diff)" lean --run "$here/replay/GuideDialogue.lean" "$here/cases/guide.txt"
}
mutate reach-right-edge-wider 's/x1 \* 16 + 15 - x0 \* 16/x1 * 16 + 16 - x0 * 16/'
mutate reach-top-tile 's/let y0 := trunc (p.y \/ 16) - ry/let y0 := trunc (p.y \/ 16) - ry + 1/'
mutate help-town-gate 's/(!f.has 17 \&\& !f.has 18 \&\& h == 55/(!f.has 18 \&\& h == 55/'
mutate chat-order 's/return (.legacy (174 + r), g.)/return (.legacy (176 - r), g'"'"')/'
mutate help-wrap-early 's/if h > 1200 then h := 0/if h > 1150 then h := 0/'
grep "^==\|^TOTAL\|reported no difference" "$here/negative-control.txt"
