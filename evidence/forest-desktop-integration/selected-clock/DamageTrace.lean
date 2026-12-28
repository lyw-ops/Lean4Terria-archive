import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile

/-! Headless trace of the GUI fixture through the client entry: idle player, one draw per update.
Prints every tick on which life changes, with its health events and the active NPC slots. -/
open Lean4Terria

def main (args : List String) : IO Unit := do
  let [worldPath, playerPath, ticksText, modeText] := args | throw (IO.userError "world plain ticks client|declared")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile worldPath)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile playerPath)).mapError IO.userError)
  let state ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed 42) (some 7)).mapError IO.userError)
  let now ← OriginalPlayerFile.savedTimeNow
  let mut state : OriginalSession.State := { state with
    health := player.enterWorld now, inventory := player.inventory, coinAndAmmo := player.coinAndAmmo }
  let client := modeText == "client"
  if client then state := state.enterClient
  let camera (s : OriginalSession.State) : OriginalSession.SceneCamera :=
    let p := s.player.body.position
    { position := (p.x - 550, p.y - 331), size := (1120, 704) }
  let mut life := state.health.statLife
  IO.println s!"start life {life} position {state.player.body.position.x},{state.player.body.position.y}"
  for tick in [1:ticksText.toNat! + 1] do
    if client then
      state := state.drawLighting (camera state)
      state := state.stepClient {} { camera := some (camera state) } none {}
        (projectileViewport := some ⟨⟨(camera state).position.1, (camera state).position.2⟩, 1120, 704⟩)
    else
      state := state.step {} 0 false none
        (projectileViewport := some ⟨⟨(camera state).position.1, (camera state).position.2⟩, 1120, 704⟩)
    if state.health.statLife != life || !state.healthEvents.isEmpty then
      let actors := state.combat.actors.zipIdx.filterMap fun (a, i) =>
        if a.active then some (i, a.typeId) else none
      IO.println s!"tick {tick}: life {life} -> {state.health.statLife}, events {repr state.healthEvents}, pos {state.player.body.position.x},{state.player.body.position.y}, actors {actors}, buffs {state.health.buffType.filter (· != 0)}, boundary {repr state.combat.npcBoundary} stopped {repr (state.forest.bind (·.stopped))}"
      life := state.health.statLife
  IO.println s!"end life {state.health.statLife}"
