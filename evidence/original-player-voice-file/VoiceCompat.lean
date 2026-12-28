import Lean4Terria.OriginalPlayerFile
open Lean4Terria

/-! The new optional voice argument and field, in the shapes a caller will use. Only has to compile. -/
def voiceUses (character : OriginalPlayerFile.Archive) (path : System.FilePath) (inventory coinAndAmmo : OriginalItems.Inventory)
    (mouseItem : Option OriginalItems.Stack) (banks : OriginalBanks.Stores) (health : OriginalPlayerLiquidHealth.Health) : IO Unit := do
  let _variant : Int := character.voice.loadedVariant
  let _pitch : Float32 := character.voice.pitchOffset
  character.exportCopy inventory path mouseItem coinAndAmmo banks (some health)
  character.exportCopy inventory path mouseItem coinAndAmmo banks (some health) (voice := { character.voice with variant := 2 })
  character.exportCopy inventory path mouseItem coinAndAmmo banks (some health) (equipment := character.equipment) (voice := {})

def main : IO Unit := IO.println "voice compatible"
