#!/usr/bin/env bash
# Guide crafting grid vs vanilla Terraria 1.4.5.8: build Lean4Terria.OriginalForestGuideCraftGridLayout privately and
# replay cases/grid.txt (every SpriteBatch.Draw of the captured frames) -> results.txt
#   replay.sh --mutant   negative controls (mutated module copies) -> negative-control.txt
# Nothing in the shared build, the Steam install or ~/Library/Application Support/Terraria is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
bash "$here/build.sh" > /dev/null
cd "$repo"
lakepath="$(lake env printenv LEAN_PATH)"
export LEAN_PATH="$here/build/lib:$lakepath"
run() { lean --run "$here/replay/GridLayout.lean" "$here/cases/grid.txt" "$here/cases/fonts" 2>&1; }
if [ "${1:-}" != "--mutant" ]; then
  set +e; run > "$here/results.txt"; rc=$?; set -e
  cat "$here/results.txt"; exit $rc
fi
: > "$here/negative-control.txt"
src="$repo/Lean4Terria/OriginalForestGuideCraftGridLayout.lean"
caught=0; total=0
mutate() {   # name, python replacement (old, new)
  local g="$1" old="$2" new="$3"
  local mut="$here/mutant/$g"; rm -rf "$mut"; mkdir -p "$mut/src/Lean4Terria"
  python3 -I - "$src" "$mut/src/Lean4Terria/OriginalForestGuideCraftGridLayout.lean" "$old" "$new" <<'PY'
import sys
s = open(sys.argv[1]).read(); old, new = sys.argv[3], sys.argv[4]
assert s.count(old) >= 1, "mutation did not apply: " + old
open(sys.argv[2], "w").write(s.replace(old, new))
PY
  diff "$src" "$mut/src/Lean4Terria/OriginalForestGuideCraftGridLayout.lean" > "$mut/mutation.diff" || true
  bash "$here/build.sh" "$mut/src/Lean4Terria/OriginalForestGuideCraftGridLayout.lean" "$mut/build" > /dev/null
  set +e; out="$(LEAN_PATH="$mut/build/lib:$lakepath" lean --run "$here/replay/GridLayout.lean" "$here/cases/grid.txt" "$here/cases/fonts" 2>&1)"; rc=$?; set -e
  total=$((total + 1)); if [ $rc -ne 0 ]; then caught=$((caught + 1)); fi
  { echo "== mutant $g (mutant/$g/mutation.diff): exit $rc, $(echo "$out" | tail -1)"; echo "$out" | grep -m1 "first difference" | cut -c1-300; } >> "$here/negative-control.txt"
}
mutate cell-45 '      let hx := sx + (k % per) * 44' '      let hx := sx + (k % per) * 45'
mutate no-row-culling '  let stop := min st.contents.size (visible + start.toNat + per.toNat)' '  let stop := st.contents.size'
mutate wheel-sign 'clampF (st.viewPosition - single inp.wheel)' 'clampF (st.viewPosition + single inp.wheel)'
mutate highlight-after-click '(if avail then white else disabledSlotColor) gridScale inventoryBack selectedHere)' '(if avail then white else disabledSlotColor) gridScale inventoryBack (st.selected == some e.index))'
mutate guide-ignores-grid-scale '  let guideScale := curScale * 1' '  let guideScale := inventoryScale * 1'
mutate no-click-lockout '    clickDisabledMs := max base.clickDisabledMs 200' '    clickDisabledMs := 0'
mutate craft-area-77 '  if st.gridHeightPx != -130 then
    st := { st with gridHeightPx := -130 }' '  if st.gridHeightPx != -77 then
    st := { st with gridHeightPx := -77 }'
mutate hint-white 'if st.shownWhite then white else ⟨128, 128, 128, 255⟩' 'if st.shownWhite then white else white'
mutate stack-offset-27 '        else (10, single (26 + cat.itemStack.lineSpacing), scale)' '        else (10, single (27 + cat.itemStack.lineSpacing), scale)'
mutate tab-not-clamped '  | .filters => return { height := ⟨40, 0⟩' '  | .filters => return { height := ⟨46, 0⟩'
# the search box, the scrollbar drag, the re-click, closing / reopening
mutate ticker-period-30 '    let fc := (st.tickerFrame + 1) % 40' '    let fc := (st.tickerFrame + 1) % 30'
mutate backspace-repeat-14 'backSpaceRate := 7, backSpaceCount := 15' 'backSpaceRate := 7, backSpaceCount := 14'
mutate trim-late 'truncI st.textBoxMinW > right &&' 'truncI st.textBoxMinW > right + 20 &&'
mutate text-cap-60 'if text.length > 50 then String.ofList (text.toList.take 50)' 'if text.length > 60 then String.ofList (text.toList.take 60)'
mutate search-case-sensitive 'then Char.ofNat (c.toNat - 32) else c' 'then c else c'
mutate search-no-mid-draw-reset '  return { st with searchString := text }.resetRecipes inp' '  return { st with searchString := text }'
mutate border-not-highlighted '(if st.writing then ourFavoriteColor else searchPanelColor)' '(if st.writing then searchPanelColor else searchPanelColor)'
mutate no-click-away '  if st.writing && inp.mouseLeft && !(st.hovering .searchButton' '  if false && st.writing && inp.mouseLeft && !(st.hovering .searchButton'
mutate drag-no-offset '      let v := single inp.mouseY - inner.y - st.dragYOffset' '      let v := single inp.mouseY - inner.y'
mutate handle-dim-while-dragging '(if st.dragging || hoverHandle then 1 else 0.85)' '(if hoverHandle then 1 else 0.85)'
mutate no-crafting-hide 'mouseInterface := true, craftingHide := true, hoverItem := some r.create' 'mouseInterface := true, hoverItem := some r.create'
mutate close-keeps-selection '  { st with visible := false, selected := none, writing := false,' '  { st with visible := false, writing := false,'
mutate reopen-fresh '    | some p => p' '    | some _ => { titleH := 16, textBoxMinH := 16 * 0.8 + textBoxPad + textBoxPad }'
echo "mutants caught: $caught / $total" >> "$here/negative-control.txt"
cat "$here/negative-control.txt"
[ $caught -eq $total ]
