import Lean4Terria.OriginalWorldExport
import Lean4Terria.OriginalMining

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "Expected input and output paths")
  let archive ← IO.ofExcept (decodeArchive (← IO.FS.readBinFile src))
  let chests ← IO.ofExcept archive.readChests
  let mut terrain := archive.terrain
  for x in [2050:2067] do
    for y in [287:298] do
      let some tile := terrain.tile? x y | throw (IO.userError "Fixture outside world")
      let tile := OriginalMining.clearGround tile
      let tile := if y ≥ 296 then { tile with id := some 0 }
        else if 2052 ≤ x && x ≤ 2053 && y ≥ 294 then
          { tile with id := some 21, frame := some (72 + (x - 2052 : Nat) * 18, (y - 294 : Nat) * 18) }
        else tile
      terrain := (terrain.replaceTile x y tile).getD terrain
  let chests := chests.filter fun chest => !(2050 ≤ chest.x && chest.x < 2067 && 287 ≤ chest.y && chest.y < 298)
  let chests := chests.push { x := 2052, y := 294, name := "", items := Array.replicate 40 none }
  archive.exportCopy terrain dst (some chests)
