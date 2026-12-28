import Lean4Terria.OriginalCollision

open Lean4Terria.OriginalCollision
open Lean4Terria.OriginalWorld (TileShape)

private def grid (shape : TileShape := .full) (id : UInt16 := 1) (frameY : Int := 0)
    (actuated : Bool := false) : Grid :=
  { width := 64, height := 100
    tileAt := fun x y => if x == 10 && y == 10 then
      { id := some id, frame := some (0, frameY), shape, actuated } else default
    rules := fun id => { solid := true, solidTop := id == 19, platform := id == 19, closedDoor := id == 10 } }

private def checkTile (name : String) (grid : Grid) (pos vel : Vector) (expected : Vector)
    (hitAbove hitBelow : Bool) (options : Options := {}) : IO Unit := do
  let actual := tileCollision grid pos vel 10 12 options
  let expected : Result := ⟨expected, hitAbove, hitBelow⟩
  unless actual == expected do
    throw <| IO.userError s!"{name}: expected {repr expected}, got {repr actual}"

private def checkSlope (shape : UInt8) (pos vel resultPos resultVel : Vector) : IO Unit := do
  let actual := slopeCollision (grid (.slope shape)) pos vel 10 12
  let expected : SlopeResult := { position := resultPos, velocity := resultVel }
  unless actual == expected do
    throw <| IO.userError s!"Slope {shape}: expected {repr expected}, got {repr actual}"

def main : IO Unit := do
  checkTile "stone floor" (grid) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 3⟩ false true
  checkTile "right wall" (grid) ⟨145, 163⟩ ⟨8, 0⟩ ⟨5, 0⟩ false false
  checkTile "left wall" (grid) ⟨178, 163⟩ ⟨-6, 0⟩ ⟨-2, 0⟩ false false
  checkTile "ceiling" (grid) ⟨162, 180⟩ ⟨0, -6⟩ ⟨0, -4 + 0.01⟩ true false
  checkTile "inverted ceiling" (grid) ⟨162, 180⟩ ⟨0, -6⟩ ⟨0, -4⟩ true false { gravityDirection := -1 }
  checkTile "inverted floor" (grid) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 3 - 0.01⟩ false true { gravityDirection := -1 }
  checkTile "half block" (grid .halfBlock) ⟨162, 153⟩ ⟨0, 8⟩ ⟨0, 3⟩ false true
  checkTile "platform top" (grid .full 19) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 3⟩ false true
  checkTile "platform bottom" (grid .full 19) ⟨162, 180⟩ ⟨0, -6⟩ ⟨0, -6⟩ false false
  checkTile "platform soft drop" (grid .full 19) ⟨162, 147.5⟩ ⟨0, 0.75⟩ ⟨0, 0.75⟩ false true { fallThrough := true }
  checkTile "platform fast drop" (grid .full 19) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 8⟩ false true { fallThrough := true, fall2 := true }
  checkTile "platform fast landing" (grid .full 19) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 3⟩ false true { fallThrough := true }
  checkTile "aetherium filtering" (grid .full 19 900) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 8⟩ false false { ignoreAetheriumPlatforms := true }
  checkTile "door filtering" (grid .full 10) ⟨145, 163⟩ ⟨8, 0⟩ ⟨8, 0⟩ false false { ignoreDoors := true }
  checkTile "actuated block" (grid .full 1 0 true) ⟨162, 145⟩ ⟨0, 8⟩ ⟨0, 8⟩ false false
  checkSlope 1 ⟨162, 154⟩ ⟨0, 5⟩ ⟨162, 150⟩ ⟨0, 0⟩
  checkSlope 2 ⟨162, 154⟩ ⟨0, 5⟩ ⟨162, 152⟩ ⟨0, 0⟩
  checkSlope 3 ⟨162, 170⟩ ⟨0, -5⟩ ⟨162, 174⟩ ⟨0, 0.0101⟩
  checkSlope 4 ⟨162, 170⟩ ⟨0, -5⟩ ⟨162, 172⟩ ⟨0, 0.0101⟩
  unless walkDownSlope (grid (.slope 1)) ⟨162, 151⟩ ⟨3, 0.4⟩ 10 12 0.4 == ⟨3, 0.4 + 3⟩ &&
      walkDownSlope (grid (.slope 2)) ⟨162, 153⟩ ⟨-3, 0.4⟩ 10 12 0.4 == ⟨-3, 0.4 + 3⟩ do
    throw <| IO.userError "Descending either slope should add horizontal speed to vertical speed."
  IO.println "Passed 21 Lean collision cases derived from the original IL."
