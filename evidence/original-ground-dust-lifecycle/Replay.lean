import Lean.Data.Json
import GroundDustLifecycleReference
open Lean Lean4Terria GroundDustLifecycleReference
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def vec (j : Json) : OriginalCollision.Vector := ⟨num (a j)[0]!,num (a j)[1]!⟩
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")
private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)
private def particle (tag : String) (p : DustParticle) (j : Json) : IO Unit := do
  check (tag++" identity") (p.slot,p.request.typeId) (n (f j "slot"),n (f j "type"))
  check (tag++" position") (p.position.x.toBits,p.position.y.toBits) ((vec (f j "position")).x.toBits,(vec (f j "position")).y.toBits)
  check (tag++" velocity") (p.velocity.x.toBits,p.velocity.y.toBits) ((vec (f j "velocity")).x.toBits,(vec (f j "velocity")).y.toBits)
  check (tag++" scale/rotation") (p.scale.toBits,p.rotation.toBits) ((num (f j "scale")).toBits,(num (f j "rotation")).toBits)
  check (tag++" noGravity") p.noGravity (b (f j "noGravity"))
  check (tag++" frame") #[p.frame.x,p.frame.y,p.frame.w,p.frame.h] ((a (f j "frame")).map i)
private def particles (tag : String) (actual : Array DustParticle) (j : Json) : IO Unit := do
  let actual := actual.qsort (fun x y => x.slot < y.slot)
  let expected := a (f j "particles")
  check (tag++" active count") actual.size expected.size
  for k in [:actual.size] do
    let some p := actual[k]? | throw (IO.userError "particle index missing")
    particle s!"{tag} slot{p.slot}" p expected[k]!
private def rgba (j : Json) : UInt32 :=
  let v := (n j).toUInt32
  ((v &&& 255) <<< 24) ||| (((v >>> 8) &&& 255) <<< 16) ||| (((v >>> 16) &&& 255) <<< 8) ||| (v >>> 24)
private def request (j : Json) : DustRequest := {
  position := vec (f j "position"),width := n (f j "width"),height := n (f j "height"),typeId := n (f j "type")
  alpha := i (f j "alpha"),color := rgba (f j "color"),scale := num (f j "scale"),speed := vec (f j "speed") }
private def scenario (data : Json) : IO Unit := do
  let name := s (f data "name")
  let mut particles' : Array DustParticle := #[]
  let mut rng := UnifiedRandom.seed (n (f data "seed"))
  let mut pool : DustPool := { capacity := 6000, drawBudget := n (f data "cap") }
  for row in a (f data "rows") do
    let tick := n (f row "tick")
    let tag := s!"{name} tick{tick}"
    let view : Viewport := {position := vec (f row "camera"),width := 1920,height := n (f data "height")}
    pool := {pool with viewport := some view}
    particles (tag++" before") particles' (f row "before")
    rngCheck (tag++" before") rng (f (f row "before") "random")
    for q in a (f row "requests") do
      rngCheck (tag++" before NewDust") rng (f q "beforeRandom")
      let (nextPool,born,nextRng) := pool.create (request q) rng
      pool := nextPool
      rng := nextRng
      match born with
      | none => check (tag++" failed allocation") (6000 : Nat) (n (f q "slot"))
      | some p =>
        let p := {p with noGravity := b (f q "noGravity")}
        particle (tag++" birth") p (f q "born")
        particles' := particles'.push p
      rngCheck (tag++" after NewDust") rng (f q "afterRandom")
    particles (tag++" after births") particles' (f row "afterBirth")
    particles' := particles'.filterMap fun p => if p.slot < pool.drawBudget then p.advance view else none
    -- Every live particle remains represented; release vanished slots for next births.
    pool := {pool with occupied := Array.replicate pool.capacity false, density := 0}
    pool := pool.occupy particles'
    particles (tag++" after UpdateDust") particles' (f row "after")
    rngCheck (tag++" after UpdateDust") rng (f (f row "after") "random")
    for c in a (f row "colors") do
      let some p := particles'.find? fun p => p.slot == n (f c "slot") | throw (IO.userError (tag++" missing color slot"))
      let (base,overlay) := p.drawColors (rgba (f c "light"))
      check (tag++" GetAlpha") base (rgba (f c "alpha"))
      check (tag++" GetColor") overlay (rgba (f c "overlay"))

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut passed := 0
  let mut failed := 0
  for sc in a (f data "scenarios") do
    try
      scenario sc
      passed := passed + 1
      IO.println s!"PASS {s (f sc "name") }"
    catch e =>
      failed := failed + 1
      IO.println s!"FIRST DIFFERENCE {e.toString}"
  IO.println s!"BASELINE {passed} pass / {failed} fail"
  if failed>0 then throw (IO.userError "baseline differences detected")
