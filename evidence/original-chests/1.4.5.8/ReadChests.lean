import Lean.Data.Json
import Lean4Terria.OriginalWorld

open Lean Lean4Terria.OriginalWorld

private def chestItemJson (slot : Option ChestItem) : Json :=
  match slot with
  | none => .null
  | some item => toJson #[item.typeId, Int.ofNat item.count, Int.ofNat item.prefixId.toNat]

private def chestJson (chest : Chest) : Json :=
  .arr #[toJson chest.x, toJson chest.y, toJson chest.name, .arr (chest.items.map chestItemJson)]

def main (args : List String) : IO Unit := do
  let bytes ← IO.FS.readBinFile ⟨args[0]!⟩
  let archive ← IO.ofExcept ((decodeArchive bytes).mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  IO.println (Json.arr (chests.map chestJson)).compress
