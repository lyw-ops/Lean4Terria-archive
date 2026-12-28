import Lean4Terria.OriginalChests
open Lean4Terria

def main (args : List String) : IO Unit := do
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let chests ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let some index := chests.findIdx? (fun chest => chest.x == 2060 && chest.y == 294)
    | throw (IO.userError "Gold Chest missing")
  let some chest := chests[index]? | throw (IO.userError "Invalid chest index")
  let stacks : List (UInt16 × Nat) := [(8,30),(40,100),(97,50),(8,9990)]
  let items := (stacks.map (fun (item,n) => some (OriginalChests.ofStack (.ofItem item n)))).toArray ++
    Array.replicate 36 none
  let bytes ← IO.ofExcept ((archive.encode archive.terrain (some (chests.set! index {chest with items}))).mapError IO.userError)
  IO.FS.writeBinFile ⟨args[1]!⟩ bytes
