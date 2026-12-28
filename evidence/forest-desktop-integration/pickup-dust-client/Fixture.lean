import Lean4Terria.OriginalPlayerFile

/-! GUI fixture for the SelectedItemState / scene-clock acceptance: the original-created test
character with a declared hotbar (pickaxe, wooden sword, Water Candle) and two more candles in
the main inventory. No buffs; 500 life. Written by the normal character encoder. -/

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "source.plain destination.plain")
  let a ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile source)).mapError IO.userError)
  let item (id : UInt16) (count : Nat := 1) := some (OriginalItems.Stack.ofItem id count)
  let inventory := (Array.replicate a.inventory.size none : OriginalItems.Inventory)
    |>.set! 0 (item 3509) |>.set! 1 (item 24) |>.set! 2 (item 148) |>.set! 3 (item 2 50) |>.set! 4 (item 8 20) |>.set! 5 (item 94 10)
    |>.set! 6 (item 196) |>.set! 7 (item 9 50) |>.set! 8 (item 3117) |>.set! 9 (item 5322)
    |>.set! 10 (item 36 3)
  let health := { a.health with
    statLife := 500, statLifeMax := 500, statLifeMax2 := 500, dead := false, respawnTimer := 0
    buffType := Array.replicate 44 0, buffTime := Array.replicate 44 0 }
  let bytes ← IO.ofExcept ((a.encodePlain inventory none a.coinAndAmmo a.banks (some health)).mapError IO.userError)
  let checked ← IO.ofExcept ((OriginalPlayerFile.decodePlain bytes).mapError IO.userError)
  let ids := (checked.inventory.zipIdx.filterMap fun (slot, i) => slot.map fun s => (i, s.item.toNat, s.count))
  IO.FS.writeBinFile destination bytes
  IO.println s!"Selected/clock GUI fixture: {ids}; health {checked.health.statLife}/{checked.health.statLifeMax}; buffs {checked.health.buffType.filter (· != 0)}"
