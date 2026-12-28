import Lean4Terria.OriginalSession
open Lean4Terria

private def readCases (file : String) : IO (List (List Int)) := do
  let lines := (← IO.FS.readFile ⟨file⟩).splitOn "\n" |>.filter (!·.isEmpty)
  return lines.map fun line => (line.splitOn ",").filterMap (·.toInt?)

def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let table ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  let rows ← readCases args[1]!
  for row in rows do
    let [x, y, tx, ty, expected] := row | throw (IO.userError s!"Bad row {row}")
    let place := { state with chests := table
                              player.body.position := ⟨OriginalCollision.single x, OriginalCollision.single y⟩ }
    let result := place.chestAt ⟨tx.toNat, ty.toNat⟩
    unless (result == some 21) == (expected == 1) do
      throw (IO.userError s!"Open reach mismatch {row}: {result}")
  IO.println s!"{rows.length}/{rows.length} native right-click reach checks passed."
  let mut state := { state with chests := table, player.body.position := ⟨51408, 9622⟩ }
  let rows ← readCases args[2]!
  for row in rows do
    let [tick, left, expected] := row | throw (IO.userError s!"Bad row {row}")
    if tick == 12 then
      state := { state with openStorage := state.storageAt ⟨3218, 602⟩ }
    state := state.step { left := left == 1 } 0 false none
    let opened := (state.openChest.map Int.ofNat).getD (-1)
    unless opened == expected do
      throw (IO.userError s!"Open during walk disagreed on frame {tick}: {opened}; position {repr state.player.body.position}")
  IO.println s!"{rows.length}/{rows.length} native open/walking frames passed."
