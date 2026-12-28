# OriginalTileHitEffects — stable, not integrated this round

File ownership is released: Lean4Terria/OriginalTileHitEffects.lean and this private
directory. Parent owns all shared runtime/mining/terrain/desktop files. The user
requested a pause after this round; no shared integration is claimed.

## API and call point

```lean
OriginalTileHitEffects.emit
  (tile : OriginalWorld.Tile) (x y : Int) (fail : Bool)
  (context : OriginalTileHitEffects.Context)
  (pool : OriginalForestGuideArrow.DustPool) (random : UnifiedRandom)
  : OriginalTileHitEffects.Result
```

Use the pre-removal tile after original bounds/active/breakability guards, with
the final possibly forced fail flag. Result has pool,random,particles,
soundRequest,sound,unsupported. Inactive tiles return no effects. Active unsupported
tiles/styles/paint return an explicit unsupported string: caller must reject or
route another implemented handler, rather than silently discard it.

For each actual KillTile call, including every cell killed under destroyObject:

1. Invoke emit before its drops/terrain clearing/framing, threading the live common
   pool and current Main.rand. Retain its resulting pool/random immediately.
2. Queue returned particles and optional PlayedSound, while retaining soundRequest
   if the application distinguishes a request from an audible instance.
3. Run the original item drops and terrain/framing transitions in their existing
   order. Nested KillTile calls invoke this helper again at their own early phase.

There is no destroyObject context field: KillTile's prefix does not inspect it.
Do not add a second furniture-wide sound/dust pass after cell removal. Do not
foreach the final terrain diff to generate effects. For a normal platform support,
its sound/dust precedes its own item, clear and framing, then the unsupported candle
runs its own sound/dust/drop. Work Bench Check2x1 sets destroyObject and invokes
KillTile per cell before the bench's final item; nested candle removal can occur
inside cell framing and therefore before that final item. This ordering is CIL
and prior headless evidence; a new full client nested trajectory was not completed
in this paused round. Parent must validate the shared integration dynamically.

## Supported request contracts

Unpainted normal Classic tiles49/646→dust29;372→242;Wooden Work Bench18 style0
(frameY0 and frameX0/18) and Wooden Platform19 style0(frameY0)→dust7. Each ordinary
failed hit issues3 MakeTileDust/NewDust calls, a break10. Native MakeTileDust has
no additional post-NewDust modification on these five ordinary variants:

```lean
{ position := ⟨single (x*16), single (y*16)⟩,
  width := 16, height := 16, typeId := kind,
  speed := ⟨0,0⟩, alpha := 0, color := 0, scale := 1 }
```

The helper reuses OriginalHeldItemLight.newDust, which includes common pool
pressure/viewport/allocation and the seventh flame sample for29/242. Ordinary
wood7 needs six creation samples. Full or gated calls need none; pressure
rejections consume their own sample. Shared slots must include all owners and
be reserved between every request. Result restores the caller's pool.enabled
configuration while preserving its updated occupancy/density. Context only
gates this call: menu,paused,generating,netMode2 suppress NewDust allocation.
DedicatedServer alone does not suppress NewDust when netMode0/menu=false.

Dust7 belongs to the existing ordinary DustParticle.advance/drawColors branch;
29/242 use OriginalHeldItemLight.advance/dustAlpha. This module only births the
particles; it adds no second lifetime owner or private particle capacity.
The actual wood7 lifetime/drawing was not newly compared in this round.

## Sound inputs and output

Context fields: dedicatedServer,gameMenu,paused,generating,stopDrops,effectOnly,
audioSupported,netMode,soundVolume,cameraCenter,maxWorldViewWidth(default1920),
attenuationDistance(default2500). Set these to actual current engine values.
Camera.Center is unscaledPosition+unscaledSize*0.5; the pan denominator is
maxWorldViewWidth*0.5, not attenuationDistance. A normal unzoomed viewport can use
screenPosition+half screen size. Do not substitute world/player center.

KillTile requests type0/style1,position(x*16,y*16),volumeScale1,pitchOffset0 before
dust. effectOnly,stopDrops,dedicated,generating,menu suppress the request entirely.
Otherwise SoundEngine returns silently when audioSupported=false or dedicated.
LegacySoundPlayer type0 returns silently for soundVolume0, positioned generating/
netMode2, distance>=attenuationDistance, or final volume<=0. Ambient volume does
not scale type0. Paused is not a sound gate here. Menu is already gated by KillTile.

For a positioned audible request:

* offset=position−cameraCenter; distance=sqrt(offset.x²+offset.y²), Float32 sequence.
* pan=clamp(offset.x/(maxWorldViewWidth*0.5),−1,1).
* volume=min(1,(1−distance/attenuationDistance)*soundVolume), then volumeScale.
* Draw Main.rand.Next(3) for Dig variation0..2, stop/replace that previous instance;
  draw Next(−10,11), pitch=clamp(roll*0.01+pitchOffset,−1,1).

PlayedSound returns request,variation,volume,pan,pitch. Playback must use those
resolved values without another random choice. `soundRequest=some` with `sound=none`
is valid and draws no samples. `playDig` is separately exported for the type0
Legacy branch; its declared successful-assets/backend contract excludes audio
exceptions, arbitrary other sound types and invalid numeric values. The helper
holds no sound-instance history because type0 stops/replaces the selected variant
and this ordinary branch does not test State or draw another sample for replacement.

## Validation and remaining work

140 complete native KillTile calls (5 tiles×2 fail flags×14 declared contexts):
910 NewDust calls,454 particles,50 actual resolved dig instances. Every original
call returned without exception; prefix snapshots preserve native random state.
Replay compares request order, all NewDust pre/post RNG tables and cursor, returned
slots and particle bits, sound parameters, final pool reservations and density.
Nine successfully compiled/linked mutants are rejected by runtime assertions.

Not integrated into Session/Bank/Chest/Hammer/Desktop. No new native client
nested-support/destroyObject timeline, complete wood7 lifetime, actual audible
speaker output, GUI, placement sound, painted/other-style tiles or full KillTile
implementation is claimed. Next chat should integrate at each KillTile phase,
then compare full client support/bench/candle removal with the common pool and
four Session random streams. Do not mark those outstanding steps complete from
this prefix evidence.
