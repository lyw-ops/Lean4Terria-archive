import Lean.Data.Json
import Lean4Terria.OriginalDungeonSpikeBall
open Lean Lean4Terria
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def flag (j : Json) := j.getBool?.toOption.getD false
private def f32 (j : Json) := Float32.ofBits (nat j).toUInt32
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "native NearSpikeBall JSON required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut count := 0
  for row in arr (j.getObjValD "near") do
    let f := row.getObjValD
    let p := arr (f "position")
    let e := OriginalDungeonSpikeBall.spawn 2200 3200
    let e := { e with body := { e.body with
      active := flag (f "active"),position := ⟨f32 p[0]!,f32 p[1]!⟩
      ai1 := f32 (f "ai1"),ai2 := f32 (f "ai2") } }
    let actual := OriginalDungeonSpikeBall.nearSpikeBall (int (f "tileX")) (int (f "tileY")) #[e]
    unless actual == flag (f "result") do throw (IO.userError s!"NearSpikeBall {count}: Lean {actual}; native {f "result" |>.compress}")
    unless (f "rngBefore").compress == (f "rngAfter").compress do throw (IO.userError "native NearSpikeBall consumed RNG")
    count := count + 1
  IO.println s!"PASS {count} original NearSpikeBall active/inactive and strict/truncated anchor-boundary cases; full RNG unchanged"
