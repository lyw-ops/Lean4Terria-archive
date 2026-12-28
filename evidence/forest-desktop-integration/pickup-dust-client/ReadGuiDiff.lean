import Lean4Terria.OriginalWorld
open Lean4Terria

def main (args : List String) : IO Unit := do
  let [source,changed] := args | throw (IO.userError "Input.wld After.wld")
  let a ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile source)).mapError IO.userError)
  let b ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile changed)).mapError IO.userError)
  IO.println s!"spawn {a.header.spawnX},{a.header.spawnY}; size {a.header.width}x{a.header.height}"
  for x in [:a.header.width] do
    if a.columns[x]! == b.columns[x]! then continue
    for y in [:a.header.height] do
      let before := a.tile? x y
      let after := b.tile? x y
      if before != after then
        IO.println s!"{x},{y}: {repr before} -> {repr after}"
