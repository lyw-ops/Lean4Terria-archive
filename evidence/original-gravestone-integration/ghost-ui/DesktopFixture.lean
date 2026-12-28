import Lean4Terria.OriginalWorld

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected the source and destination .wld")
  let archive ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile source)
  let header := archive.terrain.header
  IO.println s!"seed {header.seed} width {header.width} height {header.height} spawn {header.spawnX},{header.spawnY}"
  let y := header.spawnY
  let mut terrain := archive.terrain
  for x in [header.spawnX-86:header.spawnX+87] do
    for h in [y-54:y] do
      terrain := (terrain.replaceTile x h {}).getD terrain
    for h in [y:y+10] do
      terrain := (terrain.replaceTile x h { id := some 1 }).getD terrain
  let mut signs : Array Sign := #[]
  for i in [:23] do
    let x := header.spawnX - 23 + 2 * i
    signs := signs.push { x, y := y-2, text := s!"Ghost test {i+1}" }
    for dx in [:2] do
      for dy in [:2] do
        let tile : Tile := { id := some 85, frame := some (36 * (i % 11) + 18*dx, 18*dy) }
        terrain := (terrain.replaceTile (x+dx) (y-2+dy) tile).getD terrain
  IO.FS.writeBinFile destination (← IO.ofExcept <| archive.encode terrain (signs := some signs))
