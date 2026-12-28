import Lean.Data.Json
import Lean4Terria.OriginalNightEnemies

open Lean Lean4Terria OriginalNightEnemies
open OriginalCollision (Vector Grid)
private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD false
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32
private def vec (j : Json) : Vector := let a := arr j; ⟨f32 a[0]!,f32 a[1]!⟩
private def rng (j : Json) : UnifiedRandom :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int),nat (j.getObjValD "index")⟩
private def expect [BEq α] [Repr α] (name : String) (a b : α) : Except String Unit := do
  unless a == b do throw s!"{name}: Lean {repr a}; native {repr b}"

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw <| IO.userError "native JSON required"
  let j ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  let rows := arr (j.getObjValD "combat")
  let grid : Grid := {width:=512,height:=600,tileAt:=fun _ _ => {},rules:=fun _ => {}}
  for row in rows do
    let f := row.getObjValD
    let (occupied,particle,random) ← IO.ofExcept <| (newGore grid ((arr (f "occupied")).map flag)
      (nat (f "id")) (vec (f "position")) (vec (f "velocity")) 1 (rng (f "before")) (flag (f "blocked"))).mapError IO.userError
    let check := do
      expect "returned slot" (particle.map (fun (p : Gore) => p.slot) |>.getD 600) (nat (f "slot"))
      expect "occupied slots" occupied ((arr (f "occupiedAfter")).map flag)
      expect "full56 RNG" random.state (rng (f "after")).state
      if let some p := particle then
        let g := (f "body").getObjValD
        expect "new gore fields" (p.typeId,p.active,p.alpha,p.timeLeft,p.sticky,p.behindTiles)
          (nat (g "type"),flag (g "active"),int (g "alpha"),int (g "timeLeft"),flag (g "sticky"),flag (g "behindTiles"))
        expect "new gore bits" (p.position.x.toBits,p.position.y.toBits,p.velocity.x.toBits,p.velocity.y.toBits,p.rotation.toBits,p.scale.toBits)
          ((vec (g "position")).x.toBits,(vec (g "position")).y.toBits,(vec (g "velocity")).x.toBits,(vec (g "velocity")).y.toBits,(f32 (g "rotation")).toBits,(f32 (g "scale")).toBits)
    IO.ofExcept <| check.mapError fun e => IO.userError s!"gore{int (f "id")}/{str (f "state")}: {e}"
  IO.println s!"PASS {rows.size} full NewGore allocation/gate/world-edge cases, full56 RNG"
