import Lean4Terria.OriginalSession
import Lean

open Lean Lean4Terria
open OriginalItems (Inventory)
open OriginalSession (State)
open OriginalWorld (Archive)

private def field (obj : Json) (name : String) : IO Json := IO.ofExcept (obj.getObjVal? name)

private def slotsOf (rows : Json) (size : Nat) : IO Inventory := do
  let mut slots : Inventory := Array.replicate size none
  for row in ← IO.ofExcept rows.getArr? do
    let cells ← (← IO.ofExcept row.getArr?).mapM fun x => IO.ofExcept x.getNat?
    let #[slot, item, n, prefixId, favorite] := cells | throw (IO.userError "Invalid slot")
    slots := slots.set! slot (some ⟨item.toUInt16, n, prefixId.toUInt8, favorite == 1⟩)
  return slots

private def verify (cond : Bool) (label : String) : IO Unit :=
  unless cond do throw (IO.userError label)

private def checkGlow (rows : Json) (glow : Array (Nat × Float32)) (timer : Nat) : IO Unit := do
  let rows ← IO.ofExcept rows.getArr?
  verify (rows.size == glow.size) s!"Glow count {glow.size} vs {rows.size}"
  for (row, (actualSlot, actualHue)) in rows.zip glow do
    let #[slot, clock, hue] ← IO.ofExcept row.getArr? | throw (IO.userError "Invalid glow row")
    let slot ← IO.ofExcept slot.getNat?
    let clock ← IO.ofExcept clock.getNat?
    let hue ← IO.ofExcept hue.getNum?
    -- Mono's Single.ToString returns a rounded decimal for the native hue.
    verify (slot == actualSlot && timer == clock && (hue.toFloat - actualHue.toFloat).abs < 0.0000001)
      s!"Glow differs at slot {slot} ({clock}, {hue}) vs {actualHue}"

def main (args : List String) : IO Unit := do
  let [fixture, overflow, world] := args | throw (IO.userError "Expected reference, overflow, world")
  let native ← IO.ofExcept (Json.parse (← IO.FS.readFile fixture))
  let overflow ← IO.ofExcept (Json.parse (← IO.FS.readFile overflow))
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile world))
  let chests ← IO.ofExcept archive.readChests
  let some index := chests.findIdx? (fun chest => chest.x == 2060 && chest.y == 294)
    | throw (IO.userError "Missing fixture chest")
  let state : State := { (← IO.ofExcept (OriginalSession.start archive.terrain)) with chests }
  let pack ← field native "inventory"
  let bag ← slotsOf (← field pack "before") 58
  let state := state.setCarriedItems bag
  let (sorted, glow) := state.sortCarried
  verify (sorted.carriedItems == (← slotsOf (← field pack "after") 58)) "Carried stacks differ"
  checkGlow (← field pack "initial") glow 300
  checkGlow (← field pack "next") glow 299
  let (locked, lockedGlow) := state.sortCarried (locked := true)
  verify (locked.carriedItems == bag && lockedGlow.isEmpty && locked.worldItems.isEmpty) "Locked inventory changed"
  let gold ← field native "chest"
  let openGold : State := { state with openStorage := some (.chest index) }
  let (sorted, glow) := openGold.storageActionWithGlow .sortItems
  verify (sorted.carriedItems == state.carriedItems &&
    sorted.openStorageItems == some (← slotsOf (← field gold "after") 40)) "Gold Chest differs"
  checkGlow (← field gold "initial") glow 300
  checkGlow (← field gold "next") glow 299
  let vaultData ← field native "bank4"
  let vault := state.banks.replace .voidVault (← slotsOf (← field vaultData "before") 40)
  let openVault : State := { state with banks := vault, openStorage := some (.bank ⟨.voidVault, ⟨0, 0⟩⟩) }
  let (sorted, glow) := openVault.storageActionWithGlow .sortItems
  verify (sorted.carriedItems == state.carriedItems &&
    sorted.openStorageItems == some (← slotsOf (← field vaultData "after") 40)) "Void Vault differs"
  checkGlow (← field vaultData "initial") glow 300
  checkGlow (← field vaultData "next") glow 299
  IO.println "138 session slots and all 17 glow destinations/hues agree with the original."
  for (key, bit) in #[("false", 0), ("true", 1)] do
    let data ← field overflow key
    let inv ← slotsOf (← field data "before") 58
    let s := { state.setCarriedItems inv with banks := { state.banks with voidVaultInfo := bit.toUInt8 } }
    let (sorted, _) := s.sortCarried
    verify (sorted.carriedItems == (← slotsOf (← field data "after") 58)) s!"Overflow carried {key}"
    verify (sorted.banks.voidVault == (← slotsOf (← field data "vault") 40)) s!"Overflow vault {key}"
    let drops := sorted.worldItems.filterMap fun item => item.map fun drop => #[drop.stack.item.toNat, drop.stack.count]
    let expected ← IO.ofExcept (data.getObjValAs? (Array (Array Nat)) "drops")
    verify (drops == expected) s!"Overflow dropped {key}: {drops} vs {expected}"
  IO.println "Both full-bag overflow cases match native carried, Void Vault and drop contents."
