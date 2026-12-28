import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalWorldExport

open Lean4Terria
open OriginalCollision (single)

private def require (test : Bool) (message : String) : IO Unit := do
  unless test do throw (IO.userError message)

private def duel (loaded : OriginalSession.State) (netId : Int) (lethal : Bool) : IO OriginalSession.State := do
  let starter := loaded.player.body.position
  let slot := loaded.combat.firstSpawnSlot.getD 5
  let some enemy := OriginalAngryBones.spawn netId (starter.x.toInt32.toInt + 36)
      (16 * loaded.terrain.header.spawnY) | throw (IO.userError "Missing variant")
  let enemy := if lethal then { enemy with body.life := 1 } else enemy
  let mut state := { loaded with combat := loaded.combat.setActor slot (.angryBones enemy) }
  let aim := some (starter.x + 32, starter.y + 24)
  let origin : OriginalCollision.Vector := ⟨starter.x - 560, starter.y - 352⟩
  let view : OriginalForestGuideArrow.Viewport := ⟨origin, 1120, 704⟩
  let mut sawStock := false
  for tick in [:40] do
    state := state.step {} 0 (tick == 0) none (mouse := aim) (projectileViewport := some view)
    sawStock := sawStock || state.worldItems.any (fun item => item.any (·.stack.item == 154))
  let some target := state.combat.actors[slot]?.bind OriginalCombat.Actor.angryBones? | throw (IO.userError "Lost NPC slot")
  let label := s!"NPC {netId}, lethal {lethal}"
  require (target.body.life < enemy.body.life && target.body.active != lethal)
    s!"{label}, wood sword did not give expected result, life {target.body.life}"
  let banner := state.combat.angryBonesBanner
  require (banner.kills == (if lethal then 50 else 49) && banner.claimable == (if lethal then 1 else 0))
    s!"{label}, incorrect kill/claim progress {repr banner}"
  if lethal then
    for _ in [:45] do
      state := state.step { right := true } 0 false none (projectileViewport := some view)
    require (sawStock || state.inventory.any (fun stack => stack.any (·.item == 154))) s!"{label}, no bone drop"
    require (state.inventory.any (fun stack => stack.any (·.item == 154))) s!"{label}, did not pick up bone"
  return state

def main (args : List String) : IO Unit := do
  let [world, playerPlain, worldOut, playerPlainOut] := args | throw (IO.userError "Expected two input and two output files")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile ⟨world⟩)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile ⟨playerPlain⟩)).mapError IO.userError)
  let seed := UnifiedRandom.seed 42
  let loaded ← IO.ofExcept ((OriginalSession.startArchive archive seed).mapError IO.userError)
  require (loaded.combat.angryBonesBanner.kills == 49 && loaded.combat.angryBonesBanner.claimable == 0)
    "Wrong kill count on startArchive"
  let loaded := { loaded with forest := none, liquids := none, inventory := player.inventory, coinAndAmmo := player.coinAndAmmo }
  let mut last := loaded
  for variant in #[31, 294, 295, 296, -13, -14] do
    discard <| duel loaded variant false
    last ← duel loaded variant true
  let bones := last.inventory.foldl (fun total slot => total + (slot.filter (·.item == 154)).elim 0 (·.count)) 0
  archive.exportCopy last.terrain ⟨worldOut⟩ (progress := last.saveProgress)
  let plain ← IO.ofExcept ((player.encodePlain last.inventory (coinAndAmmo := last.coinAndAmmo)
      (health := some last.health)).mapError IO.userError)
  IO.FS.writeBinFile ⟨playerPlainOut⟩ plain
  IO.println s!"PASS 12 wooden sword sessions over 6 net IDs, including six bone pickups and six 49→50 tallies. Final character has {bones} bone(s)."
