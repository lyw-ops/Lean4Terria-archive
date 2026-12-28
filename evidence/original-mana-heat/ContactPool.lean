import Lean4Terria.OriginalCombat
open Lean4Terria
def main : IO Unit := do
  let some enemy := OriginalAngryBones.spawn 31 100 100
    | throw (IO.userError "Angry Bones fixture")
  let body : OriginalPlayerCollision.Body := { position := enemy.body.position, velocity := ⟨0,0⟩ }
  let occupied : OriginalManaHeat.Particle := {
    slot := 0, position := body.position, velocity := ⟨0,0⟩
    frame := ⟨0,0,8,8⟩, scale := 1, fadeIn := 0 }
  let state : OriginalCombat.State := { actors := #[.angryBones enemy], manaDust := #[occupied] }
  let health : OriginalPlayerLiquidHealth.Health := { statLife := 500,statLifeMax := 500,statLifeMax2 := 500 }
  let view : OriginalForestGuideArrow.Viewport := ⟨⟨0,0⟩,1120,704⟩
  let hit := state.contact body health (UnifiedRandom.seed 42) (view := some view)
  unless hit.health.statLife < 500 && !hit.dust.isEmpty do
    throw (IO.userError "contact fixture did not produce blood dust")
  unless hit.dust.all (fun p => p.slot != 0) do
    throw (IO.userError "contact overwrote the live ManaHeat slot0")
  let some first := hit.dust[0]? | throw (IO.userError "no contact dust")
  unless first.slot == 1 do
    throw (IO.userError "contact did not allocate the first free shared dust slot")
  IO.println s!"PASS: actual Combat.contact kept ManaHeat slot0 and allocated {hit.dust.size} blood particles from slot1"
