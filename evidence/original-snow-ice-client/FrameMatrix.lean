import Lean.Data.Json
import Lean4Terria.OriginalGroundAtlas
open Lean Lean4Terria
private def f (j : Json) (k : String) := j.getObjValD k
private def n (j : Json) : Nat := j.getNat?.toOption.getD 0
private def a (j : Json) : Array Json := j.getArr?.toOption.getD #[]
def main (args : List String) : IO Unit := do
  let some path := args.head? | throw (IO.userError "matrix path required")
  let data ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).mapError IO.userError)
  let rows := a (f data "framingMatrix")
  unless rows.size == 1536 do throw (IO.userError "incomplete matrix")
  for row in rows do
    let tid := (n (f row "type")).toUInt16
    let mask := n (f row "mask")
    let neighbors := (Array.range 8).map fun i =>
      if (mask / (2^i)) % 2 == 1 then some tid else none
    let actual := OriginalGroundAtlas.frame tid neighbors (n (f row "variant"))
    let expected := a (f row "frame")
    unless actual == some (n expected[0]!,n expected[1]!) do
      throw (IO.userError s!"type {n (f row "type")} mask {mask} variant {n (f row "variant")}: {repr actual} vs {(Json.arr expected).compress}")
  IO.println s!"PASS {rows.size} complete original TileFrame calls, independently computed same-material atlas"
