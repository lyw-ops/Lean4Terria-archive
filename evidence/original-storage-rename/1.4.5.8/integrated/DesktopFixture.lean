import Lean4Terria.OriginalWorldExport

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected an input world and an output path")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile source))
  let mut chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let x := terrain.header.spawnX
  let y := terrain.header.spawnY - 2
  for (left, id, width, name) in [(x + 3, (21 : UInt16), 2, "旧藏"), (x - 5, 88, 3, "梳妆台")] do
    for dx in [:width] do
      for dy in [:2] do
        let tile : Tile := { id := some id, frame := some (18 * dx, 18 * dy) }
        terrain := (terrain.replaceTile (left + dx) (y + dy) tile).getD terrain
    let items : Array (Option ChestItem) := (Array.replicate 40 none).set! 0
      (some { typeId := 3509, count := 1, prefixId := 38 })
    let chest : Chest := { x := left, y, items, name }
    IO.println s!"slot {chests.size}: {id} at ({left},{y}), name {name}"
    chests := chests.push chest
  archive.exportCopy terrain destination (some chests)
