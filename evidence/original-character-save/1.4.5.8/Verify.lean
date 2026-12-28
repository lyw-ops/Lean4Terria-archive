import Lean4Terria.OriginalPlayerFile

open Lean4Terria

def expect (ok : Bool) (message : String) : IO Unit :=
  unless ok do throw (IO.userError message)

def main : List String → IO Unit
  | [sourcePath, targetPath] => do
    let source := System.FilePath.mk sourcePath
    let target := System.FilePath.mk targetPath
    IO.FS.createDirAll target
    for name in ["v1_starter", "v2_stacks", "v3_world_spawn", "v4_favorite"] do
      let input := source / (name ++ ".plr")
      let output := target / (name ++ "-unchanged.plr")
      let archive ← OriginalPlayerFile.read input
      expect (archive.name == "LeanProbe") "Unexpected name."
      expect (archive.appearance.hair == 0 && archive.appearance.skinColor == 0xff7d5aff &&
        archive.appearance.underShirtColor == 0xa0b4d7ff) "Incorrect appearance."
      expect (archive.inventory.size == 50 && archive.inventory[1]!.map (·.item) == some 3509)
        "Incorrect main inventory."
      archive.exportCopy archive.inventory output
      expect ((← IO.FS.readBinFile input) == (← IO.FS.readBinFile output)) "Unedited ciphertext changed."
      let refused ← try
        archive.exportCopy archive.inventory input
        pure false
      catch
        | .alreadyExists .. => pure true
        | error => throw error
      expect refused "Overwrote source path."
      IO.println s!"{name}: imported and exported byte-identically"
    let archive ← OriginalPlayerFile.read (source / "v4_favorite.plr")
    let inventory := archive.inventory
    expect (inventory[3]!.map (·.count) == some 50 && inventory[4]!.map (·.count) == some 30 &&
        inventory[5]!.map (·.count) == some 15) "Incorrect native stacks."
    let edited := ((inventory.set! 3 (inventory[3]!.map (fun stack => { stack with count := 51 }))).set! 4 (some (.ofItem 9))).set! 5 none
    let output := target / "codec-edited.plr"
    archive.exportCopy edited output
    let reloaded ← OriginalPlayerFile.read output
    expect (edited == reloaded.inventory) "Edited inventory differed after reloading."
    IO.println "Edited stacks verified in Lean, including replacement and consumption."
  | _ => throw (IO.userError "Verify SOURCE_DIR TARGET_DIR")
