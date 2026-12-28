import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalWorldExport

open Lean4Terria

private def need (test : Bool) (message : String) : IO Unit := do
  unless test do throw (IO.userError message)

private def duel (loaded : OriginalSession.State) (kind : Int) (lethal : Bool) : IO OriginalSession.State := do
  let origin := loaded.player.body.position
  let some npc := OriginalDarkCaster.spawn kind (origin.x.toInt32.toInt + 36) (16 * loaded.terrain.header.spawnY)
    | throw (IO.userError "Unknown caster enemy")
  let npc := if lethal then { npc with body.life := 1 } else npc
  let slot := loaded.combat.firstSpawnSlot.getD 5
  let mut state := { loaded with combat := loaded.combat.setActor slot (.darkCaster npc) }
  let view : OriginalForestGuideArrow.Viewport := ⟨⟨origin.x - 560, origin.y - 352⟩, 1120, 704⟩
  let mut hitClock := false
  let mut sawBone := false
  for tick in [:20] do
    state := state.step {} 0 (tick == 0) none (mouse := some (origin.x + 32, origin.y + 24))
      (projectileViewport := some view)
    if let some enemy := state.combat.actors[slot]?.bind OriginalCombat.Actor.darkCaster? then
      hitClock := hitClock || (enemy.body.ai0 > 400 && enemy.body.ai0 < 450)
    sawBone := sawBone || state.worldItems.any (fun item => item.any (·.stack.item == 154))
  let some after := state.combat.actors[slot]?.bind OriginalCombat.Actor.darkCaster?
    | throw (IO.userError "Lost duel slot")
  need (after.body.life < npc.body.life && after.body.active != lethal)
    s!"NPC {kind} lethal {lethal}, sword failed, life {after.body.life}"
  let banner := state.combat.darkCasterBanner
  need (banner.kills == (if lethal && kind == 32 then 50 else 49))
    s!"NPC {kind} unexpected banner kills {banner.kills}"
  need (banner.claimable == (if lethal && kind == 32 then 1 else 0))
    s!"NPC {kind} unexpected banner claims {banner.claimable}"
  if !lethal then need hitClock "Caster failed to retarget and skip charges after a real sword hit"
  if lethal && kind == 32 then
    for _ in [:45] do
      state := state.step { right := true } 0 false none (projectileViewport := some view)
    need (sawBone || state.inventory.any (fun slot => slot.any (·.item == 154))) "No caster bone loot"
    need (state.inventory.any (fun slot => slot.any (·.item == 154))) "Failed to pick up caster bone loot"
  if lethal && kind == 33 then
    let items := state.worldItems.filterMap id
    need items.isEmpty s!"Sphere test world items {items.map fun d => (d.stack.item,d.stack.count)}; player life {state.health.statLife}"
  IO.println s!"PASS NPC {kind}, lethal {lethal}, life {after.body.life}, tally {banner.kills}, claims {banner.claimable}"
  return state

def main (args : List String) : IO Unit := do
  let [world, plain, outWld, outPlain] := args | throw (IO.userError "expected world and player input/output")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile plain)).mapError IO.userError)
  let loaded ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed 42)).mapError IO.userError)
  let loaded := { loaded with
    forest := none, liquids := none, worldItems := #[], inventory := player.inventory,
    health := player.health, coinAndAmmo := player.coinAndAmmo,
    combat.darkCasterBanner := ⟨49, 0, false⟩ }
  discard <| duel loaded 32 false
  discard <| duel loaded 33 true
  let last ← duel loaded 32 true
  archive.exportCopy last.terrain outWld (progress := last.saveProgress)
  let after ← IO.ofExcept ((player.encodePlain last.inventory (coinAndAmmo := last.coinAndAmmo)
    (health := some last.health)).mapError IO.userError)
  IO.FS.writeBinFile outPlain after
  let exported ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile outWld)).mapError IO.userError)
  let again ← IO.ofExcept ((OriginalSession.startArchive exported (UnifiedRandom.seed 42)).mapError IO.userError)
  need (again.combat.darkCasterBanner.kills == 50 && again.combat.darkCasterBanner.claimable == 1)
    "Saved banner progress failed normal startArchive reload"
  IO.println "PASS production sword hits, charge reset, two kinds of kills, bone pickup, banner save and reopen."
