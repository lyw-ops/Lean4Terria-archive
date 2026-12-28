import Lean4Terria.OriginalCombat
import Lean4Terria.OriginalTileRules

open Lean4Terria

def main : IO Unit := do
  let some sphere := OriginalDarkCaster.spawn 33 2236 2416 | throw (IO.userError "spawn failed")
  let grid : OriginalCollision.Grid := {
    width := 360, height := 600, rules := OriginalTileRules.collision
    tileAt := fun _ y => if y ≥ 151 then {id := some 44, wall := 96} else {wall := 96} }
  let body : OriginalPlayerCollision.Body := { position := ⟨2190, 2374⟩, velocity := ⟨0, 0⟩ }
  let state : OriginalCombat.State := { actors := #[.darkCaster sphere] }
  let mut state := state
  let mut random := UnifiedRandom.seed 42
  for frame in [:20] do
    let (next, drops, rng) := state.useWeapon OriginalStarterMelee.woodenSword body 1 (frame == 0)
      ⟨2220, 2390⟩ grid random {grid := some grid}
    state := next
    random := rng
    unless drops.isEmpty do throw (IO.userError "Water sphere dropped an item")
    if state.waterSphereKilled then
      unless state.waterSphereHit do throw (IO.userError "Missing sphere hit sound event")
  unless state.waterSphereHit && state.waterSphereKilled do throw (IO.userError "Sphere hit/death sounds were not recorded")
  IO.println "PASS water sphere sword kill through production combat, no item drop, both sound events recorded."
