import Lean4Terria.OriginalSession

open Lean4Terria
open OriginalItems (Stack)

def main (args : List String) : IO Unit := do
  let world ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let start ← IO.ofExcept ((OriginalSession.start world).mapError IO.userError)
  let wood : Stack := { item := 9, count := 240, favorite := true }
  let torch := Stack.ofItem 8 2
  let slots := (Array.replicate 40 none).set! 0 (some wood) |>.set! 1 (some torch)
  let state := { start with
    inventory := Array.replicate 50 none
    openStorage := some (.bank ⟨.voidVault, ⟨0,0⟩⟩)
    banks := start.banks.replace .voidVault slots }
  let result := state.storageAction .lootAll
  if result.openStorageItems != some (slots.set! 1 none) ||
      result.inventory != state.inventory.set! 0 (some torch) then
    throw (IO.userError "Void Vault Loot All differs from the native favorite test.")
  IO.println "Void Vault Loot All kept the favorited wood and took both torches."
