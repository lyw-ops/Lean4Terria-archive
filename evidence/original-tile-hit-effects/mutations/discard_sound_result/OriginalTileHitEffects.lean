import Lean4Terria.OriginalHeldItemLight

/-! The sound/dust prefix of desktop 1.4.5.8 `WorldGen.KillTile` for unpainted
Water/Peace/Shadow Candles, Wooden Work Bench style0 and Wooden Platform style0.
The caller owns breakability/terrain/framing/drop order and invokes this at each
actual KillTile, before its drops. This module never edits a tile or spawns an item. -/
namespace Lean4Terria.OriginalTileHitEffects

open OriginalCollision (Vector single)
open OriginalForestGuideArrow (DustPool DustParticle DustRequest)

structure Context where
  dedicatedServer : Bool := false
  gameMenu : Bool := false
  paused : Bool := false
  generating : Bool := false
  stopDrops : Bool := false
  effectOnly : Bool := false
  audioSupported : Bool := false
  netMode : Int := 0
  soundVolume : Float32 := 1
  /-- Main.Camera.Center, from unscaled position/size. -/
  cameraCenter : Vector := ⟨0,0⟩
  maxWorldViewWidth : Float32 := 1920
  attenuationDistance : Float32 := 2500

structure SoundRequest where
  typeId : Nat := 0
  x : Int
  y : Int
  style : Nat := 1
  volumeScale : Float32 := 1
  pitchOffset : Float32 := 0
  deriving Repr

/-- A created type0 instance. The engine stops/replaces the previous instance of
this variation. No random sample is needed to submit these resolved values. -/
structure PlayedSound where
  request : SoundRequest
  variation : Nat
  volume : Float32
  pan : Float32
  pitch : Float32
  deriving Repr

private def clamp (lo hi value : Float32) : Float32 :=
  if value < lo then lo else if value > hi then hi else value

/-- The actual SoundEngine→LegacySoundPlayer type0 branch, with ready SoundDig
assets. Missing assets/backend exceptions are outside the original successful
client branch. Inaudible calls do not select a variation or pitch. -/
def playDig (request : SoundRequest) (context : Context) (random : UnifiedRandom) :
    Option PlayedSound × UnifiedRandom := Id.run do
  if context.dedicatedServer || !context.audioSupported || context.soundVolume == 0 then
    return (none, random)
  let global := request.x == -1 || request.y == -1
  if !global && (context.generating || context.netMode == 2) then return (none, random)
  let offset : Vector := ⟨single request.x - context.cameraCenter.x,
    single request.y - context.cameraCenter.y⟩
  let distance := Float32.sqrt (offset.x * offset.x + offset.y * offset.y)
  if !global && !(distance < context.attenuationDistance) then return (none, random)
  let pan := if global then 0 else clamp (-1) 1 (offset.x / (context.maxWorldViewWidth * 0.5))
  let volume := if global then 1 else 1 - distance / context.attenuationDistance
  let volume := clamp 0 1 volume
  let volume := min 1 (volume * context.soundVolume)
  if !(volume > 0) then return (none, random)
  let (variation, random) := random.next 0 3
  let (pitch, random) := random.next (-10) 11
  return (some {
    request,variation := variation.toNat
    volume := volume * request.volumeScale,pan,
    pitch := clamp (-1) 1 (single pitch * 0.01 + request.pitchOffset) }, random)

structure Result where
  pool : DustPool
  random : UnifiedRandom
  particles : Array DustParticle := #[]
  soundRequest : Option SoundRequest := none
  sound : Option PlayedSound := none
  /-- Callers must reject unsupported variants instead of silently omitting effects. -/
  unsupported : Option String := none

/-- Type7 for ordinary wood,29 for Water/Shadow Candle,242 for Peace Candle.
Other furniture/platform styles may choose other dust and remain explicit boundaries. -/
def dustType (tile : OriginalWorld.Tile) : Option Nat := do
  if tile.tilePaint != 0 then none else
  let id ← tile.id
  let (fx,fy) := tile.frame.getD (0,0)
  if id == 18 then (if fy == 0 && (fx == 0 || fx == 18) then some 7 else none)
  else if id == 19 then (if fy == 0 then some 7 else none)
  else if id == 49 || id == 646 then some 29
  else if id == 372 then some 242
  else none

/-- Invoke only after KillTile's bounds/active/breakability guards, using the
possibly forced `fail` value. The original sound precedes the3/10 dust requests;
`effectOnly` and `stopDrops` suppress sound, not the dust loop. `destroyObject`
is deliberately absent: it does not suppress this prefix on nested cell kills. -/
def emit (tile : OriginalWorld.Tile) (x y : Int) (fail : Bool) (context : Context)
    (pool : DustPool) (random : UnifiedRandom) : Result := Id.run do
  if tile.id.isNone then return {pool,random}
  let some kind := dustType tile | return {pool,random,unsupported := some "KillTile prefix: tile/style/paint"}
  let mut result : Result := {pool,random}
  if !context.effectOnly && !context.stopDrops && !context.dedicatedServer &&
      !context.generating && !context.gameMenu then
    let request : SoundRequest := {x := x*16,y := y*16}
    let (sound, random) := playDig request context result.random
    result := {result with soundRequest := some request,sound := none,random}
  let request : DustRequest := {
    position := ⟨single (x*16),single (y*16)⟩
    width := 16,height := 16,typeId := kind}
  let enabled := pool.enabled
  let gated := enabled && !context.gameMenu && !context.paused &&
    !context.generating && context.netMode != 2
  result := {result with pool := {result.pool with enabled := gated}}
  for _ in [:if fail then 3 else 10] do
    let (pool, particle, random) := OriginalHeldItemLight.newDust result.pool request result.random
    result := {result with pool,random,particles := result.particles ++ particle.toArray}
  return {result with pool := {result.pool with enabled}}

end Lean4Terria.OriginalTileHitEffects
