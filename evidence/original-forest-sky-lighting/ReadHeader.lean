import Lean4Terria.OriginalWorld

open Lean4Terria OriginalWorld

def main (args : List String) : IO Unit := do
  let [world, output] := args | throw (IO.userError "Expected native world and output paths")
  let archive ← IO.ofExcept <| decodeArchive (← IO.FS.readBinFile world)
  let header := archive.terrain.header
  IO.FS.writeFile output s!"{header.width}\n{header.surface}\n{header.moonPhase}\n"
