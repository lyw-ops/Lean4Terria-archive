import Lean4Terria.OriginalWorld

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected the source and destination .wld")
  let archive ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile source)
  let header := archive.terrain.header
  let y := header.spawnY
  let mut terrain := archive.terrain
  for x in [header.spawnX-95:header.spawnX+96] do
    for row in [y-54:y] do
      terrain := (terrain.replaceTile x row {}).getD terrain
    for row in [y:y+10] do
      let tile : Tile := { id := some (if row == y then 2 else 0) }
      terrain := (terrain.replaceTile x row tile).getD terrain
  IO.FS.writeBinFile destination (← IO.ofExcept <| archive.encode terrain)
