import Lean4Terria.OriginalSession

open Lean4Terria
open OriginalItems (Inventory Stack)

private abbrev Slot := Nat × UInt16 × Nat × UInt8 × Bool

private structure Test where
  name : String
  inventory : List Slot
  container : List Slot
  afterInventory : List Slot
  afterContainer : List Slot
  afterMouse : UInt16 × Nat × UInt8

private def inventoryOf (count : Nat) (raw : List Slot) : Inventory :=
  raw.foldl (fun slots (index, item, count, prefixId, favorite) =>
    slots.set! index (some ⟨item, count, prefixId, favorite⟩)) (Array.replicate count none)
private def cases : List Test := [
  ⟨"quick_stack", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 50, 0, true), (13, 3507, 1, 0, true), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 40, 0, false), (1, 3507, 1, 0, false), (2, 8, 23, 0, true), (3, 3507, 1, 1, false)], (0, 0, 0)⟩,
  ⟨"deposit_all", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 50, 0, true), (13, 3507, 1, 0, true)],
    [(0, 9, 40, 0, false), (1, 3507, 1, 0, false), (2, 8, 23, 0, true), (3, 20, 3, 0, false), (4, 23, 5, 0, false), (5, 3507, 1, 1, false)], (0, 0, 0)⟩,
  ⟨"loot_all", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(0, 3507, 1, 0, false), (10, 9, 60, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 23, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [], (0, 0, 0)⟩,
  ⟨"shift_inv", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 50, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 40, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true), (3, 3507, 1, 1, false)], (3507, 1, 0)⟩,
  ⟨"shift_chest", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 60, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(1, 3507, 1, 0, false), (2, 8, 3, 0, true)], (0, 0, 0)⟩,
  ⟨"click_move", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (13, 3507, 1, 0, true), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 1, false), (2, 8, 23, 0, false)], (3507, 1, 0)⟩,
  ⟨"right_click", [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 10, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)],
    [(10, 9, 50, 0, true), (11, 9, 30, 0, false), (12, 3507, 1, 1, false), (13, 3507, 1, 0, true), (14, 8, 20, 0, false), (15, 23, 5, 0, false), (16, 20, 3, 0, false)],
    [(0, 9, 8, 0, false), (1, 3507, 1, 0, false), (2, 8, 3, 0, true)], (9, 2, 0)⟩
]

def main (args : List String) : IO Unit := do
  let world ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let start ← IO.ofExcept ((OriginalSession.start world).mapError IO.userError)
  for test in cases do
    let slots := inventoryOf 40 test.container
    let chest : OriginalWorld.Chest := ⟨3218,602,"",slots.map (·.map OriginalChests.ofStack)⟩
    let mut state := { start with
      inventory := inventoryOf 50 test.inventory
      chests := #[chest]
      openStorage := some (.chest 0) }
    match test.name with
    | "quick_stack" => state := state.storageAction .quickStack
    | "deposit_all" => state := state.storageAction .depositAll
    | "loot_all" => state := state.storageAction .lootAll
    | "shift_inv" =>
      state := (state.shiftStorage 11 true).getD state
      if (state.shiftStorage 13 true).isSome then throw (IO.userError "Favorite must not quick-transfer")
      let click := OriginalCrafting.clickSlot state.inventory state.mouseItem 13
      state := { state with inventory := click.inventory, mouseItem := click.mouseItem }
      state := (state.shiftStorage 12 true).getD state
    | "shift_chest" => state := (state.shiftStorage 0 false).getD state
    | "click_move" =>
      for (fromSlot, toSlot) in [(14, 2), (12, 1)] do
        let click := OriginalCrafting.clickSlot state.inventory state.mouseItem fromSlot
        state := { state with inventory := click.inventory, mouseItem := click.mouseItem }
        let click := OriginalCrafting.clickSlot state.openStorageItems.get! state.mouseItem toSlot false
        state := { state.replaceOpenStorage click.inventory with mouseItem := click.mouseItem }
    | "right_click" =>
      for _ in [:2] do
        let slots := state.openStorageItems.get!
        let (slot, mouseItem) := (OriginalStorage.splitOne slots[0]! state.mouseItem).get!
        state := { state.replaceOpenStorage (slots.set! 0 slot) with mouseItem }
    | name => throw (IO.userError s!"Unknown test {name}")
    let current := state.openStorageItems.get!
    let expected := inventoryOf 40 test.afterContainer
    if current != expected then
      throw (IO.userError s!"{test.name}: chest expected {repr expected}; actual {repr current}")
    let expected := inventoryOf 50 test.afterInventory
    if state.inventory != expected then
      throw (IO.userError s!"{test.name}: inventory expected {repr expected}; actual {repr state.inventory}")
    let current := state.mouseItem.map (fun s => (s.item, s.count, s.prefixId)) |>.getD (0,0,0)
    if current != test.afterMouse then throw (IO.userError s!"{test.name}: mouse was {repr current}")
    IO.println s!"{test.name}: all 90 slots and mouse match the native snapshots"
