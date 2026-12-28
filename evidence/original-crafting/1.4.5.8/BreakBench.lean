import Lean4Terria.OriginalSession

open Lean4Terria
open OriginalMining (Cell)

def main (args : List String) : IO Unit := do
  let world ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let start ← IO.ofExcept ((OriginalSession.start world).mapError IO.userError)
  for x in #[2051, 2052] do
    let cell : Cell := ⟨x, 295⟩
    let mut state := start
    let mut frames := #[]
    for i in [:36] do
      let (next, drop) := state.useCopperPick true (some cell)
      if drop.isSome then frames := frames.push (i + 1, drop)
      state := next
    unless frames == #[(31, some 36)] && #[2051, 2052].all
        (fun x => (state.terrain.tile? x 295).any (·.id.isNone)) do
      throw (IO.userError s!"Workbench break at {x}: {repr frames}")
    IO.println s!"Workbench hit at ({x}, 295): both tiles removed, one drop of item 36 on frame 31"
