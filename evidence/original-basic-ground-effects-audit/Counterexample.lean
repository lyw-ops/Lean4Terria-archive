import Lean4Terria.OriginalTileHitRuntime
import Lean4Terria.OriginalMining
open Lean4Terria

def main : IO Unit := do
  let pool : OriginalForestGuideArrow.DustPool := {}
  let random := UnifiedRandom.seed 42
  for id in ([0,1,2,6,7,8,9] : List UInt16) do
    let tile : OriginalWorld.Tile := { id := some id }
    let result := OriginalTileHitEffects.emit tile 50 100 true {} pool random
    unless result.unsupported.isSome do throw (IO.userError "expected unsupported ordinary tile")
    let (fx, _) := OriginalTileHitRuntime.emit (some { context := {}, pool }) tile 50 100 true random
    unless OriginalTileHitRuntime.blocked fx do throw (IO.userError "expected caller stop")
    IO.println s!"REPRO type{id}: {result.unsupported}; runtime blocked={OriginalTileHitRuntime.blocked fx}"
  let tile : OriginalWorld.Tile := { id := some 2 }
  let grid : OriginalCollision.Grid := {
    width := 120, height := 260
    tileAt := fun x y => if x == 50 && y == 100 then tile else {}
    rules := fun _ => {} }
  let hit := OriginalMining.hitGround grid { surface := 80 } {} ⟨50,100⟩ 35
  IO.println s!"grass first35: changedID={hit.changed.map (·.id)}, cacheDamage={hit.cache.damage ⟨50,100⟩}, current inferredFail={hit.changed.all (·.id.isSome)}"
