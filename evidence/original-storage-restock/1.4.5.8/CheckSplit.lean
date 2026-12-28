import Lean.Data.Json
import Lean4Terria.OriginalStorage

open Lean Lean4Terria
open OriginalStorage (SplitClock)
open OriginalItems (Stack)

private def getNat (data : Json) (key : String) : Nat :=
  (data.getObjValD key).getNat?.toOption.getD 0

private def getBool (data : Json) (key : String) : Bool :=
  (data.getObjValD key).getBool?.toOption.getD false

def main (args : List String) : IO Unit := do
  let fixture ← IO.ofExcept (Json.parse (← IO.FS.readFile ⟨args[0]!⟩))
  let mut total := 0
  for (name, scenario) in (← IO.ofExcept fixture.getObj?).toList do
    let start ← IO.ofExcept (scenario.getObjValD "cursor").getArr?
    let kind ← IO.ofExcept start[0]!.getNat?
    let quantity ← IO.ofExcept start[1]!.getNat?
    let mut clock : SplitClock := {}
    let mut slot : Option Stack := some ⟨8,getNat scenario "source",0,getBool scenario "sourceFavorite"⟩
    let mut mouse : Option Stack := if kind == 0 then none
      else some ⟨kind.toUInt16,quantity,0,getBool scenario "cursorFavorite"⟩
    let frames ← IO.ofExcept (scenario.getObjValD "frames").getArr?
    for (frame, index) in frames.zipIdx do
      let held := getBool frame "held"
      clock := clock.beginDraw
      if held && getBool frame "over" then
        if let some (nextClock, nextSlot, nextMouse) := clock.take slot mouse then
          clock := nextClock
          slot := nextSlot
          mouse := nextMouse
      let expected ← IO.ofExcept (frame.getObjValD "mouse").getArr?
      let mouseTuple := (mouse.map fun stack => (stack.item.toNat,stack.count,stack.prefixId.toNat)).getD (0,0,0)
      let values ← IO.ofExcept (expected.mapM Json.getNat?)
      let #[expectedItem,expectedCount,expectedPrefix] := values | throw (IO.userError "Invalid mouse fixture")
      if clock.cooldown != getNat frame "clock" || (slot.map (·.count)).getD 0 != getNat frame "slot" ||
          slot.any (·.favorite) != getBool frame "slotFavorite" ||
          mouse.any (·.favorite) != getBool frame "mouseFavorite" ||
          mouseTuple != (expectedItem,expectedCount,expectedPrefix) then
        throw (IO.userError s!"{name} frame {index}: {repr (clock,slot,mouse)}")
      clock := clock.endDraw held
    total := total + frames.size
    IO.println s!"{name}: {frames.size}/{frames.size} frames"
  IO.println s!"{total}/{total} frames match native RightClick under the transcribed Main.DoDraw clock."
