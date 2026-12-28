import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
import Lean4Terria.OriginalWorldExport

/-! Controlled Dungeon Slime fights through the normal `OriginalSession.State.step` entry.

Fixture (declared in REPORT.md):
  * world: the original-saved post-Skeletron copy, re-exported once by the normal exporter with
    banner 107 at 49 kills and reloaded through `startArchive` (the banner then comes from the save);
  * character: the original-created test character `A0_created.plain` with a wooden sword in hotbar
    slot 0 and 500 maximum life;
  * natural spawning and the liquid queue are off (`forest := none`, `liquids := none`), loose world
    items are cleared, and the player stands on dungeon floor tile (3438, 713);
  * each fight puts one `OriginalDungeonSlime.spawn` into the first free NPC slot, 36 pixels to the
    right; the lethal fight starts the slime at 1 life.
Everything else (melee hit, hit dust, knockback, contact, loot, pickup, banner, sounds) runs
through the production session. -/

open Lean4Terria
open OriginalCollision (Vector single)

private def need (test : Bool) (message : String) : IO Unit := do
  unless test do throw (IO.userError message)

private def count (inventory : OriginalItems.Inventory) (item : UInt16) : Nat :=
  inventory.foldl (fun total slot => total + (slot.filter (·.item == item)).elim 0 (·.count)) 0

private def slimeAt (state : OriginalSession.State) (slot : Nat) : Option OriginalGreenSlime.Slime :=
  (state.combat.actors[slot]?.getD .empty).dungeonSlime?

structure Fight where
  state : OriginalSession.State
  slot : Nat
  hits : Nat
  kills : Nat
  hitDust : Nat
  contacts : Nat
  keyDropped : Bool
  /-- World items on the tick the golden key appeared, as (item, count). -/
  killDrops : Array (UInt16 × Nat) := #[]

private def fight (loaded : OriginalSession.State) (lethal : Bool) (ticks : Nat) : IO Fight := do
  let origin := loaded.player.body.position
  let floorY := (origin.y + 42).toInt32.toInt
  let slime := OriginalDungeonSlime.spawn (origin.x.toInt32.toInt + 10 + 36) floorY
  let slime := if lethal then { slime with life := 1 } else slime
  let slot := loaded.combat.firstSpawnSlot.getD 5
  let mut state := { loaded with combat := loaded.combat.setActor slot (.dungeonSlime slime) }
  let view : OriginalForestGuideArrow.Viewport := ⟨⟨origin.x - 560, origin.y - 352⟩, 1120, 704⟩
  let mut hits := 0
  let mut kills := 0
  let mut hitDust := 0
  let mut contacts := 0
  let mut keyDropped := false
  let mut killDrops : Array (UInt16 × Nat) := #[]
  for tick in [:ticks] do
    let lifeBefore := state.health.statLife
    let dustBefore := state.combat.guideDust.size
    state := state.step {} 0 (tick == 0) none (mouse := some (origin.x + 40, origin.y + 24))
      (projectileViewport := some view)
    for sound in state.combat.dungeonSlimeSounds do
      match sound with
      | .hit => hits := hits + 1
      | .killed => kills := kills + 1
    if !state.combat.dungeonSlimeSounds.isEmpty then
      hitDust := hitDust + (state.combat.guideDust.filter (·.request.typeId == 4)).size
    if state.health.statLife < lifeBefore then contacts := contacts + 1
    let keyNow := state.worldItems.any (fun item => item.any (·.stack.item == OriginalDungeonSlime.goldenKey))
    if keyNow && !keyDropped then
      killDrops := state.worldItems.filterMap id |>.map fun d => (d.stack.item, d.stack.count)
    keyDropped := keyDropped || keyNow
    if let some why := state.combat.npcBoundary then throw (IO.userError s!"NPC boundary {repr why}")
    let _ := dustBefore
  return { state, slot, hits, kills, hitDust, contacts, keyDropped, killDrops }

def main (args : List String) : IO Unit := do
  let [world, basePlain, fixtureWld, outWld, outPlr] := args
    | throw (IO.userError "expected world, base player plaintext, fixture world out, world out, player out")
  let source ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  need source.terrain.header.downedSkeletron "fixture world must be post-Skeletron"
  need (source.terrain.header.bannerKills.getD OriginalDungeonSlime.bannerId 0 == 0) "unexpected saved Dungeon Slime kills"
  -- Fixture world: 49 kills written by the normal exporter, then reloaded from disk.
  source.exportCopy source.terrain fixtureWld (progress := { banners := #[(OriginalDungeonSlime.bannerId, 49, 0)] })
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile fixtureWld)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile basePlain)).mapError IO.userError)
  let loaded ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed 42)).mapError IO.userError)
  need (loaded.combat.dungeonSlimeBanner == ⟨49, 0, false⟩) "startArchive did not load banner 107 from the save"
  let inventory := OriginalItems.starterInventory.set! 0 (some (OriginalItems.Stack.ofItem 24 1))
  let health := { player.health with statLife := 500, statLifeMax := 500, statLifeMax2 := 500, dead := false, respawnTimer := 0 }
  let position : Vector := ⟨single (3438 * 16 - 2), single (713 * 16 - 42)⟩
  let body := { loaded.player.body with position := position, velocity := ⟨0, 0⟩, fallStart := OriginalCollision.tileIndex position.y }
  let loaded := { loaded with
    forest := none, liquids := none, worldItems := #[], inventory := inventory, coinAndAmmo := player.coinAndAmmo
    health := health, player := { loaded.player with body := body } }
  -- Non-lethal: one wooden sword swing, then the slime keeps jumping at the player.
  let calm ← fight loaded false 120
  let some survivor := slimeAt calm.state calm.slot | throw (IO.userError "non-lethal fight lost its slot")
  need (survivor.active && survivor.life < 150 && survivor.playerInteraction)
    s!"non-lethal hit failed: life {survivor.life}, active {survivor.active}"
  need (calm.hits ≥ 1 && calm.kills == 0) s!"non-lethal sounds {calm.hits}/{calm.kills}"
  need (calm.hitDust > 0) "no type 4 hit dust"
  need (calm.contacts ≥ 1 && calm.state.health.statLife < 500) "slime never touched the player"
  need (calm.state.combat.dungeonSlimeBanner == ⟨49, 0, false⟩) "non-lethal hit changed the banner"
  need (!calm.keyDropped) "golden key dropped without a kill"
  IO.println s!"PASS non-lethal: slot {calm.slot}, slime life 150 → {survivor.life}, {calm.hits} hit sound(s), \
    {calm.hitDust} type-4 dust, player life 500 → {calm.state.health.statLife} after {calm.contacts} contact hit(s)"
  -- Lethal: the swing kills a 1-life slime; walk right over the drop.
  let kill ← fight loaded true 20
  need (!(slimeAt kill.state kill.slot).any (·.active)) "lethal hit left the slime active"
  need (kill.kills == 1) s!"kill sounds {kill.kills}"
  need kill.keyDropped "no golden key in the world after the kill"
  need (kill.state.combat.dungeonSlimeBanner == ⟨50, 1, true⟩)
    s!"banner after kill {repr kill.state.combat.dungeonSlimeBanner}"
  let drops := kill.killDrops
  let coinsBefore := (count (kill.state.inventory ++ kill.state.coinAndAmmo) 71, count (kill.state.inventory ++ kill.state.coinAndAmmo) 72)
  let mut state := kill.state
  for _ in [:60] do
    state := state.step { right := true } 0 false none
  need (count state.inventory OriginalDungeonSlime.goldenKey == 1) "golden key not picked up"
  let copper := count (state.inventory ++ state.coinAndAmmo) 71
  let silver := count (state.inventory ++ state.coinAndAmmo) 72
  need (copper + silver > 0) "coins not picked up"
  IO.println s!"PASS lethal: kill-tick drops {drops}; carried after walking: 1 golden key, {silver} silver, {copper} copper \
    (before walking {coinsBefore}); banner 49 → 50 kills, 1 claimable, fresh"
  -- Save both files with the normal exporters and reopen the world through startArchive.
  archive.exportCopy state.terrain outWld (progress := state.saveProgress)
  -- The AES step of `Archive.exportCopy` is a native extern; the interpreter writes the plaintext
  -- and readback.py encrypts it with the same fixed key and IV before the original loads it.
  let plain ← IO.ofExcept ((player.encodePlain state.inventory (coinAndAmmo := state.coinAndAmmo)
    (health := some state.health)).mapError IO.userError)
  IO.FS.writeBinFile outPlr plain
  let again ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile outWld)).mapError IO.userError)
  let reopened ← IO.ofExcept ((OriginalSession.startArchive again (UnifiedRandom.seed 42)).mapError IO.userError)
  need (reopened.combat.dungeonSlimeBanner.kills == 50 && reopened.combat.dungeonSlimeBanner.claimable == 1)
    "saved banner progress failed the startArchive reload"
  let character ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile outPlr)).mapError IO.userError)
  need (count character.inventory OriginalDungeonSlime.goldenKey == 1) "saved character lost the golden key"
  IO.println s!"PASS save: startArchive reload has 50 kills / 1 claimable for banner 107; saved character holds the golden key"
