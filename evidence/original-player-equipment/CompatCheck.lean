import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalPlayerEquipment
open Lean4Terria

/-! Every way `OriginalDesktop.lean` uses the player archive today (lines 2029..2441 at the time of
this delivery), with the same argument shapes, elaborated against the changed module; and the new
optional equipment argument. This file only has to compile. -/

def existingUses (player : Option OriginalPlayerFile.Archive) (path : System.FilePath)
    (inventory coinAndAmmo : OriginalItems.Inventory) (mouseItem : Option OriginalItems.Stack)
    (banks : OriginalBanks.Stores) (health : OriginalPlayerLiquidHealth.Health) (now : Int) : IO Unit := do
  let _appearance : OriginalPlayerFile.Appearance := (player.map (·.appearance)).getD default
  let _name := (player.map OriginalPlayerFile.Archive.name).getD "Player"
  let _health := (player.map (·.enterWorld now)).getD health
  let _inventory := (player.map (·.inventory)).getD inventory
  let _coins := (player.map (·.coinAndAmmo)).getD coinAndAmmo
  let _banks := (player.map (·.banks)).getD banks
  let _torches := player.any (·.unlockedBiomeTorches)
  let _bread := player.any (·.ateArtisanBread)
  let _mouse := player.bind (·.mouseItem)
  let _read : IO OriginalPlayerFile.Archive := OriginalPlayerFile.read path
  if let some character := player then
    character.exportCopy inventory path mouseItem coinAndAmmo banks (some health)
    -- new: the equipment is an optional last argument, by name
    character.exportCopy inventory path mouseItem coinAndAmmo banks (some health) (equipment := character.equipment)
    let _effects := OriginalPlayerEquipment.update character.equipment
      { statLifeMax := health.statLifeMax, statManaMax := health.statManaMax }

def main : IO Unit := IO.println "compatible"
