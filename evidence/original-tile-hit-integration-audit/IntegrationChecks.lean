import Lean4Terria.OriginalChestMining
import Lean4Terria.OriginalHammerForeground
open Lean4Terria OriginalWorld OriginalCollision OriginalForestGuideArrow
private def check [BEq α] (label : String) (a b : α) : IO Unit :=
  unless a == b do throw (IO.userError label)
private def skip (r : UnifiedRandom) (n : Nat) : UnifiedRandom :=
  (List.range n).foldl (fun r _ => r.nextInt.2) r
private def empty : Terrain :=
  {
   header := {
    name := "fixture",seed := "42",generatorVersion := 0,id := 0,width := 120,height := 260
    gameMode := 0,spawnX := 0,spawnY := 0,surface := 80,rockLayer := 160,sectionOffsets := #[]}
   columns := Array.replicate 120 #[{endY := 260,tile := {}}]}
private def put (t : Terrain) (x y : Nat) (id : UInt16) (fx : Int := 0) : Terrain :=
  (t.replaceTile x y {id := some id,frame := if id == 1 then none else some (fx,0)}).getD t
private def candle (id : UInt16) : Tile := {id := some id,frame := some (0,0)}
private def ctx : OriginalTileHitEffects.Context := {audioSupported := true,cameraCenter := ⟨960,1440⟩,soundVolume := 0.7}
private def fx : OriginalTileHitRuntime.State :=
  {context := ctx,pool := {viewport := some {position := ⟨0,900⟩,width := 1920,height := 1080}}}
private def particleBits (p : DustParticle) :=
  (p.slot,p.request.typeId,p.position.x.toBits,p.position.y.toBits,p.velocity.x.toBits,p.velocity.y.toBits,p.scale.toBits,p.frame.x,p.frame.y)
private def sounds (ps : Array OriginalTileHitEffects.PlayedSound) :=
  ps.map fun p => (p.request.x,p.request.y,p.variation,p.volume.toBits,p.pan.toBits,p.pitch.toBits)
private def result (name : String) (w : OriginalBankMining.World) (e : OriginalTileHitEffects.Result) : IO Unit := do
  let some actual := w.effects | throw (IO.userError "missing FX")
  check (name++" RNG") w.random.state e.random.state
  check (name++" particle bits") (actual.particles.map particleBits) (e.particles.map particleBits)
  check (name++" sound") (sounds actual.resolvedSounds) (sounds e.sound.toArray)
  check (name++" pool") actual.pool.occupied e.pool.occupied
  check (name++" boundary") actual.boundary.isSome false

def main : IO Unit := do
  let seed := UnifiedRandom.seed 24680
  let terrain := put (put empty 50 101 19 90) 50 100 49
  let w : OriginalBankMining.World := {terrain,items := #[],random := seed,effects := some fx}
  let hit := OriginalBankMining.hit {surface := 80} w {} ⟨50,100⟩ 35
  let e := OriginalTileHitEffects.emit (candle 49) 50 100 true ctx fx.pool (skip seed 1)
  result "direct failed candle" hit.world e
  check "failed hit keeps candle" ((hit.world.terrain.tile? 50 100).bind (·.id)) (some 49)
  -- Same logical hit through Chest.advance's Bank bridge.
  let cw : OriginalChestMining.World := {terrain,items := #[],random := seed,chests := #[],effects := some fx}
  let (_,cw) := OriginalChestMining.advance {itemAnimation := 5} {position := ⟨780,1550⟩,velocity := ⟨0,0⟩} {surface := 80} cw true (some ⟨50,100⟩)
  result "Chest to Bank bridge" {terrain := cw.terrain,items := cw.items,random := cw.random,effects := cw.effects} e
  -- A direct ground platform break enters before GroundHit.apply/drop/framing.
  let ground := put empty 50 100 19 90
  let gw : OriginalBankMining.World := {terrain := ground,items := #[],random := seed,effects := some fx}
  let (_,gf) := OriginalBankMining.advance {itemAnimation := 5}
    {position := ⟨780,1550⟩,velocity := ⟨0,0⟩} {surface := 80} gw true (some ⟨50,100⟩)
  let gfe := OriginalTileHitEffects.emit (candle 19) 50 100 true ctx fx.pool (skip seed 1)
  result "failed ground hit" gf gfe
  let (_,gw) := OriginalBankMining.advance {itemAnimation := 5,hits := {entries := #[⟨⟨50,100⟩,70,60⟩]}}
    {position := ⟨780,1550⟩,velocity := ⟨0,0⟩} {surface := 80} gw true (some ⟨50,100⟩)
  let ge := OriginalTileHitEffects.emit (candle 19) 50 100 false ctx fx.pool (skip seed 1)
  check "ground prefix before drop RNG" gw.random.state (skip ge.random 2).state
  let some gfx := gw.effects | throw (IO.userError "ground FX")
  check "ground particle placement" (gfx.particles.map particleBits) (ge.particles.map particleBits)
  -- Mining the left workbench cell: left prefix, candle prefix/drop, right
  -- cell prefix, then the one bench drop. This is a caller-order regression,
  -- composed from independently native-checked primitives, not new native data.
  let bench := put (put (put (put (put empty 50 101 1) 51 101 1) 50 100 18) 51 100 18 18) 50 99 49
  let bw : OriginalBankMining.World := {terrain := bench,items := #[],random := seed,effects := some fx}
  let bw := (OriginalBankMining.hit {surface := 80} bw {entries := #[⟨⟨50,100⟩,70,60⟩]} ⟨50,100⟩ 35).world
  let a := OriginalTileHitEffects.emit (candle 18) 50 100 false ctx fx.pool (skip seed 1)
  let b := OriginalTileHitEffects.emit (candle 49) 50 99 false ctx a.pool a.random
  let c := OriginalTileHitEffects.emit {id := some 18,frame := some (18,0)} 51 100 false ctx b.pool (skip b.random 2)
  let some bfx := bw.effects | throw (IO.userError "bench FX")
  check "bench nested RNG" bw.random.state (skip c.random 2).state
  check "bench nested particle order" (bfx.particles.map particleBits) ((a.particles++b.particles++c.particles).map particleBits)
  check "bench nested sound order" (sounds bfx.resolvedSounds) (sounds (a.sound.toArray++b.sound.toArray++c.sound.toArray))
  check "candle before bench item" (bw.drops.map (·.1)) #[148,36]
  -- Chest.candles carries the same accumulator through its destroying=true bridge.
  let unsupported := put empty 50 99 49
  let bridge := OriginalChestMining.tileFrame {terrain := unsupported,items := #[],random := seed,chests := #[],effects := some fx} 50 99
  let ce := OriginalTileHitEffects.emit (candle 49) 50 99 false ctx fx.pool seed
  let some cfx := bridge.effects | throw (IO.userError "candle bridge FX")
  check "Chest candle bridge RNG" bridge.random.state (skip ce.random 2).state
  check "Chest candle bridge particles" (cfx.particles.map particleBits) (ce.particles.map particleBits)
  -- Hammer: effectOnly three wood particles, standalone dig, then normal
  -- candle kill. The base effectOnly flag must remain false for the nested kill.
  let ht := put (put empty 50 100 19 90) 50 99 49
  let h := OriginalHammerForeground.hammer {terrain := ht,frames := {},items := #[],random := seed}
    (fun _ _ => some 0) {} {} true {position := ⟨780,1550⟩,velocity := ⟨0,0⟩}
    {itemAnimation := 5} 196 {held := true,target := some ⟨50,100⟩,mouse := (808,1608)} {} (some fx)
  let hp := OriginalTileHitEffects.emit {id := some 19,frame := some (90,0),shape := .slope 1} 50 100 true {ctx with effectOnly := true} fx.pool (skip seed 1)
  let (dig,afterDig) := OriginalTileHitEffects.playDig {x := 800,y := 1600} ctx hp.random
  let hc := OriginalTileHitEffects.emit (candle 49) 50 99 false ctx hp.pool afterDig
  let some hfx := h.effectsState | throw (IO.userError "hammer FX")
  check "hammer dust sound candle RNG" h.work.random.state (skip hc.random 2).state
  check "hammer dust order" (hfx.particles.map particleBits) ((hp.particles++hc.particles).map particleBits)
  check "hammer standalone and candle sounds" (sounds hfx.resolvedSounds) (sounds (dig.toArray++hc.sound.toArray))
  check "percall effectOnly not persisted" hfx.context.effectOnly false
  -- An unsupported prefix stops before terrain clear/drop.
  let piggy := put (put (put empty 50 101 18) 50 100 29) 51 100 29 18
  let pw : OriginalBankMining.World := {terrain := piggy,items := #[],random := seed,effects := some fx}
  let p := OriginalBankMining.hit {surface := 80} pw {entries := #[⟨⟨50,100⟩,70,60⟩]} ⟨50,100⟩ 35
  check "unsupported boundary" (OriginalTileHitRuntime.blocked p.world.effects) true
  check "unsupported no removal" p.removed false
  check "unsupported tile intact" ((p.world.terrain.tile? 50 100).bind (·.id)) (some 29)
  check "unsupported no post-prefix RNG" p.world.random.state (skip seed 1).state
  IO.println "PASS 8 caller-order integration checks: failed candle, Chest/Bank bridge, failed ground and ground-break prefixes, nested bench, Chest candle bridge, hammer effectOnly/dig/candle, unsupported stop. No new native full-client equivalence claim."
