# Basic ground prefix — production module released

2026-11-19: Root explicitly transferred ownership of
`Lean4Terria/OriginalTileHitEffects.lean` after the read-only audit. This follow-up
changes only that production file and adds evidence under this directory. The
old audit REPORT/source-sha256 manifest and old five-type evidence are preserved.
The production module is now frozen and ownership released back to Root.

## Implemented scope

54 of the58 audited OriginalMining ground IDs now have their native sound/dust
prefix. Existing candles49/372/646 remain supported,57 tile IDs total. Ordinary
ground paint is accepted; the existing furniture/candle style/paint boundaries
remain. The four unsupported ground IDs are **147,161,627,628**:

- 147/161 need Item48/49/50 sound selection/playback; they are not approximated
 with Dig/Tink or silent effects.
- 627/628 need live Disco color and persistent noLightEmittance, which the shared
 ordinary DustParticle does not represent. No source outside this module changed.

Ground includes the requested0/1/2/6/7/8/9, ordinary stone/wood/sand/mud/ores,
evil/hallowed surfaces, ash grass and the representable moss types. This is an FX
prefix expansion, not a new terrain/falling-sand/projectile implementation.
PREFIX_BIRTHS.json lists every supported ground ID and the36 possible dust IDs
for the separately assigned lifecycle/GetAlpha/Draw audit.

## Stable public API and playback

Context,SoundRequest,PlayedSound,Result,emit,playDig signatures and fields are
unchanged. Root's current callers need no new arguments. New `playTink` has the
same input/result shape as playDig and implements real Legacy type21.

Resolved playback dispatch is **PlayedSound.request.typeId**:

| typeId | Asset family | variation | RNG already consumed by helper |
| --- | --- | --- | --- |
|0 | SoundDig/Dig |0..2 |Next(3),Next(-10,11) |
|21 | SoundTink/Tink |0..2 |Next(3) only |

Play the returned variation,volume,pan,pitch without another random choice. Tink
has initial pitch0 before the common pitchOffset tail. Existing attenuation,
camera-center pan,volume,backend/dedicated/world/generation/menu gates are retained.
`soundRequest=some` and `sound=none` remains valid for muted/inaudible/disabled audio.
Root owns the new native21 playback route and its actual asset/device acceptance.

Internally, fixed dustType is separated from a private per-iteration DustChoice.
Random surfaces choose immediately before every NewDust, even when that allocation
will be gated/full. WorldGen.genRand returns Main.rand in the checked desktop
binary; original CIL and direct Next recorder observations establish this alias.
The port does not invent a separate generator or use it for deferred snow cases.
Four representable glowing moss types use native successful count5, failed3;
other supported ground uses10/3. Sound still precedes all dust, and each updated
shared pool/random passes immediately into the next creation.

The original grass fail result is unchanged. First copper hit converts2->0 via
KillTile(true), three dust requests. Changing any terrain is not sufficient to
infer fail=false. No Bank/Runtime/Mining/caller file was edited.

## Final native comparisons using production code

Two accepted new captures execute the real full KillTile method and preserve
installed-binary input hashes. Final native runs:

- `ground-prefix-6wnj5s82/native.json`:292 complete calls. **268 supported prefixes,
 1504 births,148 resolved native instances** match;24 unsupported cases verify
 explicit boundary with unchanged pool/RNG and no queued effects. Includes the
54 ground IDs, both fail flags, client/audio-off, extra full/paused/effectOnly and
 paint1/31 samples. Its per-prefix snapshots remain distinct through later
 recursive workbench/framing calls.
- `prefix-ilph47o2/native.json`:**196 supported prefixes,643 births,70 resolved
 native instances** match. Seven core IDs0/1/2/6/7/8/9 ×two fail flags ×14 modes:
 client,mute,audioOff,dedicated,net2,menu,generating,paused,effectOnly,stopDrops,far,
 full,mixed,pressure. Captures include real sound requests/returns, real slot
 allocation, gated/sentinel/pressure outcomes and per-particle selector calls.
- Old five-type `original-tile-hit-effects/removal-bv519505/native.json`:
 **140 original prefixes,910 NewDust calls,454 births,50 native dig instances**
 pass the unchanged original driver against the new production module.

PrefixReplay starts from declared seeds,pools,contexts and pre-removal tiles,
calls production emit once, and compares all emitted particle pose/velocity/frame/
scale/alpha/gravity/color bits, sound family/variation/volume/pan/pitch, pool
reservations,density,enabled restoration and the full56-cell RNG table/cursor.
No native output is fed back as a simulated input. Original NativeFullMethod
returns and first-prefix snapshots are asserted. Both new positive replays run
the privately compiled,C-compiled and linked production module in prefix-linked;
the old driver likewise has its own complete compiled executable.

Logs: prefix-wide-final.log,prefix-core-final.log,prefix-old-five-final.log;
private build receipts: prefix-linked/ and prefix-linked-old-five/. No shared
`.lake/build`, full app, Session or Desktop was built/edited by this follow-up.

## Compiled and linked negative controls

prefix_mutations.py / prefix-mutation-results.json / prefix-mutations2.log:
**18/18 separately elaborate,compile to C and link successfully, then fail at
runtime against original records**. Cases cover missing dirt,stone using Dig,
Tink's extra random pitch/nonzero pitch/fixed variation,grass fixed dust,one choice
per hit,allocation ignoring chosen RNG,gated/full skipping selector,moss count10,
wrong ore dust,ash bound2,paint rejection,lost slot reservations,stopDrops skipping
dust,effectOnly sound and accepting unsupported snow as Dig. Import/compiler/link
failures are never counted as detection. Each mutant has build and runtime logs.

## Setup corrections and remaining boundary

The first broad replay failed on workbench18: the audit's earlier single global
prefixState had been overwritten by a later recursive kill. The failure is
preserved in prefix-wide-replay2.log. A new physical capture records each native
prefix snapshot at its own event; the replay chooses the first invocation before
later framing. No assertion or case was removed. Existing140-type regressions
also continue to pass. Earlier private-lib setup missed a new grouped dependency
directory; it was linked read-only before the clean final module compilation.
Driver Json/Repr/optional-array elaboration and isolated-Python import fixes are
preserved in their initial logs, excluded from accepted receipts.

This validates **birth/sound prefixes**, not new dust lifecycle,GetAlpha,DrawDust,
GPU rendering,audible device output or integrated Player.Update/client paths.
Root assigned that lifecycle audit separately and owns Runtime/Bank/Chest/Session/
Desktop/native integration. New type21 playback, all joint strict trajectories,
full regression and GUI/F5/original readback/package acceptance remain Root's work.
The previous11 strict UI passes do not establish these later integration results.

No GUI,real saves,original installation,old evidence,network,Git,packaging or user
files were changed. New native runs use the existing sandbox/private save path,
real tile initialization1+2,real achievement fixture and recording FNA device seam.
Original source executable SHA256 remains
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.

**RELEASED:** see PREFIX_INTERFACE.md and implementation-sha256.json for the
stable caller contract and exact production/evidence hashes. No further changes
to the production module are planned by this agent.
