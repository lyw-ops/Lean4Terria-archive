import Lean4Terria.OriginalPlayerCollision

open Lean4Terria.OriginalCollision (Grid)
open Lean4Terria.OriginalPlayerCollision (Body)
open Lean4Terria.OriginalWorld (TileShape)

private def grid (shape : TileShape) (platform := false) : Grid := {
  width := 64, height := 100
  tileAt := fun x y => if x == 10 && y == 10 then
    { id := some (if platform then 19 else 1), shape, frame := some (0,0) } else default
  rules := fun id => { solid := true, solidTop := id == 19, platform := id == 19 } }

private def check (name : String) (condition : Bool) : IO Unit :=
  unless condition do throw (IO.userError name)

def main : IO Unit := do
  let onSlope : Body := { position := ⟨162, 151⟩, velocity := ⟨3, 0.4⟩, width := 10, height := 12 }
  let moved := onSlope.slopeDownMovement (grid (.slope 1))
  check "walking down changes vertical speed and sets sloping" (moved.velocity.y == 0.4 + 3 && moved.sloping)
  let mount : Body := { onSlope with mountType := some 48, sloping := true }
  check "mount 48 skips walking down, resetting sloping" (mount.slopeDownMovement (grid (.slope 1)) ==
    { mount with sloping := false })
  let atStair : Body := { onSlope with position := ⟨162, 162⟩, velocity := ⟨0, 1⟩ }
  let (stepped, _) := atStair.slopingCollision (grid (.slope 1) true) false false
  check "large stair motion offsets the sprite and sets the step speed"
    (stepped.position.y == 150 && stepped.gfxOffY == 12 && stepped.stepSpeed == 4)
  let falling := { atStair with controlDown := true }
  let (passed, _) := falling.slopingCollision (grid (.slope 1) true) false false
  check "down control falls through a stair" (passed.position == falling.position && passed.stairFall)
  let inverted := { onSlope with position := ⟨162, 170⟩, velocity := ⟨0, -5⟩, gravityDirection := -1 }
  let (ceiling, _) := inverted.slopingCollision (grid (.slope 3)) false false
  check "inverted ceiling stops vertical movement" (ceiling.position.y == 174 && ceiling.velocity.y == 0)
  IO.println "Passed 5 source-derived player collision wrapper checks."
