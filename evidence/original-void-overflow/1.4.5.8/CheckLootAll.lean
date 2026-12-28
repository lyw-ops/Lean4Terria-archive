import Lean.Data.Json
import Lean4Terria.OriginalSession

open Lean Lean4Terria
open OriginalItems (Inventory Stack)

private def slotsOf (j : Json) (count : Nat) : IO Inventory := do
  let mut values : Inventory := Array.replicate count none
  for v in ← IO.ofExcept (j.getArr?) do
    let nat (key : String) := (v.getObjValD key).getNat?.toOption.getD 0
    let i := nat "slot"
    if i ≥ count then throw (IO.userError s!"Invalid fixture slot {i}")
    let stack : Stack := ⟨(nat "type").toUInt16, nat "stack", (nat "prefix").toUInt8,
      (v.getObjValD "favorited").getBool?.toOption.getD false⟩
    values := values.set! i (some stack)
  return values

def main (args : List String) : IO Unit := do
  let files ← IO.ofExcept (Json.parse (← IO.FS.readFile ⟨args[0]!⟩))
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨args[1]!⟩)).mapError IO.userError)
  let start ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  for (name, test) in (← IO.ofExcept files.getObj?).toList do
    let latch ← IO.ofExcept ((test.getObjValD "latch").getBool?)
    let world ← IO.ofExcept ((test.getObjValD "world").getBool?)
    let before := test.getObjValD "before"
    let carried ← slotsOf (before.getObjValD "carried") 58
    let vault ← slotsOf (before.getObjValD "vault") 40
    let slots ← slotsOf (before.getObjValD "slots") 40
    let banks := { start.banks with
      voidVault := vault
      safe := if world then start.banks.safe else slots
      voidVaultInfo := if latch then 1 else 0 }
    let state := { start.setCarriedItems carried with banks }
    let state := if world then
        { state with
          openStorage := some (.chest 0)
          chests := #[⟨3218,602,"",slots.map (·.map OriginalChests.ofStack)⟩] }
      else { state with openStorage := some (.bank ⟨.safe,⟨0,0⟩⟩) }
    let result := state.storageAction .lootAll
    let after := test.getObjValD "after"
    if result.carriedItems != (← slotsOf (after.getObjValD "carried") 58) then
      throw (IO.userError s!"{name}: carried slots differ")
    if result.banks.voidVault != (← slotsOf (after.getObjValD "vault") 40) then
      throw (IO.userError s!"{name}: vault slots differ")
    if result.openStorageItems != some (← slotsOf (after.getObjValD "slots") 40) then
      throw (IO.userError s!"{name}: container slots differ")
    IO.println s!"{name}: all 138 native slots match."
