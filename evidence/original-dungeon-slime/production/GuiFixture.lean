import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalWorldExport

/-! GUI fixture: banner 107 at 49 kills written by the normal world exporter, and a 500-life
wooden-sword copy of the original-created test character (plaintext; gui_fixture.sh encrypts it). -/

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [world, basePlain, outWld, outPlain] := args | throw (IO.userError "expected world, base plain, outputs")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  let h := archive.terrain.header
  unless h.downedSkeletron && h.spawnX == 3438 && h.spawnY == 713 do
    throw (IO.userError "expected the original-saved post-Skeletron copy with spawn (3438, 713)")
  archive.exportCopy archive.terrain outWld (progress := { banners := #[(OriginalDungeonSlime.bannerId, 49, 0)] })
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile basePlain)).mapError IO.userError)
  let inventory := OriginalItems.starterInventory.set! 0 (some (OriginalItems.Stack.ofItem 24 1))
  let health := { player.health with statLife := 500, statLifeMax := 500, statLifeMax2 := 500, dead := false, respawnTimer := 0 }
  let plain ← IO.ofExcept ((player.encodePlain inventory (mouseItem := none) (health := some health)).mapError IO.userError)
  IO.FS.writeBinFile outPlain plain
  let again ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile outWld)).mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.startArchive again (UnifiedRandom.seed 42)).mapError IO.userError)
  unless state.combat.dungeonSlimeBanner == ⟨49, 0, false⟩ do throw (IO.userError "banner 107 not at 49")
  IO.println s!"GUI world: spawn (3438, 713), banner 107 = 49; character: 500 life, wooden sword; player starts at {repr (state.player.body.position.x, state.player.body.position.y)}"
