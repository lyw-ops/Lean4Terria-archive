import Lean.Data.Json
import Lean4Terria.OriginalHeldItemLight
open Lean Lean4Terria OriginalCollision OriginalForestGuideArrow
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")
private def rng (label : String) (r : UnifiedRandom) (j : Json) : IO Unit := do
  check (label++" cursor") r.state.2 (n (f j "index"))
  check (label++" complete table") (r.state.1.map Int32.toInt) ((arr (f j "table")).map i)
private def particle (label : String) (p : DustParticle) (j : Json) : IO Unit := do
  check (label++" slot/type/alpha/gravity") (p.slot,p.request.typeId,p.request.alpha,p.noGravity)
    (n (f j "slot"),n (f j "type"),i (f j "alpha"),b (f j "noGravity"))
  check (label++" position") #[p.position.x.toBits,p.position.y.toBits]
    ((arr (f j "position")).map fun x => (n x).toUInt32)
  check (label++" velocity") #[p.velocity.x.toBits,p.velocity.y.toBits]
    ((arr (f j "velocity")).map fun x => (n x).toUInt32)
  check (label++" scale/rotation") (p.scale.toBits,p.rotation.toBits)
    ((n (f j "scale")).toUInt32,(n (f j "rotation")).toUInt32)
  check (label++" atlas frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((arr (f j "frame")).map i)
  check (label++" active/noLight") (true,false) (b (f j "active"),b (f j "noLight"))
structure Attempt where
  before : UnifiedRandom
  after : UnifiedRandom
  particle : Option DustParticle
structure Creation where
  random : UnifiedRandom
  pool : DustPool
  attempts : Array Attempt := #[]
  particles : Array DustParticle := #[]
/-- Reference contract for the original KillTile's effect prefix, not a world
removal implementation. Original KillTile itself makes 3 failed-hit / 10 break
MakeTileDust calls before its effectOnly return. -/
def create (candle : Nat) (fail : Bool) (pool : DustPool) (random : UnifiedRandom) : Creation := Id.run do
  let typeId := if candle == 372 then 242 else 29
  let request : DustRequest := {position := ⟨800,1600⟩,width := 16,height := 16,typeId}
  let mut result : Creation := {pool,random}
  for _ in [:if fail then 3 else 10] do
    let before := result.random
    let (pool,particle,random) := OriginalHeldItemLight.newDust result.pool request before
    result := {result with
      pool,random,attempts := result.attempts.push ⟨before,random,particle⟩
      particles := result.particles ++ particle.toArray}
  return result

private def rgba (c : UInt32) : UInt32 :=
  (c >>> 24) ||| (((c >>> 16) &&& 255) <<< 8) |||
  (((c >>> 8) &&& 255) <<< 16) ||| ((c &&& 255) <<< 24)
private def alpha (label : String) (p : DustParticle) (j : Json) (lights : Array Json) : IO Unit := do
  for idx in [:lights.size] do
    check (label++s!" alpha{idx}")
      (rgba (OriginalHeldItemLight.dustAlpha p (rgba (n lights[idx]!).toUInt32)))
      (n (arr (f j "getAlpha"))[idx]!).toUInt32
private def particles (label : String) (ps : Array DustParticle) (j : Json) (lights : Array Json) : IO Nat := do
  let observed := arr (f j "dust")
  check (label++" live count") ps.size observed.size
  for idx in [:ps.size] do
    let some p := ps[idx]? | throw (IO.userError "missing state")
    particle label p observed[idx]!
    check (label++" visualScale/Rotation") (p.scale.toBits,p.rotation.toBits)
      ((n (f observed[idx]! "visualScale")).toUInt32,(n (f observed[idx]! "visualRotation")).toUInt32)
    alpha label p observed[idx]! lights
  return ps.size

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected lifecycle contract")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  check "dispatcher handles tile29" (OriginalHeldItemLight.handlesDust 29) true
  let lights := arr (f j "alphaLights")
  let mut alphaCount := 0
  for row in arr (f j "alphaCases") do
    let request : DustRequest := {
      position := ⟨0,0⟩,width := 16,height := 16
      typeId := n (f row "type"),alpha := i (f row "alpha")}
    let p : DustParticle := {
      slot := 0,request,position := ⟨0,0⟩,velocity := ⟨0,0⟩
      scale := 1,rotation := 0,frame := {x:=0,y:=0,w:=8,h:=8}}
    check s!"alpha matrix type{p.request.typeId}/alpha{p.request.alpha}/{alphaCount}"
      (rgba (OriginalHeldItemLight.dustAlpha p (rgba (n (f row "light")).toUInt32)))
      (n (f row "result")).toUInt32
    alphaCount := alphaCount+1
  let mut ticks := 0
  let mut live := 0
  let mut lightCount := 0
  let mut created := 0
  for trace in arr (f j "life") do
    let name := s (f trace "name")
    let screen := arr (f trace "screen")
    let view : Viewport := {
      position := ⟨Float32.ofBits (n screen[0]!).toUInt32,Float32.ofBits (n screen[1]!).toUInt32⟩
      width := n screen[2]!,height := n screen[3]!}
    let pool : DustPool := {viewport := some view,capacity := 6000,occupied := #[]}
    let initial := UnifiedRandom.seed (i (f trace "seed"))
    rng (name++" initial") initial (f (f trace "initial") "random")
    let result := create (n (f trace "candle")) (b (f trace "fail")) pool initial
    rng (name++" creation") result.random (f (f trace "spawned") "random")
    let _ ← particles (name++" spawn") result.particles (f trace "spawned") lights
    created := created+result.particles.size
    let mut ps := result.particles.map fun p => {p with noGravity := b (f trace "noGravity")}
    for row in arr (f trace "rows") do
      let tag := name++s!"/{n (f row "tick")}"
      let _ ← particles (tag++" before") ps (f row "before") lights
      rng (tag++" before") result.random (f (f row "before") "random")
      let advanced := ps.map fun p => OriginalHeldItemLight.advance p view
      let produced := advanced.filterMap (·.light)
      let recorded := arr (f (f row "after") "lights")
      check (tag++" light count") produced.size recorded.size
      for idx in [:produced.size] do
        let some light := produced[idx]? | throw (IO.userError "missing light")
        check (tag++" light tile") (light.x,light.y) (i (f recorded[idx]! "x"),i (f recorded[idx]! "y"))
        check (tag++" light RGB") #[light.r.toBits,light.g.toBits,light.b.toBits]
          ((arr (f recorded[idx]! "rgb")).map fun v => (n v).toUInt32)
      lightCount := lightCount+produced.size
      ps := advanced.filterMap fun a => if a.active then some a.particle else none
      live := live + (← particles (tag++" after") ps (f row "after") lights)
      rng (tag++" after") result.random (f (f row "after") "random")
      ticks := ticks+1
  IO.println s!"PASS {(arr (f j "life")).size} independent 29/242 scenarios, {created} allocations, {ticks} consecutive UpdateDust, {live} live particle observations, {lightCount} lights, {alphaCount} GetAlpha matrix cases; full RNG table+cursor, 7 GetAlpha colours and visual scale/rotation."
