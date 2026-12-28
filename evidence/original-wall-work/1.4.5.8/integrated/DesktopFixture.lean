import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected source world and fixture path")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile source))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let (spawnX, floor) := (terrain.header.spawnX, terrain.header.spawnY)
  for x in [spawnX - 8:spawnX + 10] do
    for y in [floor - 6:floor + 4] do
      let mut tile : Tile := if y < floor then {} else { id := some 1 }
      if x == spawnX + 5 && y == floor - 2 then
        tile := { wall := 2, wallPaint := 6, fullbrightWall := true }
      if x == spawnX + 5 && y == floor - 1 then tile := { id := some 1 }
      terrain := (terrain.replaceTile x y tile).getD terrain
  archive.exportCopy terrain destination (some (chests.filter fun c =>
    !(spawnX - 8 ≤ c.x.toNat && c.x.toNat < spawnX + 10 &&
      floor - 6 ≤ c.y.toNat && c.y.toNat < floor + 4)))
  IO.println s!"spawn ({spawnX}, {floor}), place ({spawnX+4}, {floor-1}) and ({spawnX+4}, {floor-2}), replace ({spawnX+5}, {floor-2})"
