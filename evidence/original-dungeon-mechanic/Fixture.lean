import Lean4Terria.OriginalSession
import Lean4Terria.OriginalWorldExport

open Lean4Terria

private def corridor (terrain : OriginalWorld.Terrain) : OriginalWorld.Terrain := Id.run do
  let h := terrain.header
  let mut columns := terrain.columns
  let first := h.spawnY - 116
  let last := h.spawnY + 120
  let air : OriginalWorld.Tile := { wall := 7 }
  let floor : OriginalWorld.Tile := { id := some 41, wall := 7 }
  for x in [h.spawnX - 118:h.spawnX + 119] do
    let original := columns[x]!
    let top := original.filter (·.endY < first)
    let edge := (terrain.tile? x (first - 1)).getD {}
    let below := original.filter (·.endY > last)
    let column := (top.push ⟨first, edge⟩).push ⟨h.spawnY, air⟩ |>.push ⟨last, floor⟩
    columns := columns.set! x (column ++ below)
  return { terrain with columns }

def main (args : List String) : IO Unit := do
  let [input, output] := args | throw (IO.userError "Expected seed 42 victory input and fixture output")
  let original ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨input⟩)).mapError IO.userError)
  let terrain := corridor original.terrain
  let header := terrain.header
  unless header.downedSkeletron && !header.savedMechanic && header.spawnX == 3502 && header.spawnY == 456 do
    throw (IO.userError "Expected the unrescued post-Skeletron private seed 42 save")
  let state ← IO.ofExcept ((OriginalSession.start terrain).mapError IO.userError)
  let combat := state.combat.loadNpcs (← IO.ofExcept (original.readNpcs.mapError IO.userError))
  let body := state.player.body
  let mut forest := OriginalForest.start terrain combat body ⟨35, 5, 4, 3, 6⟩
  let grid := OriginalCollision.Grid.ofTerrain terrain OriginalTileRules.collision
  let world : OriginalGreenSlime.World := { grid, worldSurface := header.surface, rockLayer := header.rockLayer }
  unless (forest.playerFlags.lookup "ZoneDungeon").getD false do throw (IO.userError "Not a dungeon")
  for phase in [:2500] do
    let (next, actors) := forest.spawn terrain world body false OriginalItems.copperPickaxe combat
    forest := next
    if let some bound := actors.actors.findSome? OriginalCombat.Actor.boundMechanic? then
      IO.println s!"Boss flag true. Mechanic naturally selected at phase {phase + 1}. Player {repr body.position}, bound {repr bound.body.position}"
      original.exportCopy terrain ⟨output⟩
      return
  throw (IO.userError "No bound mechanic selected with this dry test terrain")
