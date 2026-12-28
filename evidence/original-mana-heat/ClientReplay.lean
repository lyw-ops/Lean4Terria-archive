import Lean.Data.Json
import Lean4Terria.OriginalManaHeat
open Lean Lean4Terria
open OriginalManaHeat
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def str (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def number (j : Json) := ((fromJson? j : Except String Float).toOption.getD 0).toFloat32
private def v (j : Json) : OriginalCollision.Vector :=
 let a := arr j
 ⟨Float32.ofBits (n a[0]!).toUInt32,Float32.ofBits (n a[1]!).toUInt32⟩
private def bits (v : OriginalCollision.Vector) := (v.x.toBits,v.y.toBits)
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
 unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, original {repr b}")
private def state (label : String) (s : State) (time : Int) (rng : UnifiedRandom) (j : Json) : IO Unit := do
 check (label++" heat/bonus/duration") (s.heat.toBits,s.latestBonus.toBits,s.latestDuration.toBits)
  ((n (f j "heat")).toUInt32,(n (f j "bonus")).toUInt32,(n (f j "duration")).toUInt32)
 check (label++" 396 timer") time (i (arr (f j "times"))[0]!)
 let random := f j "random"
 check (label++" RNG cursor") rng.state.2 (n (f random "index"))
 check (label++" RNG table") (rng.state.1.map Int32.toInt) ((arr (f random "table")).map i)
private def particles (label : String) (actual : Array Particle) (json : Json) : IO Unit := do
 let actual := actual.filter (·.active) |>.qsort (·.slot < ·.slot)
 let expected := arr json
 check (label++" active count") actual.size expected.size
 for ix in [:actual.size] do
  let some p := actual[ix]? | throw (IO.userError "missing actual particle")
  let j := expected[ix]!
  let tag := label++s!" slot {p.slot}"
  check (tag++" slot/type") (p.slot,267) (n (f j "slot"),n (f j "type"))
  check (tag++" position/velocity") (bits p.position,bits p.velocity) (bits (v (f j "position")),bits (v (f j "velocity")))
  check (tag++" frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((arr (f j "frame")).map i)
  check (tag++" floats") (p.scale.toBits,p.fadeIn.toBits,p.rotation.toBits)
   ((n (f j "scale")).toUInt32,(n (f j "fadeIn")).toUInt32,(n (f j "rotation")).toUInt32)
  check (tag++" color/alpha") (p.color.packed,p.alpha) ((n (f j "color")).toUInt32,i (f j "alpha"))
  check (tag++" flags") (p.active,p.noGravity,p.noLight,p.noLightEmittance,p.firstFrame,p.customPlayer,false)
   (b (f j "active"),b (f j "noGravity"),b (f j "noLight"),b (f j "noLightEmittance"),b (f j "firstFrame"),b (f j "customPlayer"),b (f j "shader"))

def main (args : List String) : IO Unit := do
 let [path] := args | throw (IO.userError "expected native trace")
 let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
 let mut frames := 0
 let mut observations := 0
 for trace in arr (f j "clients") do
  let name := str (f trace "name")
  let initial := arr (f trace "position")
  let mut position : OriginalCollision.Vector := ⟨number initial[0]!,number initial[1]!⟩
  let mut s : State := {}
  let mut time : Int := 0
  let mut rng := UnifiedRandom.seed (i (f trace "seed"))
  let mut ps : Array Particle := #[]
  let mut density := number (f trace "density")
  let view : OriginalForestGuideArrow.Viewport := ⟨⟨0,0⟩,1120,704⟩
  let baseOccupied := (Array.range 6000).map fun slot =>
   str (f trace "occupied") == "full" || (str (f trace "occupied") == "last" && slot != 5999) ||
    (str (f trace "occupied") == "first" && slot != 0)
  state (name++" initial") s time rng (f trace "initial")
  for row in arr (f trace "rows") do
   let tag := s!"{name} tick {i (f row "tick") }"
   state (tag++" before") s time rng (f row "before")
   particles (tag++" before") ps (f row "particlesBefore")
   let pool : OriginalForestGuideArrow.DustPool := {
    viewport := some view,enabled := true,density
    occupied := ps.foldl (fun a p => if p.active then a.set! p.slot true else a) baseOccupied }
   let result := s.visuals rng pool position 20 42
   rng := result.random
   density := result.pool.density
   ps := ps.filter (·.active) ++ result.particles
   state (tag++" after visual") s time rng (f row "afterVisuals")
   particles (tag++" after visual") ps (f row "particlesAfterVisuals")
   s := s.updateEffects time
   time := max 0 (time-1)
   if f row "request" != Json.null then
    let request := arr (f row "request")
    let applied := s.apply (number request[0]!) (number request[1]!)
    s := applied.state
    if let some more := applied.buffTime then time := max time more
   let delta := v (f row "movement")
   position := position+delta
   if b (f trace "updates") then
    let steps := (ps.qsort (·.slot < ·.slot)).map fun p => p.advance delta view density
    if f row "lights" != Json.null then
     let actual := steps.map fun step =>
      let (pos,(r,g,b)) := step.emittedLight
      (OriginalCollision.tileIndex pos.x,OriginalCollision.tileIndex pos.y,#[r.toBits,g.toBits,b.toBits])
     let expected := (arr (f row "lights")).map fun light =>
      (i (f light "x"),i (f light "y"),(arr (f light "rgb")).map fun j => (n j).toUInt32)
     check (tag++" Lighting.AddLight requests") actual expected
    ps := steps.map (·.particle)
    density := 0
   state (tag++" after dust") s time rng (f row "after")
   particles (tag++" after dust") ps (f row "particlesAfterDust")
   check (tag++" density") density.toBits (n (f row "density")).toUInt32
   observations := observations+(ps.filter (·.active)).size
   frames := frames+1
  IO.println s!"PASS {name}: {(arr (f trace "rows")).size} continuous client phases"
 IO.println s!"PASS {frames} native client phases, {observations} active particle observations, actual creation/CloneDust/UpdateDust and full RNG"
