import Lean4Terria.OriginalSession
open Lean4Terria

def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let table ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  let rows := (← IO.FS.readFile ⟨args[1]!⟩).splitOn "\n" |>.filter (!·.isEmpty)
  for row in rows do
    let x :: y :: bag :: expected := (row.splitOn ",").filterMap (·.toInt?)
      | throw (IO.userError s!"Malformed row {row}")
    let inventory := if bag == 0 then state.inventory else state.inventory.set! 3 (some (.ofItem bag.toNat.toUInt16))
    let entered := { state with
      inventory
      chests := table
      player.body.position := ⟨OriginalCollision.single x, OriginalCollision.single y⟩ }
    let actual := (entered.craftingStorage true).order.toList.filterMap fun source =>
      match source with
      | .bank kind => some (-2 - Int.ofNat kind.index)
      | .chest _ => none
    unless actual == expected do throw (IO.userError s!"Difference in {row}: {repr actual}")
  IO.println s!"{rows.length}/{rows.length} native bank range, order and closed/unclosed Void Bag checks passed."
