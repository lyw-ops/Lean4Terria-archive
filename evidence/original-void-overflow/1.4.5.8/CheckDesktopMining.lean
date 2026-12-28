import Lean4Terria.OriginalSession

open Lean4Terria

def main (args : List String) : IO Unit := do
  let w ← IO.ofExcept ((OriginalWorld.decode (← IO.FS.readBinFile ⟨args[0]!⟩)).mapError IO.userError)
  let start ← IO.ofExcept ((OriginalSession.start w).mapError IO.userError)
  let mut state := start
  for _ in [:60] do state := state.step {} 1 false none
  for (x, y) in #[(2055,291),(2056,291)] do
    let id := state.terrain.tile? x y |>.bind (·.id)
    let dx := (x : Int) * 16 - (state.player.body.position.x.toInt32.toInt + 10 - 560)
    let dy := (y : Int) * 16 - (state.player.body.position.y.toInt32.toInt + 21 - 352)
    let within := OriginalMining.inToolRange state.player.body ⟨x,y⟩ 5 3 (-1)
    for _ in [:60] do state := state.step {} 1 true (some ⟨x,y⟩)
    let mined := (state.terrain.tile? x y).all (·.id.isNone)
    IO.println s!"{x},{y} at logical {dx},{dy}: tile {repr id}, within {within}, mined {mined}"
    if !mined then throw (IO.userError "The desktop fixture is obstructed.")
