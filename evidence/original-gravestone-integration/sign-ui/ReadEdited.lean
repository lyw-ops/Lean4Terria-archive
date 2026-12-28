import Lean4Terria.OriginalWorld

open Lean4Terria.OriginalWorld

def main (args : List String) : IO Unit := do
  let [sourcePath, editedPath, minedPath] := args | throw (IO.userError "Expected the three desktop worlds")
  let load (path : String) : IO Archive := do
    IO.ofExcept (decodeArchive (← IO.FS.readBinFile path))
  let source ← load sourcePath
  let edited ← load editedPath
  let mined ← load minedPath
  let sourceSigns ← IO.ofExcept source.readSigns
  let editedSigns ← IO.ofExcept edited.readSigns
  let minedSigns ← IO.ofExcept mined.readSigns
  let some sign := sourceSigns[0]? | throw (IO.userError "Missing starting inscription")
  unless editedSigns == #[{ sign with text := sign.text ++ "\n" }] && minedSigns.isEmpty do
    throw (IO.userError "Sign editing or removal diverged")
  for x in [sign.x.toNat:sign.x.toNat + 2] do
    for y in [sign.y.toNat:sign.y.toNat + 2] do
      unless source.terrain.tile? x y == edited.terrain.tile? x y &&
          (mined.terrain.tile? x y).any (·.id.isNone) do
        throw (IO.userError s!"Gravestone tile {x},{y} diverged")
  IO.println "Lean read the added line feed and all four removed gravestone tiles."
