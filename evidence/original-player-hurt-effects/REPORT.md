# Hurt sound and blood dust — RELEASE

**RELEASE to Root/Claude.** New formal modules `OriginalPlayerHurtEffects.lean` and `OriginalBloodDust.lean` are complete for the declared ordinary scope. No old Text/Health/Core/NPC/Combat/Session/Desktop/native source was edited. Current source hashes, frozen actual artifacts and evidence manifest accompany this report. This worker stops after handoff; shared integration and GUI/listening acceptance belong to Root/Claude.

## What is implemented

The new sound helper performs actual ordinary PlayHurtSound selection and LegacySoundPlayer resolution, with explicit current context and persistent instance-slot state. Male/female use one Main.rand.Next(3), no random pitch, and unconditional Stop/replace of a nonnull selected old slot. Voice3 uses the original custom asset/style317, independent SoundStyle pitch stream before every backend gate, .9 volumeScale, and overlapping fresh voices. Stoned uses original Dig selection/pitch. Silent voice4 remains silent. Actual voice fields are independent of skin; ordinary unsupported equipment/mount/DST routes return a boundary.

The new blood helper consumes existing type5/type1 particles, never births them again. It implements lifecycle/draw dispatch, physical budget and survivors, exact GetAlpha/GetColor and full ordinary sprites. The newly established blood5.noGravity extra Single subtraction fixes a real omission in the old generic path: captured bornScale0.8400000333786011 -> original0.75, while old generic gives0.7900000214576721. The three subtractions occur -.04, -.01, -.04; see blood5-counterexample.json.

INTERFACE.md gives exact input/result shapes, global sound-state lifetime, shared Dig slot injection, played-vs-request distinction, backend instance obligations, update/draw clocks and boundaries.

## Actual original execution

Source is physical desktop Terraria1.4.5.8 `Terraria.exe`, SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, not the server executable. Each capture uses physical private files, private HOME/TMPDIR, denied network and real-save reads, write restriction to its run directory, and installed desktop/server/FNA hash guards.

Complete original Player.Hurt, Player.PlayHurtSound, LegacySoundPlayer.PlaySound, Dust.NewDust/UpdateDust/GetAlpha/GetColor and Main.DrawDust execute. The hurt capture has exactly one read-only observer seam at canonical six-argument SoundEngine.PlaySound entry/returns. Whole-method parity hashes prove the other eight watched original method bodies remain identical after instrumentation. The blood-only capture preserves the original Terraria.exe bytes exactly. No method fragment substitutes for these complete method calls.

Main is a declared managed uninitialized container, not a successful desktop Game/window constructor. Real Player, Dust, CombatText and tile objects, original initialization methods, real uniform LightingEngine/LightMap and original glyph/kerning DynamicSpriteFonts are used. Font assets and texture containers have real XNB dimensions without GPU allocation. Main.dedServ is false during client methods; Lighting.Initialize's previously established no-GPU bootstrap briefly uses dedicated mode before returning to client state. This is not a whole desktop-startup/GPU assertion.

FNA's device Create/Play/Stop/property/Dispose operations are recorded, and GPU restoration uses an EffectPass.Apply counter. Original sound-selection/legacy logic is not replaced. Official FNA SHA256 `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171` and recording-template SHA `eca3787aa08465d466c47ba17778fd90373fad65d6ddce2f249b41de2ec92627` have **all56 SoundEffect/SoundEffectInstance method bodies identical before device patching**. fna-audio-original.il proves constructor stopped2/volume1/zero pitch-pan defaults used by the seam. Device durations, physical audio output and hearing are not validated.

Ten actual sound XNB names/hashes are bound in audio-assets.json. The Default asset is **Sounds/Custom/player_hit_default**, not the three male clips. Dust.xnb was freshly decompressed/read as1000x120, SHA db9911e7ce280f6756db718aac1b3918029fd2a3b26e68aee2ecef656739ff29. Original ReLogic 06495da4a47931ee6ddd4b817c12f16c2b28802edd1875846f678a508daa1a68 supplies real font measurement. Loaded SoundEffect values are declared identity projections for device recording; no PCM decoder/listening claim is inferred from them.

## Positive results

| Evidence | Actual complete method/call comparisons |
| --- | --- |
| blood-sg1o_2sq/native.json | 17 independent scenarios, 2190 full UpdateDust calls, 2072 full DrawDust calls, 10755 sprites, 84 standalone GetAlpha/GetColor pairs |
| hurt-q2x50h6l/native.json direct | 507 complete PlayHurtSound calls through original legacy logic |
| same file cases | 230 complete Hurt invocation attempts: 224 completed, 6 deliberate original font-null exceptions before sound/blood |
| same file timelines | 7 carried150-tick sequences =1050 Hurt/Dust/Text/draw ticks, 798 full DrawDust calls, 2486 sprites, 63 earlier other-owner text attempts |

Direct sound matrices cover real voice1/2/3 and silent0/4, seven pitch offsets including clamp limits, override1/2/20, twelve independently varied skins, audio on/off, local-global/near-remote/far-remote, existing instance slots in Playing/Paused/Stopped states, volume0/.7/1/2, generation/netMode gates and stoned selection. Full Hurt cases cross voice, stoned, local/near/far, audio on/off, empty/99/full100 text pools, crit, missing font and full physical6000 dust pool. Main and both independent style streams have all56 cells/cursors checked; default style-selection stream is unchanged. Actual ordered requests/Stop/Create/setters/Play/return and final asset/ref/volume/pan/pitch bits match.

Continuous comparison independently carries health, all100 text Entries, audio slot refs, physical blood particles, shared occupancy and both relevant random streams. It does not refill pools/particles/random from native output per tick. Text is allocated before sound, sound before blood NextFloat/NewDust, then full Dust update, floating-text update, optional/repeated actual draw. Original sound requests observe the already allocated text, raw HP stage and pre-blood pool. Blood proof additionally covers noGravity, floor/wind, low budget8 with physical born slots through10, viewport/bottom, camera jumps, zero/repeated draws, black lighting/removal, tinted own color and alpha edge values. All tracked Float32 fields and ordered FNA sprites match.

## Existing raw-life boundary confirmed for Claude

API review correctly identified an existing frozen Prefix defect, not a new sound-helper defect. Original data remote-inaudible tick55 starts life5/damage9: sound request sees **-4**, final complete Hurt returns life0. CIL writes subtraction077e, calls sound0dde, and clamps zero only0fa1..0fa3. Frozen OriginalPlayerHurtText.ordinaryPrefix instead returns max0 early. prefix-life-boundary.json is the exact counterexample.

Correct pending contract is rawLife=oldLife-damage through sound/Blink and a sound boundary; raw<=0 skips blood, then the death branch zeroes and conditionally runs local KillMe. Root/Claude owns the old-helper/shared fix. This worker did not modify that file. Final positive replay explicitly computes/checks raw life at every sound request and clamps only after sound, preserving this intermediate without pretending the old Prefix field is exact.

The far-remote non-PVP fixture uses original Hurt's local-only immune gate: remote calls can repeat despite immune, eventually reach zero HP and bypass local KillMe. That declared method schedule is not a whole reachable local Player.Update or a local-death/KillMe proof. Other local timelines stay nonfatal. No death/loot acceptance is upgraded from these results.

## Compilation, controls and binding

Private canonical compilation builds13 project modules with only this task's LEAN_PATH. **21 distinct mutations of the two final formal source modules successfully compile and link, then are rejected at runtime** against original data: wrong gender/asset/extra RNG/gate/Stop/overlap/RNG source/pitch timing/remap precision/override pitch/volume/global/silent behavior, missing/doubled blood shrink, ignored physical budget, opaque-black survivor/final-sprite order, viewport and alpha errors. Compiler failures are not counted. Exact differences and binary/source hashes are in controls/results.json.

Controls use preserved Replay.controls-baseline.lean. Their two formal module source bytes are the final release bytes. Final positive replay additionally strengthens the existing raw-HP intermediate check; it does not change either formal module. Prototype C#/Lean errors, immutable-field bootstrap failures and the early smoke event-list alias mistake are retained, not included in counts.

**frozen-build/receipt.json binds actual copied sources, oleans, generated C, object files, equivalent link.rsp, executed link argument list, resulting binary and actual successful replay.** The binary linked solely from the frozen private object files passes the entire two native datasets. Project .o/.olean/C bytes are checked before and after linking/replay. No shared Lake product is read or written for acceptance. This avoids claiming current source hashes for an unrelated cached global object.

## Remaining integration boundaries

Root/Claude must replace GUI fixed-hit playback, thread the common client sound state/independent pitch stream, insert sound between text/raw-life and blood exactly once, retain shared Dig aliases, persist draw survivors/all-cohort occupancy and route special dust separately. Local death/KillMe, bone/frost shaders, special mounts/voices/DST, child-safety transformations, unrelated dust and actual device/GUI acceptance remain explicit boundaries. No new Codex work is started after this release.
