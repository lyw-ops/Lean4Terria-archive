import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected source and destination world.")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile source))
  let chestRecords ← IO.ofExcept archive.readChests
  let (x, y) := (archive.terrain.header.spawnX, archive.terrain.header.spawnY)
  let mut terrain := archive.terrain
  for xx in [x - 28:x + 29] do
    for yy in [y - 24:y + 7] do
      let side := ((xx == x - 3 || xx == x + 3) && yy + 4 ≥ y) ||
        (xx ≥ x - 3 && xx ≤ x + 3 && yy + 4 == y)
      let tile : Tile := if yy < y && !side then {} else { id := some 1 }
      terrain := (terrain.replaceTile xx yy tile).getD terrain
  let kept := chestRecords.filter fun c =>
    !(x - 28 ≤ c.x.toNat && c.x.toNat < x + 29 && y - 24 ≤ c.y.toNat && c.y.toNat < y + 7)
  archive.exportCopy terrain destination (some kept)
  IO.println s!"Player spawn ({x}, {y}), slime stand ({x+1}, {y})."
