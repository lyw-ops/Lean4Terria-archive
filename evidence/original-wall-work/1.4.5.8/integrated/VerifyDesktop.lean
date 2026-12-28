import Lean4Terria.OriginalWorld

open Lean4Terria.OriginalWorld

def loadTerrain (path : String) : IO Terrain := do
  IO.ofExcept (decode (← IO.FS.readBinFile path))

def main (files : List String) : IO Unit := do
  let [input, mid, final] := files | throw (IO.userError "Expected input, intermediate and final world paths")
  let before ← loadTerrain input
  let interim ← loadTerrain mid
  let after ← loadTerrain final
  let painted := (before.tile? 2107 305).getD default
  let swapped := (interim.tile? 2107 305).getD default
  let hammered := (after.tile? 2107 305).getD default
  unless painted.wall == 2 && painted.wallPaint == 6 && painted.fullbrightWall && !painted.invisibleWall do
    throw (IO.userError s!"Input at (2107,305): {repr painted}")
  unless swapped.wall == 1 && swapped.wallPaint == 0 && !swapped.fullbrightWall && !swapped.invisibleWall do
    throw (IO.userError s!"Replaced at (2107,305): {repr swapped}")
  unless hammered.wall == 0 && hammered.wallPaint == 0 && !hammered.fullbrightWall && !hammered.invisibleWall do
    throw (IO.userError s!"Hammered at (2107,305): {repr hammered}")
  unless (after.tile? 2106 305).any (·.wall == 1) && (after.tile? 2106 306).any (·.wall == 4) &&
      (after.tile? 2107 306).any (·.id == some 1) do
    throw (IO.userError "Unexpected final wall composition or missing stone floor")
  IO.println "Fixture has natural Dirt Wall with paint 6 and fullbright; intermediate Stone Wall has no paint/coatings; final hammer entry is empty."
  IO.println "Final Stone Wall and Wood Wall are both present, and the neighbouring foreground stone was retained."
