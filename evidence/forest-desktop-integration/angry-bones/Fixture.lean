import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalWorldExport

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [inputWld, outputWld, inputPlain, outputPlain] := args | throw (IO.userError "Expected world and plaintext in-out pairs")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨inputWld⟩)).mapError IO.userError)
  unless archive.terrain.header.downedSkeletron && archive.terrain.header.spawnX == 3502 do
    throw (IO.userError "Expected the private seed 42 dry dungeon corridor")
  let id := OriginalAngryBones.bannerId
  archive.exportCopy archive.terrain ⟨outputWld⟩ (progress := { savedMechanic := true, banners := #[(id, 49, 0)] })
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile ⟨inputPlain⟩)).mapError IO.userError)
  let inventory := OriginalItems.starterInventory.set! 0 (some (OriginalItems.Stack.ofItem 24 1))
  let health := { player.health with statLife := 500, statLifeMax := 500, statLifeMax2 := 500, dead := false, respawnTimer := 0 }
  let plain ← IO.ofExcept ((player.encodePlain inventory (mouseItem := none) (health := some health)).mapError IO.userError)
  IO.FS.writeBinFile ⟨outputPlain⟩ plain
  IO.println s!"Wrote private unmodified spawn stream, {49} banner kills, and 500-life wooden sword character"
