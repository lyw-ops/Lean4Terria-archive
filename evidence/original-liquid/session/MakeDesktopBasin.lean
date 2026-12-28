import Lean4Terria.OriginalMining

open Lean4Terria
open OriginalWorld

def main (args : List String) : IO Unit := do
  let [file, output] := args | throw (IO.userError "Expected input and output world")
  let archive ← IO.ofExcept ((decodeArchive (← IO.FS.readBinFile ⟨file⟩)).mapError IO.userError)
  let mut terrain := archive.terrain
  for x in [2052:2063] do
    for y in [291:297] do
      let some tile := terrain.tile? x y | throw (IO.userError "Incomplete fixture")
      let solid := x == 2052 || x == 2057 || x == 2062 || y == 296 || (x > 2057 && y == 295)
      let liquid := if x > 2057 && x < 2062 && y < 295 then
          some ({ kind := .water, amount := 255 } : Liquid)
        else none
      let tile := { OriginalMining.clearGround tile with
        id := if solid then some 1 else none
        liquid }
      let some next := terrain.replaceTile x y tile | throw (IO.userError "Could not edit fixture")
      terrain := next
  let outputBytes ← IO.ofExcept ((archive.encode terrain).mapError IO.userError)
  IO.FS.writeBinFile ⟨output⟩ outputBytes
