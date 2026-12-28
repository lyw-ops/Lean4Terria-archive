import Lean4Terria.OriginalSession

open Lean4Terria

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected dry dungeon world")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile path)).mapError IO.userError)
  let base ← IO.ofExcept ((OriginalSession.start archive.terrain).mapError IO.userError)
  let combat := base.combat.loadNpcs (← IO.ofExcept (archive.readNpcs.mapError IO.userError))
  let h := archive.terrain.header
  let world : OriginalGreenSlime.World := {
    grid := OriginalCollision.Grid.ofTerrain archive.terrain OriginalTileRules.collision,
    worldSurface := h.surface, rockLayer := h.rockLayer }
  for seed in [10:100] do
    let terrain := { archive.terrain with header.seed := toString seed }
    let mut forest := OriginalForest.start terrain combat base.player.body ⟨35, 5, 4, 3, 6⟩
    for frame in [:800] do
      let (next, npcs) := forest.spawn terrain world base.player.body false 24 combat
      forest := next
      if npcs.actors.any (fun a => a.darkCaster?.isSome) then
        IO.println s!"First natural spawn is Dark Caster, seed {seed}, phase {frame+1}, player {repr base.player.body.position}"
        IO.FS.writeFile ".lake/original-dark-caster/integration/seed.txt" (toString seed)
        return
      if npcs.actors.size != combat.actors.size then break
  throw (IO.userError "No early caster seed found")
