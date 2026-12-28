import Lean4Terria.OriginalManaHeat
open Lean4Terria OriginalManaHeat
def main : IO Unit := do
 for seed in [:100] do
  let mut random := UnifiedRandom.seed seed
  let mut state : State := {}
  let mut time : Int := 0
  for tick in [:10] do
   let pool : OriginalForestGuideArrow.DustPool := {
    occupied := (Array.range 6000).map (· != 5999)
    viewport := some ⟨⟨0,0⟩,1120,704⟩ }
   let result := state.visuals random pool ⟨100,200⟩ 20 42
   random := result.random
   if !result.particles.isEmpty then
    IO.println s!"seed {seed}, tick {tick}, slots {result.particles.map (·.slot)}"
    return
   state := state.updateEffects time
   time := max 0 (time-1)
   if tick == 0 then
    state := (state.apply 0.2 2).state
    time := 120
