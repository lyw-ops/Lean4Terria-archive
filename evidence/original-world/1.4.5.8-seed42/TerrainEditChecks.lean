import Lean4Terria.OriginalWorld

open Lean4Terria.OriginalWorld

private def check (message : String) (value : Bool) : IO Unit :=
  unless value do throw (IO.userError message)

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "Pass the pinned Terraria world path.")
  let terrain ← IO.ofExcept ((decode (← IO.FS.readBinFile file)).mapError IO.userError)
  let x := terrain.header.spawnX
  let y := terrain.header.spawnY + 10
  let some old := terrain.tile? x y | throw (IO.userError "Fixture has no terrain here")
  check "Fixture did not have a tile at the mining coordinate" old.id.isSome
  let edit := { old with id := none, frame := none, shape := .full }
  let some changed := terrain.replaceTile x y edit | throw (IO.userError "Tile edit failed")
  check "Original terrain was mutated" (terrain.tile? x y == some old)
  check "New terrain did not retain the wall and liquid fields" (changed.tile? x y == some edit)
  for column in [x-1:x+2] do
    for row in [:terrain.header.height] do
      if column == x && row == y then continue
      check s!"Tile edit leaked to ({column},{row})" (changed.tile? column row == terrain.tile? column row)
  let some restored := changed.replaceTile x y old | throw (IO.userError "Undo failed")
  for row in [:terrain.header.height] do
    check s!"Undo changed column at row {row}" (restored.tile? x row == terrain.tile? x row)
  check "Out-of-bounds column was accepted" ((terrain.replaceTile terrain.header.width y edit).isNone)
  check "Out-of-bounds row was accepted" ((terrain.replaceTile x terrain.header.height edit).isNone)
  IO.println "Seed 42: one tile edited and restored, the other 3,599 inspected cells stayed unchanged."
