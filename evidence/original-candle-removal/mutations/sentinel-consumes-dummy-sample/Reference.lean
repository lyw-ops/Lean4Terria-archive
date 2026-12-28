import Lean4Terria.OriginalHeldItemLight
namespace CandleRemovalAudit
open Lean4Terria OriginalCollision OriginalForestGuideArrow
structure Attempt where
  before : UnifiedRandom
  after : UnifiedRandom
  particle : Option DustParticle
structure Result where
  random : UnifiedRandom
  pool : DustPool
  attempts : Array Attempt := #[]
  particles : Array DustParticle := #[]
/-- Reference contract for the original KillTile's effect prefix, not a world
removal implementation. Original KillTile itself makes 3 failed-hit / 10 break
MakeTileDust calls before its effectOnly return. -/
def create (candle : Nat) (fail : Bool) (pool : DustPool) (random : UnifiedRandom) : Result := Id.run do
  let typeId := if candle == 372 then 242 else 29
  let request : DustRequest := {position := ⟨800,1600⟩,width := 16,height := 16,typeId}
  let mut result : Result := {pool,random}
  for _ in [:if fail then 3 else 10] do
    let before := result.random
    let (pool,particle,random) := OriginalHeldItemLight.newDust result.pool request before
    let random := if particle.isNone then random.nextInt.2 else random
    result := {result with
      pool,random,attempts := result.attempts.push ⟨before,random,particle⟩
      particles := result.particles ++ particle.toArray}
  return result
end CandleRemovalAudit
