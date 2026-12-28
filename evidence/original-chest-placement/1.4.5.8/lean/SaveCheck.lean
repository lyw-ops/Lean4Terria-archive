import Lean4Terria.OriginalChestMining

/-! Save / reopen through the compact `.wld` chest records.

1. Read `native/work/chest_world_saved.wld` (vanilla saved it after placing chests in slots 174 and
   175, filling 175 with two prefixed items and Wood, and destroying 174) with
   `OriginalWorld.decodeArchive` / `readChests`; `OriginalChestMining.ofRecords` must give what the
   vanilla reload reported: the filled chest in slot 174, first free slot 175.
2. Place a new chest at (2060, 295) with `OriginalChestMining.place` (expected slot 175), encode with
   `Archive.encode terrain (some chests)` → `native/work/lean_add.wld`.
3. From that state destroy the new chest (`destroy` + clearing its four cells, as `KillTile` would),
   leaving a tombstone in slot 175, and encode → `native/work/lean_delete.wld`.
`native/verify_lean_saves.py` then loads both files in vanilla. Expectations go to
`native/work/lean_save_expect.json`. -/

open Lean4Terria
open OriginalWorld (Chest ChestItem)

def describe (chest : Chest) : String :=
  let items := chest.items.toList.zipIdx.filterMap fun (s, i) => s.map fun it => s!"{i}:{it.typeId}x{it.count}p{it.prefixId}"
  s!"({chest.x},{chest.y}) {items}"

def main : IO UInt32 := do
  let base := "../native/work/"
  let archive ← IO.ofExcept (OriginalWorld.decodeArchive (← IO.FS.readBinFile (base ++ "chest_world_saved.wld")))
  let records ← IO.ofExcept archive.readChests
  let chests := OriginalChestMining.ofRecords records
  let filled := OriginalChestMining.findChest chests 2053 294
  let free := OriginalChestMining.firstFree chests 1 1
  IO.println s!"read: {records.size} records, filled chest slot {filled}, first free {free}"
  IO.println s!"      slot 174 = {describe (chests[174]?.getD OriginalChestMining.vacant)}"
  let mut ok := records.size == 175 && filled == some 174 && free == some 175
  let expectItems : Array (Nat × Int × Nat × UInt8) := #[(0, 3507, 1, 1), (1, 3506, 1, 38), (2, 9, 5, 0)]
  for (slot, t, n, p) in expectItems do
    let it := (chests[174]?.bind fun c => c.items[slot]?.join)
    ok := ok && it.any (fun it => it.typeId == t && it.count == n && it.prefixId == p)
  -- 2 add
  let body : OriginalPlayerCollision.Body := { position := ⟨32912, 4694⟩, velocity := ⟨0, 0⟩ }
  let placed := OriginalChestMining.place archive.terrain chests body {} (.ofItem 48) true (some ⟨2060, 295⟩)
  IO.println s!"place: slot {placed.index}, records now {placed.chests.size}"
  ok := ok && placed.index == some 175
  let addBytes ← IO.ofExcept (archive.encode placed.terrain (some placed.chests))
  IO.FS.writeBinFile (base ++ "lean_add.wld") addBytes
  -- 3 delete
  let some (afterDestroy, freed) := OriginalChestMining.destroy placed.chests 2060 294
    | IO.println "destroy refused"; return 1
  let mut terrain := placed.terrain
  for x in [2060:2062] do
    for y in [294:296] do
      let t := (terrain.tile? x y).getD default
      terrain := (terrain.replaceTile x y (OriginalMining.clearGround t)).getD terrain
  IO.println s!"destroy: freed slot {freed}, slot 175 vacant {OriginalChestMining.isVacant (afterDestroy[175]?.getD OriginalChestMining.vacant)}"
  ok := ok && freed == some 175
  let deleteBytes ← IO.ofExcept (archive.encode terrain (some afterDestroy))
  IO.FS.writeBinFile (base ++ "lean_delete.wld") deleteBytes
  IO.FS.writeFile (base ++ "lean_save_expect.json")
    s!"\{\"lean_add.wld\": \{\"records\": 176, \"filled_slot\": 174, \"new_slot\": 175, \"first_free\": 176},
 \"lean_delete.wld\": \{\"records\": 175, \"filled_slot\": 174, \"new_slot\": -1, \"first_free\": 175},
 \"filled_items\": [[0, 3507, 1, 1], [1, 3506, 1, 38], [2, 9, 5, 0]]}"
  IO.println s!"save check (Lean side): {if ok then "OK" else "FAILED"}"
  return if ok then 0 else 1
