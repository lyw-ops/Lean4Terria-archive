import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalChests
import Lean

open Lean Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, fixture, dest] := args | throw (IO.userError "expected source.wld fixture.json output.wld")
  let data ← IO.ofExcept <| Json.parse (← IO.FS.readFile fixture)
  let rows ← IO.ofExcept <| data.getObjValAs? (Array (Array Json)) "chest"
  let archive ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile source)
  let chests ← IO.ofExcept archive.readChests
  let some index := chests.findIdx? (fun chest => chest.x == 2060 && chest.y == 294)
    | throw (IO.userError "expected Gold Chest at (2060,294)")
  let some chest := chests[index]? | throw (IO.userError "missing chest")
  let mut items := Array.replicate chest.items.size none
  for row in rows do
    let #[slot, item, count, prefixValue, _] := row | throw (IO.userError "invalid slot row")
    let (slot, item, count, prefixValue) ← IO.ofExcept <|
      Prod.mk <$> slot.getNat? <*> (Prod.mk <$> item.getNat? <*> (Prod.mk <$> count.getNat? <*> prefixValue.getNat?))
    let stack : OriginalItems.Stack := ⟨item.toUInt16, count, prefixValue.toUInt8, false⟩
    items := items.set! slot (some (OriginalChests.ofStack stack))
  archive.exportCopy archive.terrain dest (some (chests.set! index {chest with items}))
  IO.println index
