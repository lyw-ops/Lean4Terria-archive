import Lean.Data.Json
import Lean4Terria.OriginalSelectedItemState
import Lean4Terria.OriginalCandleBuffs
import Lean4Terria.UnifiedRandom
open Lean Lean4Terria OriginalSelectedItemState
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")
private def optionalSlot (value : Json) : Option Nat := if i value < 0 then none else some (n value)
private def state (j : Json) : State := {
  selected := n (f j "selected"),hotbar := n (f j "hotbar")
  buffered := optionalSlot (f j "buffered"),overridden := optionalSlot (f j "overridden") }
private def context (j : Json) : Context := {
  itemAnimation := i (f j "itemAnimation"),itemTime := i (f j "itemTime"),itemTimeMax := i (f j "itemTimeMax")
  reuseDelay := i (f j "reuseDelay"),channel := b (f j "channel"),pendingItemReuse := b (f j "pendingItemReuse")
  controlUseItem := b (f j "controlUseItem"),releaseUseItem := b (f j "releaseUseItem"),blockMouse := b (f j "blockMouse")
  lastItemUseAttemptSuccess := b (f j "lastItemUseAttemptSuccess"),afkCounter := i (f j "afkCounter")
  afkCounterForKiting := i (f j "afkCounterForKiting") }
private def snapshot (label : String) (value : State) (ctx : Option Context) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (label++" four selection fields") value (state (f j "selection"))
  check (label++" getters") (value.selected,value.hotbar,value.hasOverride,value.hasBuffered,value.lastNonOverridden)
    (n (f j "selected"),n (f j "hotbar"),b (f j "hasOverride"),b (f j "hasBuffered"),i (f j "lastNonOverridden"))
  if let some ctx := ctx then
    check (label++" timer/control/AFK side effects") ctx (context (f j "context"))
    check (label++" using/time getters") (ctx.usingOrReusingItem,ctx.itemTime == 0)
      (b (f j "usingOrReusing"),b (f j "itemTimeZero"))
  let random := f j "random"
  check (label++" random cursor") rng.state.2 (n (f random "index"))
  check (label++" complete random table") (rng.state.1.map Int32.toInt) ((arr (f random "table")).map i)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected original selected-item trace")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut frames := 0
  for trace in arr (f j "traces") do
    let name := s (f trace "name")
    let mut value : State := {}
    let rng := UnifiedRandom.seed (i (f trace "seed"))
    let mut types := Array.replicate 59 0
    let ids := arr (f trace "inventoryIds")
    for index in [:ids.size] do types := types.set! index (n ids[index]!)
    snapshot (name++" initial") value none rng (f trace "initial")
    for row in arr (f trace "rows") do
      let cmd := f row "command"
      let cursor := n (f cmd "Cursor")
      types := types.set! 58 cursor
      let deleted := i (f cmd "DeleteSlot")
      if deleted ≥ 0 then types := types.set! deleted.toNat 0
      let air := (types.map (· == 0)).set! 58 (cursor == 0 || i (f cmd "CursorStack") ≤ 0)
      let ctx : Context := {
        itemAnimation := i (f cmd "Animation"),itemTime := i (f cmd "Time"),itemTimeMax := 19
        reuseDelay := i (f cmd "Reuse"),channel := b (f cmd "Channel"),pendingItemReuse := b (f cmd "Pending")
        controlUseItem := b (f cmd "Use"),releaseUseItem := b (f cmd "Release"),blockMouse := b (f cmd "Block")
        afkCounter := 137,afkCounterForKiting := 251 }
      let input : Input := {context := ctx,inventoryAir := air,mouseAir := air[58]!,localPlayer := b (f cmd "Local")}
      let requested := optionalSlot (f cmd "Request")
      let before := value
      let tag := s!"{name}/{n (f row "tick") }"
      snapshot (tag++" entry") value (some ctx) rng (f row "before")
      let selected ← IO.ofExcept (if let some requested := requested then select value input requested else pure {state := value,context := ctx})
      snapshot (tag++" Select") selected.state (some selected.context) rng (f row "afterSelect")
      let updated ← IO.ofExcept (update selected.state {input with context := selected.context})
      snapshot (tag++" Update") updated.state (some updated.context) rng (f row "after")
      let combined ← IO.ofExcept (frame before input requested)
      check (tag++" frame wrapper") combined {updated with menuTick := selected.menuTick}
      let sounds := arr (f row "sounds")
      check (tag++" actual menu sound calls") sounds.size (if selected.menuTick then 1 else 0)
      for sound in sounds do
        check (tag++" menu sound arguments") (i (f sound "type"),i (f sound "x"),i (f sound "y"),i (f sound "style"),n (f sound "volume"),n (f sound "pitch"))
          (12,-1,-1,1,1065353216,0)
      value := updated.state
      check (tag++" effective held slot type/Air") (types[value.selected]!,air[value.selected]!)
        (n (f row "heldType"),b (f row "heldAir"))
      let zones := ({} : OriginalCandleBuffs.Zones).withHeld types[value.selected]!
      let z := f row "zones"
      check (tag++" actual AddPlayerEffects uses selected inventory") zones
        (OriginalCandleBuffs.Zones.mk (b (f z "water")) (b (f z "peace")) (b (f z "shadow")))
      frames := frames+1
  for row in arr (f j "mouseCases") do
    check "actual TriggersSet mouse release/block/UI gate"
      (mouseControls (b (f row "blocked")) (b (f row "left")) (b (f row "ui")))
      (b (f row "afterBlock"),b (f row "afterUse"))
  IO.println s!"PASS {(arr (f j "traces")).size} scenarios / {frames} continuous Select+Update frames, four state fields/getters/control/timer/AFK/sound effects, real AddPlayerEffects and full RNG; {(arr (f j "mouseCases")).size} actual TriggersSet mouse gates"
