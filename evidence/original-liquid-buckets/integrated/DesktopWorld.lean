import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalMining

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [src,dst] := args | throw (IO.userError "Expected source and destination")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  for x in [2050:2063] do
    for y in [294:298] do
      let part := (terrain.tile? x y).getD default
      let tile := { OriginalMining.clearGround part with liquid := none }
      let tile := if y ≥ 296 || (y == 295 && (#[2050, 2052, 2057, 2059, 2061] : Array Nat).contains x) then
          { tile with id := some 1 }
        else if y == 295 && x == 2051 then { tile with liquid := some ⟨.water, 255⟩ }
        else tile
      terrain := (terrain.replaceTile x y tile).getD terrain
  let chests := chests.filter fun chest => !(2050 ≤ chest.x && chest.x < 2063 && 294 ≤ chest.y && chest.y < 298)
  archive.exportCopy terrain dst (some chests)
