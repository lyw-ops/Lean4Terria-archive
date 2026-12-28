import Lean.Data.Json
import Lean4Terria.OriginalForestGuideCrafting

open Lean Lean4Terria
open OriginalStorage (SplitClock)
open OriginalItems (Stack)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def nat (j : Json) : Nat := j.getNat?.toOption.getD 0
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""

private def stack (j : Json) : Option Stack :=
  let f := j.getObjValD
  if nat (f "type") == 0 || nat (f "count") == 0 then none else
  some {
    item := (nat (f "type")).toUInt16, count := nat (f "count")
    prefixId := (nat (f "prefix")).toUInt8, favorite := flag (f "favorite") }

private def clock (j : Json) : SplitClock :=
  let f := j.getObjValD
  { cooldown := nat (f "cooldown"), delay := nat (f "delay"), draws := nat (f "draws")
    accelerations := nat (f "accelerations"), extra := nat (f "extra") }

private structure State where
  clock : SplitClock
  guide : Option Stack
  mouse : Option Stack
  bag : Option Stack
  deriving BEq, Repr

private def readState (j : Json) : State :=
  let f := j.getObjValD
  ⟨clock (f "clock"), stack (f "guide"), stack (f "mouse"), stack (f "bag")⟩

private def sameItems (a b : State) : Bool :=
  a.guide == b.guide && a.mouse == b.mouse && a.bag == b.bag

private def counts (s : State) : Nat × Nat × Nat :=
  (s.guide.map (·.count) |>.getD 0, s.mouse.map (·.count) |>.getD 0, s.bag.map (·.count) |>.getD 0)

private def ui (state : State) (action : String) (left right bagEnabled : Bool) : State := Id.run do
  if action == "guide" then
    let crafting : OriginalForestGuideCrafting.State := {
      guideItem := state.guide, mouseItem := state.mouse
      stackSplit := state.clock.cooldown, stackDelay := state.clock.delay, stackExtra := state.clock.extra }
    let (next, _) := OriginalForestGuideCrafting.guideSlot (fun _ => true) { left, right } crafting
    return { state with
      guide := next.guideItem, mouse := next.mouseItem
      clock.cooldown := next.stackSplit }
  if action == "bag" && right && bagEnabled then
    if let some (clock, bag, mouse) := state.clock.take state.bag state.mouse then
      return { state with clock, bag, mouse }
  if action == "recipe" then return { state with clock.cooldown := 15 }
  return state

private def step (state : State) (row : Json) (afterUi bagEnabled : Bool) : State × State × State := Id.run do
  let f := row.getObjValD
  let held := flag (f "left") || flag (f "right")
  let state := { state with clock := state.clock.beginDraw }
  let entry := if afterUi then state else { state with clock := state.clock.endDraw held }
  let clicked := ui entry (str (f "action")) (flag (f "left")) (flag (f "right")) bagEnabled
  let finished := if afterUi then { clicked with clock := clicked.clock.endDraw held } else clicked
  return (entry, clicked, finished)

private def replay (traces : Array Json) (name : String) (afterUi bagEnabled exact : Bool) : IO Unit := do
  let mut frameCount := 0
  let mut clockDiffs := 0
  let mut itemDiffs := 0
  for trace in traces do
    let f := trace.getObjValD
    let label := str (f "name")
    let mut state := readState (f "initial")
    let mut firstItems := false
    for row in arr (f "rows") do
      let r := row.getObjValD
      let tick := nat (r "tick")
      let (entry, clicked, finished) := step state row afterUi bagEnabled
      for (stage, actual, expected) in #[
          ("entry", state, readState (r "before")), ("before UI", entry, readState (r "beforeUi")),
          ("after UI", clicked, readState (r "afterUi")), ("draw end", finished, readState (r "after"))] do
        if actual.clock != expected.clock then clockDiffs := clockDiffs + 1
        if !sameItems actual expected then itemDiffs := itemDiffs + 1
        if exact && actual != expected then
          throw (IO.userError s!"{name}, {label} frame {tick} {stage}: Lean {repr actual}, native {repr expected}")
      let expected := readState (r "after")
      if !firstItems && !sameItems finished expected then
        IO.println s!"DIFF {name}, {label} frame {tick}, action {str (r "action")}: Lean counts {repr (counts finished)}, native {repr (counts expected)}, Lean clock {repr finished.clock}, native {repr expected.clock}"
        firstItems := true
      state := finished
      frameCount := frameCount + 1
  IO.println s!"{name}: {frameCount} frames, {clockDiffs} clock-stage differences, {itemDiffs} item-stage differences"
  if !exact && clockDiffs == 0 && itemDiffs == 0 then
    throw (IO.userError s!"{name} did not expose the expected wiring regression")

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native.json")
  let data ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let traces := arr (data.getObjValD "traces")
  replay traces "native order with shared take" true true true
  replay traces "negative control: pre-UI decrement" false true false
  replay traces "negative control: backpack omitted" true false false
