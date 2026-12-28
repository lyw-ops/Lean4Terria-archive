import Lean4Terria.OriginalSession

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Expected world")
  let archive ← IO.ofExcept <| OriginalWorld.decodeArchive (← IO.FS.readBinFile path)
  let state ← IO.ofExcept <| OriginalSession.startArchive archive (UnifiedRandom.seed 20261117)
   
  let grid := OriginalCollision.Grid.ofTerrain state.terrain OriginalTileRules.collision
  let w : OriginalGreenSlime.World := {
    grid, worldSurface := state.terrain.header.surface, rockLayer := state.terrain.header.rockLayer }
  let some forest := state.forest | throw (IO.userError "Expected forest")
  for seed in [10:100] do
    let mut forest := { forest with spawnRandom := OriginalForestSpawn.Rng.seed seed }
    for _ in [:600] do
      forest := (forest.spawn state.terrain w state.player.body false 0 3509 {} state.combat).1
      if let some (.spawned [(-3,x,y)]) := forest.lastSpawn then
        IO.println s!"seed {seed} tick {forest.tick} at ({x},{y})"
        break
      if forest.stopped.isSome then break
      forest := forest.advanceTime state.terrain.header 100 1
