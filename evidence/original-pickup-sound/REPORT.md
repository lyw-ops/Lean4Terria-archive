# Global pickup sounds7/38 — source and private QA released

Only `Lean4Terria/OriginalPickupSound.lean` and this new directory were written.
No pre-existing shared module,native code,Session,Desktop,TileHitEffects or old
evidence was edited. Root received the source ownership release before private
negative controls finished; the production module remains frozen at SHA256
`b999e6036caac903451d351733bc5951d04ac3e26e65434d0bc72af5bdfac554`.
Private QA is now complete as well.

## Public contract

The module imports and reuses OriginalTileHitEffects.Context/SoundRequest/
PlayedSound and UnifiedRandom. Its two functions are:

```lean
playGrab (context : Context) (random : UnifiedRandom)
  : Option PlayedSound × UnifiedRandom
playCoin (context : Context) (random : UnifiedRandom) (starGame : Bool := false)
  : Option PlayedSound × UnifiedRandom
```

Both resolve full global requests with x=y=-1,style1,volumeScale1,pitchOffset0.
The caller owns each GetItem call site and its count/order; the helper owns the
actual sound RNG and resolved fields. It is not a fixed skip or a popup helper.
The caller's request log should still record an attempted original PlaySound
call when the helper returns none; none means no sound instance was created.

| Kind | request.typeId | variation | Native random calls | Backend policy |
| --- | --- | --- | --- | --- |
| Grab |7 |0 |Next(-10,11),pitch=Single(roll)*.01f |Stop prior Grab,then create/play fresh |
| Coin |38 |0..4 |Next(5),then Next(-40,41),pitch=Single(roll)*.002f |Create/play fresh;do not stop old Coin |

The backend must not choose another variation or draw another pitch. Coin calls
overlap even when selecting the same asset repeatedly. Grab and Coin maintain
separate native caches: a Grab call does not stop Coin,and a Coin call does not
stop Grab. The original FNA garbage collector tracks each created instance,
retaining older Coin instances after the latest-per-variation pointer changes.
Later device completion/cleanup is backend-owned,not extra pure-helper state.

For both kinds,dedicated server or unsupported audio returns none with unchanged
RNG. Nonpositive finite global sound volume likewise returns none. Positive
volume clamps to1;pan is0. Since request coordinates are global,the generation,
netMode2,position/distance and camera gates of positioned sound are bypassed.
Neither kind scales with ambient volume,so the ambient-focus/menu branch is not
taken. Menu,pause,FocusHelper.IsSelectedApplication,stopDrops and effectOnly do
not add a gate to these calls. This is the PlaySound-method contract; it does not
claim that all outer application audio-focus/pause policies are implemented.

Coin's optional starGame matches Main.starGame: multiply accepted volume by.15
after the positive-volume gate and before variation/pitch selection. Ordinary
GetItem uses false. In six checked subnormal cases the reduction becomes0 but
native still creates an instance and consumes both draws. The module preserves
that ordering rather than rechecking the reduced volume.

## Actual original source and assets

Final source is the installed desktop Terraria1.4.5.8 executable SHA256
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
The accepted run executes a byte-for-byte physical copy of that original exe;
the game assembly and its methods were not rewritten. Its clean CIL is in il/:

- SoundEngine's full six-argument integer overload gates dedicated/audio support
 then calls LegacySoundPlayer.PlaySound.
- Legacy common IL003e..0048 recognizes global coordinates before the positioned
 generation/net2 path;IL0123..0185 selects/clamps sound volume. Real
 DoesSoundScaleWithAmbientVolume(7) and(38) both return false.
- Type7 IL0a16..0a83 stops SoundInstanceGrab,creates SoundGrab,sets volume/pan,
 performs only Next(-10,11) and sets pitch.
- Type38 IL2229..22b5 optionally scales for starGame,selects Next(5),creates one of
 SoundCoin[0..4],sets volume/pan and consumes Next(-40,41). It has no Stop or
 playing-state test. Common IL251e..2559 applies pitchOffset/volumeScale and Play.
- SoundInstanceGarbageCollector.Track adds each instance when Program.IsFna;
 this actual original static flag is true in the accepted run.

Legacy LoadAll names **Sounds/Grab** and **Sounds/Coin_0..4**. The different
Sounds/Coins asset is not the type38 family. All six installed XNB files exist:

| Asset | Bytes |
| --- | --- |
| Grab.xnb |47353 |
| Coin_0.xnb |61579 |
| Coin_1.xnb |9685 |
| Coin_2.xnb |13037 |
| Coin_3.xnb |143009 |
| Coin_4.xnb |14137 |

assets.json records exact absolute input paths and SHA256 for each. No sound
media was copied into production or packaged by this task.

## Complete native method execution

Accepted capture: **pickup-6atjnu7e/native.json**. All **1952 original complete
SoundEngine->Legacy calls returned normally**, with 480 matrix calls plus1472
continuous calls across four independent trajectories:

- grab-repeat:300 calls;coin-repeat:300;mixed-gates:360;same-phase-bursts:512 calls
 grouped eight per declared phase,without any world/UI advancement between them.
- The matrix crosses kind,dedicated/audio state,eight volumes including negative,
 positive/negative0,smallest positive Single,.0001,.5,1,1.5,net0/1/2 and Coin star
 mode. It also crosses menu,generating,pause,actual focus cache,ambient volume,
 stopDrops and tile-effect flags with enabled global audio.
- **768 Grab and850 Coin instances**,334 silent calls. All five Coin variations
 occur. Native operations total1618 creates,1618 plays and686 stops; all stops
 belong to prior Grab instances. Repeated Coin variants continue without Stop.
- Every initial random state is independently generated from its declared seed.
 Lean carries the full56-cell table/cursor across each trajectory,without native
 output feedback. The checks compare every request/resolved field's Single bits,
 exact variation,presence,complete before/after RNG and independently carried
 instance IDs/caches/tracking counts and Stop/create/play operation order.

The production module and Replay were elaborated,compiled to C and linked in a
private executable. replay.log and replay-frozen.log both pass; build-frozen/
records the final isolated link. The replay's instance bookkeeping is a separate
backend-contract model,not an assertion that the pure helper itself manages voices.
No popup methods or item-text RNG execute in this sound-only host. Real GetItem
slot counting,showItemText=false and heartbeat/mana-popup ordering are Root's
separate caller audit/integration and are not claimed by this helper test.

## Successful compiled-and-linked negative controls

mutation-results.json / mutations-resumed.log: **23/23 compile,compile to C,link
successfully,and are then rejected at runtime against original records**.

21 production-helper mutations cover missing audio/dedicated gates,fixed skip1
while silent,Dig's extra variation for Grab,Grab pitch range/scale,incorrect global
net2/generation/menu/pause/tile flags,missing volume clamp/fixed volume,wrong pan,
Coin asset count/missing variation/pitch range/scale,missing star reduction,wrong
post-reduction zero gate and wrong Grab request type.

Two additional compiled backend-contract model mutations verify the continuous
fixtures reject overlapping Grab and stopping an older Coin of the same variant.
These two mutate the private replay's backend model,not production-helper code;
their distinct scope is recorded in mutation-results.json. No import/compiler/
link failure is counted as a successful negative control.

## Isolation,fixture corrections and handoff

The native run creates actual Asset<SoundEffect> containers with private no-device
effects. Only the private FNA audio-device seam changes: CreateInstance creates
recording instances,Volume/Pan/Pitch store their actual assigned values,and
Play/Stop record operations. Original SoundEngine,Legacy selection/gates/math/RNG,
FNA tracking and caches execute unchanged. This is method/instance-policy evidence,
not speaker output,real-time sample completion or full audio-driver acceptance.
The finite engine-volume/ready-assets/backend-success branch is the helper's
contract; arbitrary NaNs or backend/asset exceptions are not newly modeled.

Initial fixture failures are preserved and excluded: capture.log assumed a
Main.hasFocus field; the actual cache is FocusHelper.IsSelectedApplication.
capture2.log assumed boxed inext was Int32; the original cursor field is UInt32,
so recording now uses Convert.ToInt32. The first module build had a multiline
record indentation error,corrected before source release. A later private mutant
link encountered a temporarily absent Root object during concurrent rebuilding;
it was not counted. frozen-link-objects/ then copied219 dependency objects into
this owned directory,with hashes and a private response file; resumed controls
and the final positive replay use those objects and do not write shared builds.

Private captures use dummy SDL,private HOME/TMP/SavePath and a sandbox denying real
Terraria save reads and all writes outside their run. input-integrity.json verifies
installed Terraria.exe,Server and FNA before/after unchanged. Assets were read
only. No GUI,actual audio device,real saves,network,Git,shared lake/app build,
backend implementation or package operation was performed here.

**RELEASED:** OriginalPickupSound.lean and all private QA are frozen. Root owns
actual GetItem event timing/request logging,Grab/Coin playback aliases,cleanup,
joint client replay and app/package acceptance. source-sha256.json binds this
module,its input assets,original records and verification artifacts.
