import Lean4Terria.OriginalChests

open Lean4Terria

def main (args : List String) : IO Unit := do
  for (path, defeated) in args.zip [false, true] do
    let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨path⟩)).mapError IO.userError)
    let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
    if archive.terrain.header.downedPlantBoss != defeated then
      throw (IO.userError s!"Incorrect Plantera flag in {path}")
    let some frozen := chests.find? (fun chest => chest.x == 3203 && chest.y == 602)
      | throw (IO.userError "Frozen chest missing")
    if OriginalChests.unlockKey archive.terrain frozen != (if defeated then some 1537 else none) then
      throw (IO.userError "Frozen chest disagrees with the world flag")
  IO.println "Lean decoded both native world progression states, and the Frozen Chest accepted its key only after Plantera."
