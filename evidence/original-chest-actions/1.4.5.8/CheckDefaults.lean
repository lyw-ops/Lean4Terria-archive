import Lean4Terria.OriginalItemStats
open Lean4Terria.OriginalItemStats

def main (args : List String) : IO Unit := do
  let data ← IO.FS.readFile ⟨args[0]!⟩
  let mut verified := 0
  for line in data.splitOn "\n" do
    if line.isEmpty then continue
    let [id, limit, single, ammo, auto] := (line.splitOn "\t").filterMap (·.toNat?)
      | throw (IO.userError s!"Malformed item data {line}")
    let item := id.toUInt16
    if maxStack item != limit || onlyNeedOneInInventory item != (single == 1) ||
        fitsAmmoSlot item != (ammo == 1) || autoFillAmmoSlot item != (auto == 1) then
      throw (IO.userError s!"Native storage properties differ for {id}")
    verified := verified + 1
  IO.println s!"{verified} native item defaults match for max stack, favorite stacking, ammo eligibility and auto-fill."
