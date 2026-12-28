#!/usr/bin/env bash
# Guide crafting (Crafting button, material slot, guide recipe list, focus, leaving) vs vanilla Terraria 1.4.5.8:
# build Lean4Terria.OriginalForestGuideCrafting privately and replay cases/crafting.txt.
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
run() { lean --run "$here/replay/GuideCrafting.lean" "$@" 2>&1 | grep -v "warning:\|^Hint\|^Note:\|linter\|^  \[apply\]\|^$\|^  _" ; return "${PIPESTATUS[0]}"; }
if [ "$mode" != "--mutant" ]; then
  run "$here/cases/crafting.txt" | tee "$here/results.txt"
  exit "${PIPESTATUS[0]}"
fi
: > "$here/negative-control.txt"
check() {   # label, args...: must report a difference
  local label="$1"; shift
  echo "== $label" >> "$here/negative-control.txt"
  set +e; "$@" >> "$here/negative-control.txt" 2>&1; local rc=$?; set -e
  [ $rc -ne 0 ] || { echo "negative control $label reported no difference" | tee -a "$here/negative-control.txt"; exit 1; }
}
for m in refocus-off scroll-sign nonmaterial-ok exit-early; do
  check "replay mutant $m" run --mutant "$m" "$here/cases/crafting.txt"
done
src="$repo/Lean4Terria/OriginalForestGuideCrafting.lean"
mutate() {   # name, sed expression
  local g="$1" expr="$2"
  local mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  sed "$expr" "$src" > "$mut/src/Lean4Terria/OriginalForestGuideCrafting.lean"
  if cmp -s "$src" "$mut/src/Lean4Terria/OriginalForestGuideCrafting.lean"; then echo "mutation $g did not apply"; exit 2; fi
  diff "$src" "$mut/src/Lean4Terria/OriginalForestGuideCrafting.lean" > "$mut/mutation.diff" || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestGuideCrafting.lean" "$mut/build" > /dev/null
  LEAN_PATH="$mut/build/lib:$lakepath" check "module mutant $g (mutant/$g/mutation.diff)" run "$here/cases/crafting.txt"
}
mutate no-overrides 's/def materialOverridesFalse : Array Nat := #\[71, 72, 73, 74, 544, 556, 557\]/def materialOverridesFalse : Array Nat := #[]/'
mutate split-cooldown 's/if m.right \&\& st.stackSplit ≤ 1 \&\& st.guideItem.isSome then/if m.right \&\& st.stackSplit ≤ 30 \&\& st.guideItem.isSome then/'
mutate favorite-swap 's/(item.any fun x => !x.favorite \&\& material x.item.toNat)/(item.any fun x => material x.item.toNat)/'
mutate itemspace-always 's/^def itemSpace (inv : Inventory) (s : Stack) : Bool := Id.run do$/def itemSpace (inv : Inventory) (s : Stack) : Bool := true || Id.run do/'
mutate refocus-no-clamp 's/  if focus ≥ st.numAvailable then focus := (st.numAvailable : Int) - 1/  if false then focus := (st.numAvailable : Int) - 1/'
mutate menu-kept-on-close 's/  let st := { st with chest := -1, inGuideCraftMenu := false, inReforgeMenu := false }/  let st := { st with chest := -1, inReforgeMenu := false }/'
mutate talk-exit-off 's/  if !(st.chest != -1 || st.npcShop || st.dialogue.talkNPC == -1) then (st, {}) else/  if !(st.chest != -1 || st.npcShop) then (st, {}) else/'
mutate hover-focused-craft 's/  if st.focusRecipe == (i : Int) \&\& st.guideItem.isNone then/  if st.focusRecipe == (i : Int) then/'
grep "^==\|^TOTAL\|reported no difference" "$here/negative-control.txt"
