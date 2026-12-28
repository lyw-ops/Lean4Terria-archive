import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalItems (Inventory)

private def slotsOf (value : Json) (count : Nat) : IO Inventory := do
  let mut slots : Inventory := Array.replicate count none
  for row in ← IO.ofExcept value.getArr? do
    let row ← IO.ofExcept row.getArr?
    let values ← IO.ofExcept (row.mapM Json.getNat?)
    let #[index, item, count, prefixId, favorite] := values
      | throw (IO.userError s!"Invalid fixture slot {row}")
    if slots[index]?.isNone then throw (IO.userError s!"Fixture slot {index} is outside the inventory")
    slots := slots.set! index (some ⟨item.toUInt16, count, prefixId.toUInt8, favorite == 1⟩)
  return slots

def main (args : List String) : IO Unit := do
  let world ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start world).mapError IO.userError)
  for path in args.drop 1 do
    let data ← IO.ofExcept (Json.parse (← IO.FS.readFile ⟨path⟩))
    let index ← IO.ofExcept (data.getObjValD "player_chest").getInt?
    let original ← slotsOf (data.getObjValD "inventory_before") 58
    let container ← slotsOf (data.getObjValD "container_before") 40
    let expectedInventory ← slotsOf (data.getObjValD "inventory_after") 58
    let expectedContainer ← slotsOf (data.getObjValD "container_after") 40
    let state := base.setCarriedItems original
    let state := if index == -5 then
        { state with
          openStorage := some (.bank ⟨.voidVault, ⟨0,0⟩⟩)
          banks := state.banks.replace .voidVault container }
      else
        { state with
          openStorage := some (.chest 0)
          chests := #[⟨3218,602,"",container.map (·.map OriginalChests.ofStack)⟩] }
    let result := state.storageAction .restock
    let name ← IO.ofExcept (data.getObjValD "scenario").getStr?
    if result.carriedItems != expectedInventory || result.openStorageItems != some expectedContainer then
      throw (IO.userError s!"{name}: Restock disagrees with native inventory/container slots.")
    IO.println s!"{name}: all 98 slots match."

