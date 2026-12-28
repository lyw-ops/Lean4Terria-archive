# Health CombatText shared-pool integration

2026-11-19. **RELEASED**. Only formal `OriginalPlayerLiquidHealth.lean`, new `OriginalCombatTextChannel.lean`, and `.lake/original-health-combat-text/` were written. Root retains all shared caller, renderer, resources, global pool and world-clock integration. No CombatText core edits.

## Final change

Health's two fixed popup skips now have an optional real TextChannel path. The generic channel holds the shared100-slot State, actual context, current body rectangle and real font measurement; it calls formal NewText(int), returning the updated pool/stream, created entry and actual allocation sample count. Full/server gates consume0. No additional skip2 is executed on the client path.

Health.Rng retains stream/draws and adds optional text plus an explicit boundary. skip now updates the record so it preserves both fields. A font error is recorded and the current Health operation stops at the correct point: after regen damage/count changes, before lava Hurt damage/cooldown/blood work. Later branches in Health.step avoid proceeding past that boundary. The caller must surface the boundary before continuing the world.

The default text=None API remains an assumed-free legacy popup contract: ordinary health requests consume the old two samples, with no font/pool requirement. Existing function signatures are retained. Signed negative division was corrected for BOTH paths, per Root's explicit clarification that compatibility must not freeze a proven arithmetic bug.

Formal SHA256:

| Source | SHA256 |
|---|---|
| OriginalPlayerLiquidHealth.lean | `62e3e2474ff80f2547cdcf27e1ddd31612ec6037ae9d0faa69d1637b07cdbb31` |
| OriginalCombatTextChannel.lean | `311120a84ca637146498b7dc6a60461d3732feb4e6dd7f5f3e5f16e6c120bf4f` |

`tested-source/` freezes the tested versions; `OriginalPlayerLiquidHealth.before.lean` preserves the old implementation. Read-only CombatText core stayed `4394727de94e100779357ed22cc93ef20d040be94bf4df6932397ccc35ef157d`.

## Fresh original CIL and actual method execution

Physical original desktop1.4.5.8 Terraria.exe SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, copied privately. No game method or original PE is rewritten. Fresh CIL is in each health run directory. Full original HurtLifeRegen, UpdateLifeRegen, Hurt, AddBuff, CombatText.NewText and UpdateCombatText execute via reflection. This is actual desktop source rather than a server assembly with client flags.

HurtLifeRegen subtracts statLife before requesting LifeRegen color (255,60,70,255), integer damage, false dramatic / true DOT at the integer-cast current body rectangle. Ordinary lava Hurt chooses DamagedFriendly (255,80,90,255), truncated actual damage, false/false, before subtracting life and before its later blood loop. The fresh full CIL confirms both sites and ordering; flags/colors are not inferred from old comments.

Real original DynamicSpriteFont/FontPage/Loaded assets use the full Combat_Text/Combat_Crit metadata from the released CombatText audit. No fake MeasureString or NewText is installed. Font dependencies retain the previously verified desktop embedded ReLogic provenance. Private dimension-only Texture2D instances avoid GPU resources. Audio support is explicitly false, and live players lie outside screen800×600 at camera0. Actual full Hurt blood NewDust calls execute but return sentinel without allocation due to the original viewport gate; the blood loop's NextFloat samples remain real. The model's retained scalar blood prefix is therefore compared under a declared condition where it is sufficient.

Players are real original constructor instances, Classic, no relevant equipment, nonlethal life/max500, no dodge flags, hitDirection0 and spectating−1. Body matrices include fractional positive/negative coordinates and widths20/21, heights42/43. Matrix netMode0/2 and NoPooling values are explicit; no real network connections are configured and the native sandbox denies networking. No KillMe side effects are claimed.

## Native cases and continuous proof

Authoritative original capture `health-m3_q1wq3/native.json`:

- **576 complete-method invocation cases**,192 each for HurtLifeRegen, UpdateLifeRegen and lava Hurt; empty/99/full100 pool, netMode0/2, NoPooling, both gravities, actual font absence and four amount/count/defense variants.
- **480 ordinary successful returns and96 expected real font exceptions**, with zero unexpected exceptions. Full/server cases can keep the font array null and still return without sampling. Free-slot missing-font cases actually throw; their partial Health/pool/RNG snapshots are retained, not ignored or labeled successful.
- Regen counts include nonmultiples and a case producing two text requests in one UpdateLifeRegen. A single available slot is consumed by the first request, so the second can correctly return full with0 extra samples.
- **48 text=None default API comparisons** under the explicit available-slot single-player contract match original Health and RNG, including corrected division.
- **Four independent180-step shared100-slot sequences /720 steps**, covering initially empty, initially saturated with later release, partial pool with earlier other owners, and repeated lava Hurt through cooldowns. **44 real original other-owner NewText attempts** occur before health, with their actual normal/dramatic sample counts and occupied slots.

The Lean side starts from declared input state/seed, carries its own Health, pool and RNG, and never feeds original post-step state back as continuation. All active and inactive100 Entries are compared, plus modeled Health scalars/arrays/flags, lifeRegenTime Float32 bits, exact full56-entry RNG table/cursor and actual sample counts. Body and phase setup are explicit declared inputs. Each continuous step executes complete original owner methods and complete UpdateCombatText. These sequences are not claimed as full Player.Update or full world/client scheduling.

Actual sample counts are derived from original UnifiedRandom cursor movement around bounded operations (each below55 samples), with no RNG method patch. Independent prefix/suffix NextDouble operations verify that Rng.skip retains channel/state across unrelated draws. A separate pre-existing-boundary marker check confirms skip preserves boundary as well.

## Proven signed-division correction

`division-counterexample.json` binds native case192. With OnFire, initial lifeRegenCount−119 becomes−127; original CIL div truncates −127/−120 to1. Result is life499/count−7 and popup"1". Former Lean `/` produces2, life498/count113. The now-uniform `.tdiv` follows the original on both client and default legacy paths. Compiled Mutant00 reinstates `/` and is rejected by that actual native input. No old evidence was overwritten or adjusted. No non-private Lean test assertion directly naming this counterexample was found; Root owns any downstream fixture assertion updates.

## Formal compilation, linking and controls

`build_replay.py` compiles11 dependency modules directly from current formal source to private olean/C/object files and links the private native executable. LEAN_PATH points only to this task's build/lib; no shared `.lake/build` is used. `final-build-and-replay.log`, `formal-replay.log` and `build-receipt.json` bind the final source and executable.

Executable SHA256 **08965cc149d4dfe8a54b30fcbe3ed65b0d86fc0a2cd5fa87c0e00ee21b8fc670**. All576 cases,48 legacy comparisons,720 continuous steps and field-preservation checks pass.

`run_controls.py` mutates the actual formal Health/Channel files in isolated canonical module roots, compiles BOTH modules and the replay, and links each variant. **18 compiled /18 linked /18 rejected at runtime**. Controls cover signed division, both owner colors/DOT flags, lost channel/boundary through skip, ignored channel, stale pool writeback, ignored server gate, constant-two counters, font-error fallback, wrong regen damage/error ordering, continuing after regen/lava boundary, incorrect rectangle/dimensions and wrong amount. Exact first differences, sources, commands and binary hashes are in `controls/results.json`. No compile failure counts as a successful negative control.

The first native bootstrap failed before measured methods because Main.rand was not initialized before Initialize_TileAndNPCData2's critter-cage animation. `smoke-capture.log` and its failed run remain. Corrected bootstrap initializes the real RNG before those original initialization methods; `smoke-capture-2.log` and the authoritative matrix run succeed. No original method was skipped or patched to hide a failure.

## Exact world clock fact provided to Root

Fresh `phase-audit/Main.DoUpdateInWorld_Inner.il` establishes NPCs00ad →Gores00cd →Projectiles00ed →Items010d →Dust012d →Leashed014c →**FloatingText016c** →**Time018c** →WorldGenAndInvasion01c8. FloatingText has its own SwapRandom and internally updates CombatText before PopupText, with netMode2 early-return.

WorldGenAndInvasion rejects netMode1 and otherwise invokes WorldGen.UpdateWorld. That method rejects generation/loading, then performs Wiring/TileEntity/Lunar work and liquid scheduling. Liquid.skipCount increments; when greater than1, Liquid.UpdateLiquid00d8 runs in its nested random scope and skipCount resets0. Thus ordinary liquid updates are every second WorldGen step from default0, after FloatingText and Time. These facts are read from actual source CIL, not inferred from GUI or update counts. Root still owns integration of this clock.

## Safety and release boundary

All native runs preserve before/after original Terraria.exe, TerrariaServer.exe and FNA.dll hashes. Original installation, old evidence and user saves are read only; private sandbox denies user-save reads and all networking and confines writes to its run. No GUI/window, network, Git or shared-build changes.

This delivery connects **only Health's existing regen and lava popup sites** to an optional real channel. Root owns the actual global pool, fonts, per-stage rectangle/context, owner order, pickup/NPC/player/projectile integrations, once-per-world floating-text update and renderer. Screen-visible blood allocation, audio-enabled hurt sounds, equipment, fatal KillMe/gore and full application/client/GUI acceptance remain separate boundaries. Do not describe this partial owner integration as all CombatText owners completed.
