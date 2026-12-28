import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected source and destination world")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chestRecords ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let (x, y) := (terrain.header.spawnX, terrain.header.spawnY)
  for xx in [x - 9:x + 11] do
    for yy in [y - 6:y + 4] do
      let tile : Tile :=
        if yy == y - 1 && (xx == x + 3 || xx == x + 5) then { id := some 1, wall := 4 }
        else if yy == y - 3 && xx == x - 3 then { id := some 19, frame := some (90,0), wall := 4 }
        else if yy < y then {}
        else { id := some 1 }
      terrain := (terrain.replaceTile xx yy tile).getD terrain
  archive.exportCopy terrain dst (some (chestRecords.filter fun c =>
    !(x - 9 ≤ c.x.toNat && c.x.toNat < x + 11 && y - 6 ≤ c.y.toNat && c.y.toNat < y + 4)))
  IO.println s!"spawn ({x},{y})"
  IO.println s!"tap ({x+3},{y-1}), hold ({x+5},{y-1}), platform ({x-3},{y-3})"
