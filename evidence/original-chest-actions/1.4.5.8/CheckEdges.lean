import Lean4Terria.OriginalStorage
open Lean4Terria
open OriginalStorage (Action)
open OriginalItems (Inventory)

private abbrev Slot := Nat × UInt16 × Nat × UInt8 × Bool

private def slotsOf (count : Nat) (data : List Slot) : Inventory :=
  data.foldl (fun slots (index, id, count, affix, favorite) =>
    slots.set! index (some ⟨id, count, affix, favorite⟩)) (Array.replicate count none)

private def check (name : String) (action : Action) (personal : Bool)
    (before expected : List Slot × List Slot) : IO Unit := do
  let got := OriginalStorage.apply action (slotsOf 58 before.1) (slotsOf 40 before.2) personal
  if got != (slotsOf 58 expected.1, slotsOf 40 expected.2) then
    throw (IO.userError s!"{name}: {repr got}")
  IO.println s!"{name}: both complete native slot arrays match."

def main : IO Unit := do
  check "personal_quick" .quickStack true
    ([(0, 9, 7, 0, false), (10, 9, 5, 0, false), (11, 9, 6, 0, false), (50, 9, 4, 0, false), (51, 71, 80, 0, false)], [(1, 9, 9993, 0, false), (3, 71, 34, 0, false)])
    ([(0, 9, 7, 0, false)], [(0, 72, 1, 0, false), (1, 9, 9999, 0, false), (2, 9, 9, 0, false), (3, 71, 14, 0, false)])
  check "world_deposit_coins" .depositAll false
    ([(0, 71, 15, 0, false), (11, 9, 7, 0, false), (50, 72, 68, 0, false), (53, 73, 2, 0, true)], [(1, 72, 32, 0, false), (3, 71, 90, 0, false), (5, 8, 2, 0, false)])
    ([(53, 73, 2, 0, true)], [(0, 73, 1, 0, false), (1, 72, 1, 0, false), (2, 9, 7, 0, false), (3, 71, 5, 0, false), (5, 8, 2, 0, false)])
  check "world_loot_ammo_coins" .lootAll false
    ([(53, 71, 99, 0, false), (55, 40, 9998, 0, false)], [(0, 23, 5, 0, false), (1, 40, 3, 0, false), (2, 71, 55, 0, false), (3, 8, 4, 0, false)])
    ([(0, 8, 4, 0, false), (49, 23, 5, 0, false), (52, 71, 54, 0, false), (53, 72, 1, 0, false), (54, 40, 2, 0, false), (55, 40, 9999, 0, false)], [])
