import Lean4Terria.OriginalSession

open Lean4Terria

def main (args : List String) : IO Unit := do
  for path in args do
    let terrain ← IO.ofExcept (OriginalWorld.decode (← IO.FS.readBinFile path))
    let state ← IO.ofExcept (OriginalSession.start terrain)
    let expected := !path.endsWith "stars-day.wld"
    let day := !path.endsWith "stars-night.wld"
    let remix := path.endsWith "stars-remix.wld"
    unless terrain.header.dayTime == day && terrain.header.remixWorld == remix do
      throw (IO.userError s!"Unexpected world flags in {path}")
    let state := { state with inventory := state.inventory.set! 0 (some (.ofItem 75)), throwRelease := true }
    let req : OriginalSession.ThrowInput := ⟨{ controlThrow := true }, 0⟩
    let state := state.step {} 0 false none false none (some req)
    let active := state.worldItems[0]?.join.isSome
    unless active == expected && state.throwStarted && state.inventory[0]?.join.isNone do
      throw (IO.userError s!"Unexpected throw: {path}, active={active}")
    IO.println s!"{path}: Lean active after item phase={active}"
