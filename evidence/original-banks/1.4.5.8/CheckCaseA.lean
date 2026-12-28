import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria
open OriginalWorld (Chest ChestItem)
open OriginalBanks (Kind)

private def check (ok : Bool) (message : String) : IO Unit :=
  unless ok do throw (IO.userError message)

private def fill (table : Array Chest) (index slot count : Nat) : IO (Array Chest) := do
  let some chest := table[index]? | throw (IO.userError s!"Missing chest {index}")
  let item : ChestItem := ⟨9, count, 0⟩
  return table.set! index { chest with items := chest.items.set! slot (some item) }

def main (args : List String) : IO Unit := do
  let [world, before, after, output] := args | throw (IO.userError "Expected WORLD BEFORE AFTER OUTPUT")
  let out : System.FilePath := ⟨output⟩
  let beforeFile ← IO.FS.readBinFile ⟨before⟩
  let afterFile ← IO.FS.readBinFile ⟨after⟩
  let a ← IO.ofExcept ((OriginalPlayerFile.decodePlain beforeFile).mapError IO.userError)
  let b ← IO.ofExcept ((OriginalPlayerFile.decodePlain afterFile).mapError IO.userError)
  let roundtrip ← IO.ofExcept ((a.encodePlain a.inventory).mapError IO.userError)
  check (roundtrip == beforeFile) "No-edit plaintext changed"
  check (a.banks.piggyBank[1]?.join.any (fun stack => stack.item == 3507 && stack.prefixId == 1)) "Piggy bank prefix"
  check (a.banks.safe[1]?.join.any (fun stack => stack.item == 3509 && stack.prefixId == 15)) "Safe prefix"
  check (a.banks.defendersForge[1]?.join.any (fun stack => stack.item == 23 && stack.count == 7)) "Forge item"
  check (a.banks.voidVault[1]?.join.any (fun stack => stack.item == 3506 && stack.prefixId == 38 && stack.favorite))
    "Void Vault prefix and favorite"
  check (a.banks.voidVaultInfo == 0 && b.banks.voidVaultInfo == 1) "Raw bit flag"
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨world⟩)).mapError IO.userError)
  let expected ← IO.ofExcept (archive.readChests.mapError IO.userError)
  let chests ← fill expected 8 10 3
  let chests ← fill chests 21 4 2
  let chests ← fill chests 24 0 2
  let state ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  let state := { state with
    inventory := a.inventory
    coinAndAmmo := a.coinAndAmmo
    banks := a.banks
    chests }
  let state := { state with player.body.position := ⟨51408,9622⟩ }
  let target := state.storageAt ⟨3218,602⟩
  check (target == some (.chest 21)) "Could not open the test dresser"
  let state := { state with openStorage := target }
  let state := state.step {} 0 false none
  let storage := state.craftingStorage true
  let expectedOrder : Array OriginalCrafting.Source :=
    #[.chest 21, .bank .voidVault, .bank .piggyBank, .chest 8, .chest 24]
  check (storage.order == expectedOrder) s!"Mixed order: {repr storage.order}"
  check ((state.craftingStorage false).order == #[.chest 21, .bank .voidVault]) "Craft toggle excludes banks and closed world"
  let options := OriginalCrafting.availableFrom state.terrain state.player.body state.carriedItems storage
  let some recipe := options.find? (·.index == 1014) | throw (IO.userError "Missing bench recipe")
  let result := OriginalCrafting.craftFrom state.carriedItems none recipe 1 storage
  let edited := state.setCarriedItems result.inventory
  let edited := { edited with mouseItem := result.mouseItem, banks := result.banks, chests := result.chests }
  let edited := edited.returnMouseItem
  check (result.crafted && edited.banks == b.banks && edited.carriedItems == b.inventory ++ b.coinAndAmmo)
    "Native player inventory, banks, flags after craft"
  check (edited.chests == expected) "Native world chest amounts after craft"
  let plain ← IO.ofExcept ((a.encodePlain edited.inventory edited.mouseItem edited.coinAndAmmo edited.banks).mapError IO.userError)
  let reloaded ← IO.ofExcept ((OriginalPlayerFile.decodePlain plain).mapError IO.userError)
  check (reloaded.banks == b.banks && reloaded.inventory == b.inventory && reloaded.coinAndAmmo == b.coinAndAmmo)
    "Native reloaded player differs"
  IO.FS.writeBinFile (out / "caseA.plain") plain
  archive.exportCopy edited.terrain (out / "caseA.wld") (some edited.chests)
  IO.println "160 bank slots matched the annotated codec, including untouched prefixes and Void Vault favorites."
  IO.println s!"Native order {repr storage.order} produced the same materials and finish state."
  IO.println "Native source PLR round-trips byte-exactly when unchanged."
