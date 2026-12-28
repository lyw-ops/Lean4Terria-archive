import Lean.Data.Json
import Lean4Terria.OriginalMining
open Lean Lean4Terria OriginalMining
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (tag : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{tag}: Lean {repr x}, native {repr y}")

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native ground data")
  let d ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mut scenes := 0
  let mut attempted := 0
  let mut phases := 0
  for trace in a (f d "picks") do
    let id := n (f trace "id")
    -- Furniture dispatch and falling-sand projectiles are separate existing paths.
    if id == 18 || id == 19 || id == 53 then continue
    let power := n (f trace "power")
    let mut tile : OriginalWorld.Tile := { id := some id.toUInt16, frame := some (0,0) }
    let mut hits : HitCache := {}
    for row in a (f trace "rows") do
      let tag := s!"type{id}/power{power}/step{n (f row "step")}"
      let active := tile.id.isSome
      check (tag++" active input") active (b (f row "active"))
      let kills := (a (f row "events")).filter fun x => s (f x "kind") == "kill"
      if active then
        let grid : OriginalCollision.Grid := {
          width := 120,height := 260
          tileAt := fun x y => if x == 50 && y == 100 then tile else {}
          rules := fun _ => {} }
        let hit := hitGround grid { surface := 80 } hits ⟨50,100⟩ power
        check (tag++" native KillTile count") kills.size 1
        check (tag++" fail from GroundHit") (hit.changed.all (·.id.isSome)) (b (f kills[0]! "fail"))
        hits := hit.cache
        tile := hit.changed.getD tile
        attempted := attempted+1
      else check (tag++" inactive skips PickTile") kills.size 0
      let some target := (a (f (f row "after") "tiles")).find? (fun t => n (f t "x") == 50 && n (f t "y") == 100)
        | throw (IO.userError "native target missing")
      let nativeID := if b (f target "active") then some (n (f target "type")).toUInt16 else none
      check (tag++" independent target transition") tile.id nativeID
      phases := phases+1
    scenes := scenes+1
  IO.println s!"PASS {scenes} independently carried ground scenes/{phases} phases/{attempted} actual PickTile calls: GroundHit-derived fail and target transitions; furniture/sand excluded, no native feedback"
