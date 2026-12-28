import Lean4Terria.OriginalWorld
open Lean4Terria
def main (args : List String) : IO Unit := do
  let [worldPath, x0, x1, y0, y1] := args | throw (IO.userError "world x0 x1 y0 y1")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  for y in [y0.toNat!:y1.toNat! + 1] do
    let mut line := s!"{y}: "
    for x in [x0.toNat!:x1.toNat! + 1] do
      let cell := match archive.terrain.tile? x y with
        | some t => match t.id with
          | some id => (toString id).pushn ' ' (4 - (toString id).length)
          | none => if t.wall != 0 then "w   " else ".   "
        | none => "?   "
      line := line ++ cell
    IO.println line
