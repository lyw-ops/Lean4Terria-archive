import Lean4Terria.OriginalBankMining

open Lean4Terria
open OriginalWorld

def main (args : List String) : IO Unit := do
  let [source, destination] := args | throw (IO.userError "Expected input and output world paths")
  let archive ← IO.ofExcept ((decodeArchive (← IO.FS.readBinFile ⟨source⟩)).mapError IO.userError)
  let mut terrain := archive.terrain
  for (left, top, width, height, id) in #[(2056,292,3,4,463),(2060,294,2,2,97)] do
    for dx in [:width] do
      for dy in [:height] do
        let x := left + dx
        let y := top + dy
        let some base := terrain.tile? x y | throw (IO.userError s!"Missing {x}, {y}")
        unless base.id.all (fun id => id == 491 || id == 29 || id == 18) do
          throw (IO.userError s!"Unexpected block at {x}, {y}")
        let tile := { OriginalMining.clearGround base with
          id := some id, frame := some (18 * Int.ofNat dx, 18 * Int.ofNat dy) }
        let some next := terrain.replaceTile x y tile | throw (IO.userError "Cannot place fixture")
        terrain := next
  let support := (terrain.tile? 2057 296).bind (·.id)
  IO.println s!"Forge support before mining: {support}"
  let output ← IO.ofExcept ((archive.encode terrain).mapError IO.userError)
  IO.FS.writeBinFile ⟨destination⟩ output
