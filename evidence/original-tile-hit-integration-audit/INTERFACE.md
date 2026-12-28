# Tile effects integration API — production files released

Parent owns Session/Combat/Health/Desktop/native. This delivery owns and releases
OriginalBankMining.lean,OriginalChestMining.lean,OriginalHammerForeground.lean,
OriginalTileHitRuntime.lean. OriginalTileHitEffects/HeldItemLight were not edited.
The earlier read-only source snapshot is in source/ with audited-source-sha256.json;
production-source-sha256.json identifies the final implementation.

## Shared accumulator and compatibility

```lean
structure OriginalTileHitRuntime.State where
  context : OriginalTileHitEffects.Context
  pool : OriginalForestGuideArrow.DustPool
  particles : Array OriginalForestGuideArrow.DustParticle := #[]
  soundRequests : Array OriginalTileHitEffects.SoundRequest := #[]
  resolvedSounds : Array OriginalTileHitEffects.PlayedSound := #[]
  boundary : Option OriginalTileHitRuntime.Boundary := none

-- Boundary has x,y,typeId : Option UInt16,reason : String.
-- BankMining.World and ChestMining.World add:
effects : Option OriginalTileHitRuntime.State := none
```

World.random remains the sole random stream. The accumulator never duplicates it.
All previous World literal constructors and mining function signatures remain valid.
`none` preserves historical headless behavior. It is a compatibility mode, not a
claim that all unsupported tile visuals are implemented. New explicit headless
fixtures can pass Some FX with dedicatedServer=true,gameMenu=true,pool.enabled=false
for the known five types; no allocation or sound sample is then drawn.

OriginalHammerForeground.hammer adds a final optional effectsState argument after
its existing progress argument. Result.effectsState returns it. Existing
Result.effects : Nat is preserved as its historical effect-call count, not a new
sound/dust sample counter. World.draws retains its former AddDamage/drop/framing
meaning; compare returned complete RNG states for effects, not cursor subtraction
or these old counters.

## Parent Session wiring

At the actual item/tool phase, prepare one FX from the current shared pool:

```lean
let fx : OriginalTileHitRuntime.State := {
  context := actualContext
  pool := {state.combat.dustPool viewport with enabled := viewport.isSome} }
```

The pool already includes guideDust and separate mana particles. For pickaxes,
pass `effects := some fx` into ChestMining.World, then consume mined.effects.
For hammering, pass `(some fx)` as hammer's new final argument, then consume
hammered.effectsState. Commit items/terrain/random as before, using mined.random
or hammered.work.random. Append new FX.particles immediately to combat.guideDust
before the later emitHeldItemLight call, so it sees occupied slots. Playback uses
resolvedSounds without drawing RNG. Keep or expose soundRequests separately:
a request can be present with no audible instance.

The FX outputs are newly accumulated for this item phase. Do not seed them with
old guideDust, append the same array twice, or carry resolvedSounds across frames
without clearing them. Pool occupancy includes old particles, output particles
contain only births. The Bank/Chest bridges carry the complete accumulator and
replace it on return; their local drop/draw counters keep their existing additive
behavior. Never rebuild an empty pool inside a recursive call.

The Session useSelected→useCopperPick/useWallItem chain needs explicit optional
context/viewport input from updateSelectedItem (which already has viewport).
Alternatively put the explicit context in ClientInput and pass it through. Do not
infer audioSupported from a master-volume-ready check: actual audio support and
Main.soundVolume are distinct inputs. ClientInput.camera is documented as scaled;
OriginalTileHitEffects needs Camera.Center from unscaled position/size. The current
1× viewport can use screen position+half screen size, but zoomed cameras require
actual unscaled inputs. Legacy State.step may retain None defaults.

## Implemented exact phase locations

BankMining World.prefix immediately threads emit's returned effects/random.
The existing recursive World field carries the result through every nested call.

* hit: after AddDamage's sample/cache update, failed hits call prefix(fail=true),
  including fresh zero-damage paths where AddDamage draws nothing. A cache change
  is never used as the KillTile event gate.
* Successful candle hit: killOnTable calls prefix(false), then the16×16 item drop,
  clear and squareFrame.
* Successful object hit: its direct targeted cell calls prefix(false) before clear
  and afterKill. This cell is already gone when the enclosing object check runs,
  so killCell does not double-emit it.
* killCell: only an actual matching active cell calls prefix(false), then clear
  and squareFrame. destroyObject does not suppress this prefix. Existing recursive
  checks retain their depth-first order and final multi-tile item placement.
* advance ground path: tool live/range/active guard forms the real PickTile event.
  Type504 returns at the original PickTile entry guard. Prefix runs after the
  optional AddDamage sample and before GroundHit.apply, item drop and afterKill.
  Failed/successful flag comes from whether GroundHit.changed clears the target;
  it does not gate whether a hit occurred and does not depend on cache equality.

ChestMining retains container dispatch, with effects carried through advance's
Bank bridge and its candles bridge. Container failure paths carry explicit
prefix boundaries for unsupported tile effects. Candle framing uses Bank's full
normal prefix. Its existing explicit DestroyChest-before-KillTile order remains.

Hammer S and Result carry effectsState without changing WallWork.Work. After a
successful shape write, PoundTile/SlopeTile run prefix(fail=true,effectOnly=true),
then an explicit Runtime.dig at that cell, then squareTileFrame and player push.
The shape's3 wood dust calls precede that standalone dig sound. A candle losing
support inside framing gets a normal prefix before its own item drop. The
per-call effectOnly flag never changes the saved base Context. Generating context
keeps the shape write and skips the original effects/framing/push block.

Original CIL: PoundTile IL_0055 KillTile(1,1,0),IL_006e direct PlaySound,IL_0077 frame;
SlopeTile IL_0044,IL_005d,IL_0066 respectively. PickTile IL_0205..020a calls failed
KillTile even when fresh-slot AddDamage does not sample. Check2x1 sets destroyObject
before its cell kills, creates its item after them, and resets/frame afterward.

## Boundaries and downstream acceptance

Runtime.emit calls the already validated five-type helper: unpainted candles49/
372/646, wooden18 style0 and19 frameY0. Other types/styles/paint produce Boundary.
The wrappers stop tile clear/drop and further effectful recursion after that
boundary. Existing already-completed AddDamage or shape writes are not rolled
back: this is a precise unsupported phase signal, not a transaction rollback.
Parent should stop/report that item phase and must not label its later gameplay
validated. Wall KillWall effects, other furniture and other ground dust are not
covered merely because their ordinary mining behavior previously existed.

No tile effects are derived from Session.adoptTerrain or final terrain differences.
The existing cache/liquid commit can remain there, but must not generate this
helper's outputs. No client lifecycle or actual drawing is added here. Wood7 uses
the existing ordinary dust dispatcher;29/242 use HeldItemLight. Parent retains
ownership of full client nested-support/bench/candle native replay, shared pool
across the remainder of the tick, four RNG streams, sound submission and GUI.
