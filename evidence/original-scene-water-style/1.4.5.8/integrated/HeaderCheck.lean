import Lean4Terria.OriginalWorld

open Lean4Terria OriginalWorld

def main (paths : List String) : IO Unit := do
  for path in paths do
    let terrain ← IO.ofExcept ((decode (← IO.FS.readBinFile path)).mapError IO.userError)
    let h := terrain.header
    let fields := h.treeX.toList.map toString ++ h.treeBackgrounds.toList.map toString ++
      [toString h.infectedSeed, toString h.bloodMoon, toString h.dayTime]
    IO.println (String.intercalate " " fields)
