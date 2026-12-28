import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalSession

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected source and destination")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  let x0 := terrain.header.spawnX
  let floor := terrain.header.spawnY
  for x in [x0 - 22:x0 + 24] do
    let leftPool := x0 - 14 ≤ x && x ≤ x0 - 5
    let rightPool := x0 + 5 ≤ x && x ≤ x0 + 14
    for y in [floor - 6:floor + 9] do
      let tile : Tile := if y < floor then {}
        else if (leftPool || rightPool) && y < floor + 5 then
          if x == x0 + 10 && y == floor + 4 then { id := some 7 }
          else { liquid := some ⟨if leftPool then .honey else .water, 255⟩ }
        else { id := some 1 }
      terrain := (terrain.replaceTile x y tile).getD terrain
  let chests := chests.filter fun c =>
    !(x0 - 22 ≤ c.x.toNat && c.x.toNat < x0 + 24 &&
      floor - 6 ≤ c.y.toNat && c.y.toNat < floor + 9)
  archive.exportCopy terrain dst (some chests)
  let state ← IO.ofExcept ((OriginalSession.startWithLiquids terrain (UnifiedRandom.seed 1)).mapError IO.userError)
  IO.println s!"spawn {x0},{floor} => {repr state.player.body.position}; copper {x0+10},{floor+4}"
