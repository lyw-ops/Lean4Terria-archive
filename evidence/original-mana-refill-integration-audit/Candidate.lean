import Lean4Terria.OriginalPlayerLiquidHealth
import Lean4Terria.OriginalManaRefillEffects

open Lean4Terria OriginalManaRefillEffects OriginalForestGuideArrow
open OriginalPlayerLiquidHealth (Health)

/-- Typed caller proposal only. Health comes from the private candidate copy. -/
private def refill (health : Health) (animation reuse : Int) (pool : DustPool)
    (random : UnifiedRandom) : Health × Emitted :=
  let before := health.statMana
  let (health, random) := health.advanceMana true false { stream := random }
    (isUsingItem := animation > 0 || reuse > 0) (consumeRefillScaleRolls := false)
  let out := emit {
    restored := health.statMana > before, mana := health.statMana, maximum := health.statManaMax
    itemAnimation := animation,reuseDelay := reuse,position := ⟨100,200⟩ } pool random.stream
  (health,out)

private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: {repr a} != {repr b}")
private def skip (r : UnifiedRandom) (n : Nat) : UnifiedRandom :=
  (List.range n).foldl (fun r _ => r.nextInt.2) r

def main : IO Unit := do
  let random := UnifiedRandom.seed 7123
  let initial : Health := { statMana := 19,manaRegenCount := 119 }
  let headless : DustPool := { enabled := false }
  for (animation,reuse,draws) in [(0,0,5),(1,0,0),(10,0,0),(0,3,0)] do
    let (h,out) := refill initial animation reuse headless random
    check "numerical recovery" (h.statMana,h.manaRegenCount) (20,12)
    check "headless complete RNG, not ten scale rolls" out.random.state (skip random draws).state
    check "headless sentinel has no live particles" out.particles.size 0
    check "entry animation/reuse gate" out.sound.isSome (draws == 5)
  let (_,already) := refill { initial with statMana := 20 } 0 0 headless random
  check "already full has no restored event" (already.sound.isSome,already.random.state) (false,random.state)
  let (partHealth,notFull) := refill { initial with statMana := 18 } 0 0 headless random
  check "partial recovery is not full" (partHealth.statMana,notFull.sound.isSome,notFull.random.state) (19,false,random.state)
  let view : Viewport := ⟨⟨0,0⟩,1120,704⟩
  let base : DustPool := { viewport := some view,occupied := #[true,true] }
  let (_,client) := refill initial 0 0 base random
  check "mixed pre-occupied slots" (client.particles.map (·.dust.slot)) #[2,3,4,5,6]
  check "client complete RNG owns all births" client.random.state (skip random 35).state
  let (_,next,_) := client.pool.create { position := ⟨100,200⟩,width := 4,height := 4,typeId := 5 } client.random
  check "next phase sees new occupancy" (next.map (·.slot)) (some 7)
  let first := client.particles[0]?
  let some first := first | throw (IO.userError "missing first particle")
  let removed := ({ first with dust := { first.dust with position := ⟨5000,0⟩ } } : Particle).draw view 0xffffffff
  check "draw writes inactive back" removed.particle.active false
  let live := client.particles.map fun p => if p.dust.slot == first.dust.slot then removed.particle else p
  let rebuilt := base.occupy ((live.filter (·.active)).map (·.allocation))
  let (_,reused,_) := rebuilt.create { position := ⟨100,200⟩,width := 4,height := 4,typeId := 5 } client.random
  check "draw-inactive slot is reusable" (reused.map (·.slot)) (some 2)
  IO.println "PASS typed private caller: six mana/gate cases, sentinel=5/client=35 full RNG, mixed-pool carry and draw-inactive slot reuse"
