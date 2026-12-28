#!/usr/bin/env bash
# Guide / Old Man chat panel layout vs vanilla Terraria 1.4.5.8: build Lean4Terria.OriginalForestChatLayout privately and
# replay cases/chat.txt (every SpriteBatch.Draw of 749 real draws) and cases/measure.txt (MeasureString / CreateWrappedText).
#   replay.sh            -> results.txt
#   replay.sh --mutant   negative controls (mutated module copies, one replay-side mutant) -> negative-control.txt
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
mode="${1:-}"
bash "$here/build.sh" > /dev/null
cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
export LEAN_PATH="$here/build/lib:$lakepath"
run() { lean --run "$here/replay/ChatLayout.lean" "$@" 2>&1 | grep -v "warning:\|^Hint\|^Note:\|linter\|^  \[apply\]\|^$\|^  _" ; return "${PIPESTATUS[0]}"; }
both() { local rc=0; run "$@" "$here/cases/chat.txt" || rc=1; run --measure "$here/cases/measure.txt" || rc=1; return $rc; }
if [ "$mode" != "--mutant" ]; then
  { echo "== cases/chat.txt"; run "$here/cases/chat.txt"; a=$?; echo "== cases/measure.txt"; run --measure "$here/cases/measure.txt"; b=$?; } | tee "$here/results.txt"
  exit "$(( ${PIPESTATUS[0]} ))"
fi
: > "$here/negative-control.txt"
check() {   # label, args...: must report a difference
  local label="$1"; shift
  echo "== $label" >> "$here/negative-control.txt"
  set +e; "$@" >> "$here/negative-control.txt" 2>&1; local rc=$?; set -e
  [ $rc -ne 0 ] || { echo "negative control $label reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
}
check "replay mutant no-uiscale (UIScale ignored)" run --mutant no-uiscale "$here/cases/chat.txt"
src="$repo/Lean4Terria/OriginalForestChatLayout.lean"
mutate() {   # name, sed expression
  local g="$1" expr="$2"
  local mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  sed "$expr" "$src" > "$mut/src/Lean4Terria/OriginalForestChatLayout.lean"
  if cmp -s "$src" "$mut/src/Lean4Terria/OriginalForestChatLayout.lean"; then echo "mutation $g did not apply"; exit 2; fi
  diff "$src" "$mut/src/Lean4Terria/OriginalForestChatLayout.lean" > "$mut/mutation.diff" || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestChatLayout.lean" "$mut/build" > /dev/null
  LEAN_PATH="$mut/build/lib:$lakepath" check "module mutant $g (mutant/$g/mutation.diff)" both
}
mutate wrap-470 's/  let lines ← wordwrap mouseText input.text 460 10/  let lines ← wordwrap mouseText input.text 470 10/'
mutate hover-scale-1.1 's/    let scale : Float32 := if over then 1.2 else base/    let scale : Float32 := if over then 1.1 else base/'
mutate shadow-spread-3 's/    (spread : Float32 := 2)/    (spread : Float32 := 3)/'
mutate portrait-x-61 's/  let mut x := topLeftX + single (-56 - 6)/  let mut x := topLeftX + single (-56 - 5)/'
mutate bounce-0.3 's/    y := y + single (-56) \* 0.25 \* (1 - e)/    y := y + single (-56) * 0.3 * (1 - e)/'
mutate no-first-kern-clamp 's/      let kx := if first then fmax g.kx 0 else g.kx/      let kx := g.kx/'
mutate button-gap-31 's/    box := { box with x := box.x + (box.w + 30) }/    box := { box with x := box.x + (box.w + 31) }/'
mutate icon-pulse-0.4 's/ \* 0.5 + 0.5$/ * 0.4 + 0.5/'
mutate hard-break-no-hyphen "s/      b := { b with working := b.working.push '-' }/      b := { b with working := b.working }/"
mutate keep-overflowing-space 's/  if white then return b$/  if white \&\& false then return b/'
mutate click-without-release 's/      if input.mouseLeft \&\& release then/      if input.mouseLeft then/'
grep "^==\|^TOTAL\|identical$\|reported no difference" "$here/negative-control.txt" | grep -v " 0 / 0" | grep "^==\|TOTAL\|MeasureString\|CreateWrapped\|reported"
