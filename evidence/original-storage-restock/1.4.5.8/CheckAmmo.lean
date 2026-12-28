import Lean.Data.Json
import Lean4Terria.OriginalItemStats

open Lean Lean4Terria.OriginalItemStats

def main (args : List String) : IO Unit := do
  let fixture ← IO.ofExcept (Json.parse (← IO.FS.readFile ⟨args[0]!⟩))
  let rows ← IO.ofExcept fixture.getArr?
  for row in rows do
    let row ← IO.ofExcept row.getArr?
    let id ← IO.ofExcept row[0]!.getNat?
    let ammo ← IO.ofExcept row[1]!.getInt?
    if hasAmmoType id.toUInt16 != (ammo != 0) then throw (IO.userError s!"Ammo flag differs for {id}")
  IO.println s!"{rows.size} native Item.ammo flags match."
