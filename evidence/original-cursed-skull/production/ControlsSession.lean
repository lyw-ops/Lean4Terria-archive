import Lean4Terria.OriginalSession
import Lean4Terria.OriginalPlayerFile
open Lean4Terria
open OriginalCollision (Vector single)
private def need (test : Bool) (message : String) : IO Unit := do
  unless test do throw (IO.userError message)
def main (args : List String) : IO Unit := do
  let [world,basePlain] := args | throw (IO.userError "world and plaintext player required")
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive (← IO.FS.readBinFile world)).mapError IO.userError)
  let player ← IO.ofExcept ((OriginalPlayerFile.decodePlain (← IO.FS.readBinFile basePlain)).mapError IO.userError)
  let loaded ← IO.ofExcept ((OriginalSession.startArchive archive (UnifiedRandom.seed 42)).mapError IO.userError)
  let position : Vector := ⟨single (3438 * 16 - 2),single (713 * 16 - 42)⟩
  let body := { loaded.player.body with position, velocity := ⟨0,0⟩,fallStart := OriginalCollision.tileIndex position.y }
  let health := { player.health with statLife := 500,statLifeMax := 500,statLifeMax2 := 500,immune := false,immuneTime := 0 }
  let loaded : OriginalSession.State := { loaded with forest := none,liquids := none,health, player := { loaded.player with body },worldItems := #[],inventory := OriginalItems.starterInventory.set! 0 (some (.ofItem 24 1)) }
  -- Cursed permits movement and preserves the real release latch through expiration.
  let blocked := { loaded with health := loaded.health.addBuff 23 2 }
  let first := blocked.step { right := true, jump := true } 0 true none
  need (first.health.noItems && first.itemUse.itemAnimation == 0 && first.player.body.position.x > blocked.player.body.position.x)
    "Cursed start gate or movement failed"
  let second := first.step {} 0 true none
  need (second.health.noItems && !second.health.buffType.contains 23) "expiry tick lost the Cursed flag"
  let third := second.step {} 0 true none
  need (!third.health.noItems && third.itemUse.itemAnimation == 0) "held wooden sword restarted without release"
  let released := third.step {} 0 false none
  let pressed := released.step {} 0 true none
  need (pressed.itemUse.itemAnimation > 0) "wooden sword did not restart after a real release"
  IO.println "PASS normal step: movement, 1-to-0 flag, expiration and physical release latch"
  -- A new contact is after Buff updates, so a same-tick first swing remains allowed.
  let mut contactChecked := false
  for seed in [:80] do
    if contactChecked then break
    let some skull := OriginalCursedSkull.spawn 34 (position.x.toInt32.toInt + 14) (position.y.toInt32.toInt + 28)
      | throw (IO.userError "contact skull spawn")
    let combat := ({ } : OriginalCombat.State).setActor 0 (.cursedSkull skull)
    let candidate : OriginalSession.State := { loaded with combat, itemRandom := UnifiedRandom.seed seed, initialManaHeatPending := false, health := { loaded.health with immune := false, immuneTime := 0 } }
    let view : OriginalForestGuideArrow.Viewport := ⟨⟨position.x - 560,position.y - 352⟩,1120,704⟩
    let hit := candidate.step {} 0 true none (mouse := some (position.x+40,position.y+14)) (projectileViewport := some view)
    if hit.health.buffType.contains 23 then
      need (!hit.health.noItems && hit.itemUse.itemAnimation > 0) "contact incorrectly blocked its own tick"
      let next := hit.step {} 0 true none (mouse := some (position.x+40,position.y+14)) (projectileViewport := some view)
      need (next.health.noItems && next.itemUse.itemAnimation > 0) "next-tick Cursed cancelled the existing swing"
      contactChecked := true
      IO.println s!"PASS normal step: contact seed {seed}, same-tick use allowed, next-tick flag preserves the swing"
  need contactChecked "contact fixture did not obtain Cursed"
  let freshShort := { loaded with inventory := loaded.inventory.set! 0 (some (OriginalItems.Stack.ofItem 3507 1)) }
  let launched := freshShort.step {} 0 true none (mouse := some (position.x+40,position.y+14))
  need (launched.combat.projectiles.any (·.active)) "shortsword never launched"
  let blockedShort := { launched with health := launched.health.addBuff 23 240 }
  let flowed := blockedShort.step {} 0 true none (mouse := some (position.x+40,position.y+14))
  need (flowed.health.noItems && flowed.combat.projectiles.any (·.active)) "Cursed cleared an existing projectile"
  IO.println "PASS normal step: Cursed preserves an existing copper-shortsword projectile"
