import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected source and destination world filenames")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile source))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let (sx, sy) := (terrain.header.spawnX, terrain.header.spawnY)
  for x in [sx - 18:sx + 19] do
    for y in [sy - 11:sy + 5] do
      let solid := y ≥ sy || x == sx - 18 || x == sx + 18
      let tile : Tile := if solid then { id := some 1 } else {}
      terrain := (terrain.replaceTile x y tile).getD terrain
  archive.exportCopy terrain destination (some (chests.filter fun c =>
    !(sx - 18 ≤ c.x.toNat && c.x.toNat ≤ sx + 18 && sy - 11 ≤ c.y.toNat && c.y.toNat < sy + 5)))
  IO.println s!"dry platform at ({sx},{sy})"
