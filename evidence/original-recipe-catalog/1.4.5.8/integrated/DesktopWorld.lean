import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld OriginalItems
open OriginalRecipeCatalog (catalog itemName)

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected source and destination")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let x0 := terrain.header.spawnX
  let y0 := terrain.header.spawnY
  for x in [x0-7:x0+10] do
    for y in [y0-6:y0+4] do
      let tile : Tile := if y ≥ y0 then { id := some 1 }
        else if y + 1 == y0 && (x == x0+2 || x == x0+3) then
          { id := some 18, frame := some ((x - x0 - 2 : Nat) * 18, 0) }
        else {}
      terrain := (terrain.replaceTile x y tile).getD terrain
  let chests := chests.filter fun chest => !(x0-7 ≤ chest.x.toNat && chest.x.toNat < x0+10 &&
    y0-6 ≤ chest.y.toNat && chest.y.toNat < y0+4)
  archive.exportCopy terrain dst (some chests)
  let state ← IO.ofExcept ((OriginalSession.start terrain).mapError IO.userError)
  let inventory : Inventory := (#[2503,23,9,704,3].zip #[2,7,20,6,12]).map
    (fun (id,n) => some (.ofItem id n)) ++ Array.replicate 45 none
  let state := { state with inventory, chests }
  let indices := state.availableRecipes true
  for i in [:indices.size] do
    let index := indices[i]!
    let r := catalog.recipes[index]!
    IO.println s!"{i} (recipe {index}): {itemName r.create}"
