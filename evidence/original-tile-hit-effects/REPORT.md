# Tile-hit effects helper — RELEASED, awaiting shared integration

This round added only Lean4Terria/OriginalTileHitEffects.lean and private evidence
under .lake/original-tile-hit-effects. Existing HeldItemLight, Bank/Chest/Hammer,
Session/Desktop/World/Framing were not edited. The helper is ready to review;
user requested pause after the current round, so shared integration was deferred.

## Production behavior

For the five ordinary unpainted Classic tiles49/372/646/18/19, emit preserves the
original KillTile sound-before-dust prefix. Wood style0 emits type7, water/shadow
candles29, peace242. It reuses the existing NewDust helper and threads shared pool
occupancy/density/Main.rand. The real menu/pause/generation/server/viewport/pool
conditions gate allocation, rather than drawing dummy samples.

Type0 sound now has a method-based implementation: sound request gate, audio
availability, spatial attenuation and pan, volume, variation Next(3), pitch
Next(−10,11), and final pitch/volume adjustments. Silent calls draw nothing.
Request and actual PlayedSound are separate outputs; playback needs no new RNG.
All signatures, input assumptions and precise parent call order are in INTERFACE.md.

## Independent native comparison

Final capture: removal-bv519505/native.json.140 original full KillTile calls cross
five tiles,fail/break and14 contexts: client,mute,audioOff,dedicated,net2,menu,
generating,paused,effectOnly,stopDrops,far,full,mixed,pressure. Seed2000 onward,
(50,100),frame(0,0),screen(0,900) or(10000,10000),1920×1080,maxDust6000,child-safety
Disabled; each case independently resets its declared random seed/pool/tile. Full
uses6000 occupied slots; mixed opens1,3,8,21; pressure uses4300 occupied/density0.5.
mapEnabled=false is a declared fixture input, so unrelated map-cache initialization
is not needed by the continuing framing after the prefix. Player slots are initialized.

KillTile runs its own full original body and returns normally in all140 cases.
A recording call immediately after the dust loop preserves its prefix particle/RNG
state before later drops/framing. No exception is ignored in the final acceptance:
verify_native.py asserts all returns, all snapshots and140 unique input combinations.
Replay starts from declared seeds and occupied pools, invokes the production emit,
and never uses a native output to seed its state. Full56-cell RNG table/cursor is
compared before/after every NewDust and sound, plus final emit RNG. It compares
native exact request fields/order, returned slot, pose/velocity/scale/rotation/frame
bits, alpha/gravity/noLight, final particle list and returned common-pool state.
Native type0 returned instances supply real variation,volume,pan,pitch comparisons.
Result:140 prefixes /910 NewDust /454 births /50 native dig instances, all equal.

Native Terraria.exe is a physical private installed1.4.5.8 copy. Terraria patches
only add recorder entry/return/prefix-end calls and promote branches needed for
recording. Original KillTile, MakeTileDust, SoundEngine and LegacySoundPlayer
algorithms remain. Private FNA's SoundEffect.CreateInstance creates an uninitialized
recording instance; Volume/Pan/Pitch store values, Play/Stop/Pause/Resume/Dispose
are inert. This isolates device output without replacing LegacySoundPlayer's
original choice/gates/maths/RNG. Three real Asset<SoundEffect> containers hold
private recording effects. This establishes native method behavior, not audible
speaker output or audio-driver acceptance. The older guide-grid recording seam
still supplies graphics. No native window is created.

## Compile and negative controls

Production elaborates, compiles to C and links into the private Replay executable,
using existing project objects without writing .lake/build. replay.log and build/
source-sha256.txt identify the tested source. All nine mutations likewise compile
and link before a runtime assertion rejects them: wrong wood dust,failed-hit4,
ignored audio support,wrong pan denominator,wrong pitch bound,missing sound volume,
discarded PlayedSound,discarded shared pool reservations,effectOnly playing sound.
mutation-results.json and mutations/*/build.log/runtime.log are receipts. None of
these detections is a compilation/import/link failure.

## Explicit unfinished scope

This helper is not a complete KillTile/world transition and does not own breakability,
items,terrain,framing or sounds from other tiles. Parent must call it on every real
KillTile, including nested per-cell destroyObject calls. Owning CIL/prior headless
audit gives that ordering, but a new complete client nested-support/bench trajectory
was not captured before the requested pause. No shared Session wiring, four-stream
integrated replay, wood7 lifetime/draw comparison, DrawDust execution, sound45,
placement sound, GUI acceptance or release package is claimed. Other styles/paint
are explicit unsupported outputs. Parent should carry these items to next chat.

## Setup failures and integrity

An initial FNA patch attempt failed resolving its renamed dependency; the final
run retains a private FNA.dll during patching, then atomically replaces it with
the recording copy. One prefix compile had a C# local-name collision. The first
full-prefix fixture reached an uninitialized map cache after recording its prefix;
mapEnabled=false fixed the fixture and all final140 original calls complete.
Those earlier failed runs are retained but excluded from passing evidence.

Input-integrity.json before/after hashes of installed Terraria.exe,Server,FNA match.
Terraria.exe SHA256 d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0.
Sandbox allows writes only inside each physical private run, blocks actual save
reads, and sets a private SavePath. No API key,GUI,network/Git action or original
installation write was used. Source/evidence manifests bind this release.

Reproduce from repository root:

```sh
python3 .lake/original-tile-hit-effects/capture.py prefix
python3 .lake/original-tile-hit-effects/verify_native.py .lake/original-tile-hit-effects/removal-bv519505/native.json
python3 .lake/original-tile-hit-effects/build.py
.lake/original-tile-hit-effects/build/replay .lake/original-tile-hit-effects/removal-bv519505/native.json
python3 .lake/original-tile-hit-effects/mutations.py .lake/original-tile-hit-effects/removal-bv519505/native.json
```

RELEASE: this helper and private directory are stable, no further edits planned
this round. Parent may use them in the next conversation after the requested pause.
