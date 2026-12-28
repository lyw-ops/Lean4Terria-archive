# Hurt sound and blood lifecycle — caller contract

Formal files: `Lean4Terria/OriginalPlayerHurtEffects.lean`, `Lean4Terria/OriginalBloodDust.lean`. Root owns actual Combat/Session/Desktop/native callers and all old Core/Text/Health/contact files. This worker does not edit them. RELEASE status is in REPORT.md/RELEASE.json.

## Hurt sound

```lean
OriginalPlayerHurtEffects.play (voice : Voice)
  (context : OriginalTileHitEffects.Context)
  (state : OriginalPlayerHurtEffects.State) (mainRandom : UnifiedRandom) : Result
```

Supply the real player fields `position`, `whoAmI`, `myPlayer`, `stoned`, `voiceOverride`, `voiceVariant`, `voicePitchOffset`; special sound flags are `mountActive/mountType`, `wereWolf/forceWerewolf/hideWolf`, `frostArmor`, `boneArmor`, `dontStarveWorld/remixWorld`. The context carries actual audioSupported/dedicatedServer/soundVolume/world-generation/netMode/camera center/MaxWorldViewSize.X/attenuation distance. Ordinary non-ambient hurt sounds add no menu/pause/focus/ambient-volume gate.

* Player ctor defaults voiceVariant1, override0, pitch0. skinVariant/get_Male/set_Male do not change voice at each hit. Creation UI and older-file migration may explicitly select1/2; modern saves store the independent voice field. Root's `OriginalPlayerFile.Archive.voice` is the appropriate source. Voice4 is silent, as is an out-of-switch raw voice value; do not fall back to a male sound.
* Stoned precedes overrides and uses Dig0/style1. Overrides1/2 force male1/female20 with pitchOffset0; override20 forces Default42/style317 with no voice remap. Other explicit special overrides3..19 are boundaries. Unrecognized out-of-switch overrides fall through as original code does.
* Ordinary variants1/2 use male/female sounds, selecting variation0..2 with exactly one Main.rand.Next(3), **no random pitch**. Voice pitch uses exact Float32 Utils.Remap[-1,1] to[-.7,.7] with clamp; algebraic `offset*.7` is not bit equivalent.
* Variant3 is type42/style317, `Sounds/Custom/player_hit_default`, volumeScale.9, pitchVariance.2. It consumes one independent `SoundStyle._random` sample (NextDouble -> Float32 -> *.2 -> subtract .2*.5) BEFORE backend/volume/spatial gates, including audioOff. It consumes zero Main.rand and zero `LegacySoundStyle.Random` samples. Missing declared pitch stream returns a boundary; the helper never guesses a time-dependent seed.
* Local whoAmI==myPlayer requests x=y=-1. Nonlocal positions use original Int32 truncation. Either coordinate=-1 is the original global sentinel; positioned requests apply generation/netMode2, distance, pan and volume gates. Dedicated/audio unsupported/zero or nonpositive sound volume suppress ordinary male/female/Dig draws.

`State` contains public `slots : Array (String × Nat)`, `nextRef : Nat`, and `pitchRandom : Option UnifiedRandom`. Keys are `male:0..2`, `female:0..2`, `dig:0..2`, `trackable:317`. A reference0 is valid; absence is Option.none. Supply current nonnull instance-array entries and the actual next logical reference. **Dig entries are shared with mining/other Dig callers**, so do not initialize a separate empty hurt-only Dig map each hit. Root may inject/update these public fields from its common sound state. Preserve the independent pitch stream even if no sound is heard.

Result fields: `state`, `random`, `request : Option SoundRequest`, `played : Option Start`, `boundary`. `request` is the canonical original engine call, including suppressed calls. Submit **played only** to the device backend. A Start contains the new instanceRef, optional stoppedRef, slotKey, exact original asset, and resolved PlayedSound(volume,pan,pitch). Values already include volumeScale and pitchOffset/clamping; do not multiply/add or randomize them again.

Male/female/Dig stop a nonnull previous selected-slot instance regardless of Playing/Paused/Stopped state, create a fresh instance and replace the slot. Default3 never stops the old same-asset instance; it creates a new overlapping voice and only replaces the last-reference slot. A single cached sound handle that restarts on every Default3 play does not implement this behavior. No duration/GC timing is invented here: Root's backend/world owns completed voices and GarbageCollector.Update. Raw pitch is the FNA property value, not a guessed playback frequency ratio.

Call `play` exactly at original Hurt IL0dde, **after actual NewText and HP/knockback prefix, before Blink and the blood loop**. Commit result state and Main random before blood. If boundary is present, stop at that phase. Never additionally emit the old GUI fixed-hit sound.

## Important existing Prefix life boundary

`OriginalPlayerHurtText.ordinaryPrefix` is frozen and currently returns max0 lifeAfter. That is premature for a lethal pending Hurt phase. Existing original data `hurt-q2x50h6l/native.json`, remote-inaudible tick55: before5, damage9, canonical sound request observes life=-4, final complete Hurt life=0. Fresh CIL subtracts/writes at077e, plays hurt sound0dde, and only then zeroes at0fa1..0fa3.

Correct caller/Claude contract: retain rawLifeAfter=life-damage through sound/Blink, including an explicit sound boundary; if raw<=0 no Hurt blood is born, then the death branch sets0 and conditionally invokes local KillMe. Expose raw pending life (new field or raw lifeAfter) instead of claiming an already-clamped prefix is the exact sound/death intermediate state. This worker did not modify the old text helper. New `play` does not read/write HP and is unaffected. The private final replay computes the raw phase explicitly and checks the captured life at every sound request. Local KillMe/death resources are not this delivery's proof scope.

## Blood lifecycle/drawing

Existing `OriginalPlayerHurtText.blood` already owns birth (including each NextFloat before NewDust). Do **not** create the particles a second time. Consume those returned physical DustParticles with:

```lean
OriginalBloodDust.supports : Nat → Bool -- exactly1,5
OriginalBloodDust.advanceParticles particles drawBudget updateViewport : Array DustParticle
OriginalBloodDust.drawColors particle lightRGBA : UInt32 × UInt32
OriginalBloodDust.drawParticles particles drawBudget drawViewport lightAt
  : OriginalBasicDustDraw.DrawOutput
```

For default fadeIn0/fullBright=false/shader=null/customData=null, ChildSafety.Disabled=true, finite ordinary particles: type1 and gravity blood5 take the ordinary common tail. Blood5.noGravity first subtracts .04, then the common .01 and noGravity .04 in that exact Single order; the old generic advance omitted the first subtraction. New advance also honors the original scale>10 deactivation. Update clears supported physical slots>=maxDustToDraw; unsupported types pass through for the mixed dispatcher. Root owns the global netMode2/no-update gate and non-adult child-safety transformations (which can change type and consume RNG).

Draw uses actual DRAW viewport, source Dust1000x120, origin4/4, real light query, exact colors and physical slot order. Outside the effective 1000/1050-margin rectangle: remove without a sprite. Inside: emit base/optional overlay first, then remove only opaque-black base. Transparent black survives. Slots outside draw budget remain untouched until UpdateDust. Persist returned particles before any repeated draw or new allocation. Rebuild shared occupancy with existing DustPool.withLiveParticles using **all** cohorts; do not free unrelated dust slots. This helper consumes no random samples and advances no clock during draw.

## Validation/reproduction

All project imports/objects/links use the private build tree only. Final frozen-build receipt binds actual source/olean/C/object/rsp/binary bytes. Full native data: `blood-sg1o_2sq/native.json`, `hurt-q2x50h6l/native.json`. Normal reproduction is `python3 build_replay.py` then `python3 replay_only.py` from repository root; no shared Lake artifacts are required. Controls carry their own canonical copied modules and use Replay.controls-baseline.lean (same final two formal module sources; final positive replay additionally checks raw pending HP).

The native audio device is recorded, not heard. Complete original Hurt/PlayHurtSound/Legacy/Dust/Draw method bodies are unchanged; only the canonical six-argument SoundEngine entry/return has read-only observation. FNA device fields/Create/Play/Stop/Dispose are a declared recording seam; original asset names and XNB hashes are bound. Real glyph measurement and actual complete Dust/Draw methods execute, with a declared uniform real LightMap and GPU restoration recording seam. None of this certifies an actual GUI/audio-device/whole desktop startup or Root's not-yet-run integration.

Sound state lifetime: the original LegacySoundPlayer instance slots and SoundStyle._random are client statics shared by all players/worlds in that process. Keep this adapter in the common client sound state; do not reset it per actor, hurt, update, draw, or silently on world switches. The fixture's independent seeds are declared inputs, not world-seed-derived original defaults and not player-save voice fields.
