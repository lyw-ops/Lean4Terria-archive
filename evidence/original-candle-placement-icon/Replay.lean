import Lean.Data.Json
import Lean4Terria.OriginalCandlePlacement
open Lean Lean4Terria OriginalCandlePlacement
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected private native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let rows := a (f data "rows")
  let mut writes := 0
  let mut fullItemChecks := 0
  for index in [:rows.size] do
    let row := rows[index]!
    let input := f row "input"
    let before := f row "before"
    let after := f row "after"
    let whole := s (f input "method") == "ItemCheck"
    let cced := b (f input "cced")
    let owner := !whole || (b (f input "local") && !cced &&
      !b (f input "justDropped") && b (f input "allowed"))
    -- Independent declaration: ItemCheck decrements animation before TurnToAir.
    -- The only empty input cases are not held, and no prefix/use-speed buffs apply.
    let item := if whole && !cced && n (f input "stack") == 0 &&
        n (f input "animation") ≤ 1 then 0 else n (f input "item")
    let point := a (f input "cell")
    let bodyBits := a (f input "bodyBits")
    let body : OriginalPlayerCollision.Body := {
      position := ⟨Float32.ofBits (n bodyBits[0]!).toUInt32, Float32.ofBits (n bodyBits[1]!).toUInt32⟩
      velocity := ⟨0,0⟩, width := 20, height := 42 }
    let desired := !b (f input "locked") ||
      (b (f input "smartShowing") && b (f input "smartMatch"))
    let request := enableCursorIcon {
      body, item := item.toUInt16
      target := some ⟨n point[0]!,n point[1]!⟩
      ownerCodeReached := owner, noBuilding := b (f input "noBuilding"), tileTargetDesired := desired }
    let label := s!"case{index} {s (f input "note") }"
    check (label++" selected type after TurnToAir/consumption") item (n (f after "item"))
    check (label++" TileTargetDesired") desired (b (f before "desired"))
    check (label++" raw write request") request
      (i (f (f after "counts") "PlacementIconWrite") > i (f (f before "counts") "PlacementIconWrite"))
    check (label++" preserve Enabled unless writing true") (b (f input "enabled") || request)
      (b (f after "cursorItemIconEnabled"))
    check (label++" ID/Text/Push/Reversed untouched")
      (i (f input "iconID"),s (f input "text"),i (f input "push"),b (f input "reversed"))
      (i (f after "cursorItemIconID"),s (f after "text"),i (f after "cursorItemIconPush"),b (f after "cursorItemIconReversed"))
    -- The full ItemCheck also executes held-light and animation effects; their
    -- random draws are outside this adapter. Isolated PlaceThing_Tiles must draw none.
    if !whole then
      check (label++" full placement RNG table unchanged") ((a (f (f before "random") "table")).map i) ((a (f (f after "random") "table")).map i)
      check (label++" placement RNG index unchanged") (i (f (f before "random") "index")) (i (f (f after "random") "index"))
    if whole then
      fullItemChecks := fullItemChecks + 1
      check (label++" OwnerOnly caller gate") (if owner then (1 : Int) else 0)
        (i (f (f after "counts") "OwnerOnly") - i (f (f before "counts") "OwnerOnly"))
    if request then writes := writes + 1
  IO.println s!"PASS {rows.size} declared calls: {fullItemChecks} full ItemCheck, {rows.size-fullItemChecks} full PlaceThing_Tiles; {writes} icon writes; ID/Text/Push/Reversed; full RNG unchanged on isolated placement calls"
