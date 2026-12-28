import Lean.Data.Json
import Lean4Terria.OriginalManaHeat
open Lean Lean4Terria
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def f := Json.getObjValD
private def number (j : Json) := ((fromJson? j : Except String Float).toOption.getD 0).toFloat32
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
 unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def state (label : String) (s : OriginalManaHeat.State) (time : Int) (rng : UnifiedRandom) (j : Json) : IO Unit := do
 check (label++" heat/bonus/duration") (s.heat.toBits,s.latestBonus.toBits,s.latestDuration.toBits)
  ((n (f j "heat")).toUInt32,(n (f j "bonus")).toUInt32,(n (f j "duration")).toUInt32)
 check (label++" 396 timer") time (i (arr (f j "times"))[0]!)
 let random := f j "random"
 check (label++" RNG cursor") rng.state.2 (n (f random "index"))
 check (label++" RNG table") (rng.state.1.map Int32.toInt) ((arr (f random "table")).map i)

def main (args : List String) : IO Unit := do
 let [path] := args | throw (IO.userError "expected native trace")
 let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
 let mut frames := 0
 for trace in arr (f j "traces") do
  let name := (f trace "name").getStr?.toOption.getD ""
  let mut s : OriginalManaHeat.State := {
   heat := number (f trace "heat"),latestBonus := number (f trace "bonus"),latestDuration := number (f trace "duration") }
  let mut time : Int := 0
  let mut rng := UnifiedRandom.seed (i (f trace "seed"))
  state (name++" initial") s time rng (f trace "initial")
  for row in arr (f trace "rows") do
   let tag := s!"{name} tick {i (f row "tick") }"
   state (tag++" before") s time rng (f row "before")
   rng := s.visualsWithoutAllocation rng
   state (tag++" after visual") s time rng (f row "afterVisuals")
   if f trace "deathAt" != Json.null && i (f row "tick") ≥ i (f trace "deathAt") then
    s := s.updateEffects 0
    time := 0
   else
    s := s.updateEffects time
    time := max 0 (time-1)
   state (tag++" after effects") s time rng (f row "afterEffects")
   if f row "request" != Json.null then
    let request := arr (f row "request")
    let applied := s.apply (number request[0]!) (number request[1]!)
    s := applied.state
    if let some more := applied.buffTime then time := max time more
   state (tag++" after") s time rng (f row "after")
   frames := frames+1
 IO.println s!"PASS {frames} continuous original mana-heat updates, actual Player.Update CIL visual prefix, TryApplyManaHeat/ResetEffects/UpdateBuffs, full fields and RNG at four phases"
