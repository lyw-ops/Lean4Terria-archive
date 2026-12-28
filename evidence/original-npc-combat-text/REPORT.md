# NPC CombatText owner integration

Status: **RELEASE**. The five formal files are handed back to Root; this worker will not edit them further. Final exact source/artifact hashes are in RELEASE.json; all evidence is covered by sha256-manifest.json.

## Changed behavior

Four existing owner modules and new `OriginalNpcCombatText.lean` allocate into the real pure shared CombatText pool at each ordinary NPC strike. Sword, rapier multi-target/two-pass stab, Guide arrow, town contact and bird contact thread the pool and original random stream before hit dust and loot callbacks. The old no-font tuple APIs remain available. Font measurement errors expose an explicit boundary before damage/effects or subsequent hits. The fixed NPC contact/npcProj owners normalize owner=255/fromNet=false; generic Starter strike keeps its explicit caller flags.

The exact integration contract and caller argument/result shapes are in INTERFACE.md. Global pool ownership, fonts, world floating-text clock, Guide bridge, Combat/Session/Desktop and actual drawing remain Root's integration work.

## Original program and execution scope

The physical desktop Terraria.exe is version 1.4.5.8, SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`. No Terraria CIL is patched, renamed or skipped. Reflection invokes complete original StrikeNPC_Inner and BeHurtByOtherNPC -> StrikeNPCNoInteraction -> StrikeNPC -> StrikeNPC_Inner, including their real HitEffect/checkDead calls. Fresh Cecil dumps include these methods, full HitEffect/checkDead, DamageVar and, in the final capture, CalculateDamageNPCsTake.

Each run uses physical private copies, .NET8, a private HOME/TMPDIR, deny-network/write-restricted sandbox, denied real Terraria save reads, and before/after hash guards for installed desktop/server/FNA. Main is a declared uninitialized managed container; real Player/NPC/Dust/CombatText constructors and Main.Initialize_TileAndNPCData1/2 are used. This is original-method execution with declared resources, not complete desktop Main construction, GPU/window startup or gameplay acceptance.

Real Combat_Text and Combat_Crit XNB glyph/kerning/page metadata are copied read-only from the previously verified font extraction. Original ReLogic DynamicSpriteFont/FontPage/SetPages and Loaded Asset containers perform actual MeasureString; texture values contain original dimensions without GPU allocation. Each font has 38,636 glyphs and 160 pages. Runtime ReLogic.dll SHA `06495da4a47931ee6ddd4b817c12f16c2b28802edd1875846f678a508daa1a68` matches the verified embedded desktop resource. The existing private recording FNA seam SHA `eca3787aa08465d466c47ba17778fd90373fad65d6ddce2f249b41de2ec92627` supplies managed FNA types; it is distinct from installed official FNA `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171` and is not a full GPU/audio proof. SoundEngine's real IsAudioSupported=false path is declared.

NPC bodies remain off viewport while real HitEffect executes. Main.dust contains real objects including sentinel6000. Thus native validation covers the original offscreen dust gate, not visible hit-particle allocation. NPCs are nonfatal with life500000: native loot/death resources and whole NPC.Update are outside this audit. Matrix generic ordinary type0 plus smoke type1/22/74 and continuous actual town22/bird74 are declared initial state, not guessed SetDefaults values. Classic no-realLife/non-special-NPC branches are the contract.

## Results

| Native capture | Complete owner invocation attempts | Continuous ticks | Other-owner NewText attempts |
| --- | ---: | ---: | ---: |
| npc-text-cpz4of3h | 1536 StrikeNPC_Inner | 750, five carried pools | 70 |
| npc-text-iarpm4lq | 96 BeHurtByOtherNPC | 300, town and bird carried pools | 28 |
| npc-text-l1t5ksfe | 96 high-damage BeHurtByOtherNPC | 0 | 0 |

Total: **1728 invocation attempts, including 144 deliberate font-null exceptions and 1584 completed calls; 1050 continuous ticks and 98 earlier other-owner allocation attempts**. All tracked outputs match formal compiled execution. The retained high-damage native console line says +300 ticks; its actual ownerTimelines array is empty and it contributes zero ticks, as recorded in native-statistics.json.

The main Cartesian matrix covers empty/99/full100 pools, normal/crit, friendly/hostile/fromNet colors, netMode0/2, NoPooling both values, gravity+1/-1, present/absent font, inputDamage7, 9999 with owner255, 10000 with owner0 and lifeMax1. Font-null on an available slot is an expected error; full/server/strike gates do not access the missing font or consume text RNG. Final high-damage contact96 uses damage70000 (DamageVar remains >=9999), exercising the real fixed-owner gate through the full wrapper chain.

For each tracked stage the replay compares all 100 Entries: active/text, position/velocity/alpha/scale/rotation Float32 bits, alphaDir, exact Color/lifeTime/crit/dot; all 56 RNG table cells, cursor and actual bounded sample count; NPC life/justHit/velocity and exposed town panic values. Timelines carry formal NPC, pool and stream independently between calls, use independent full100 pool advance, and do not refill particles/text/random from native outputs each tick. Only the declared position/gravity/eligible-contact inputs are updated. Contact timelines reset immune255=0 each tick as an explicit eligible-call schedule; they are not a full NPC.Update immunity-timer claim.

The final public-API checks additionally exercise sword ItemCheck and melee result propagation, two fatal stab hits with 99 occupied slots and subsequent callbacks, the second stab pass, Guide arrow and Bird.update output propagation, callbacks observing the pool immediately after each text, and text-font boundaries stopping callbacks/immunity/timeLeft/later hits. Synthetic callbacks are ordering checks, not an original death/loot execution claim. Generic legacy strike API matches 64 original no-font assumed-free comparisons.

Final candidate: **23 distinct formal-source mutations successfully compiled and linked, then failed at runtime on real-data or public-caller comparisons**. They cover fixed-owner inheritance, friendly/fromNet/crit/DOT color and flags, final damage amount/current body, both strike gates, real pool vs static samples, discarded pool/server gate/font fallback/continued damage, town panic before text, and every owner propagation path. Each negative has an exact first difference and binary/source hashes in controls-final/results.json. No compile or link failure is counted.

Private compilation built 33 project modules and C objects, then linked and ran the formal modules. No shared .lake/build product is used for acceptance. Core CombatText, Channel and Health hashes remain unchanged. Build/replay receipts, full native resources, binaries, method dumps, source snapshots, data hashes and actual differences are retained.

## Preserved failures and known boundaries

* `owners.log` / npc-text-4o7gy1kw: original StrikeNPC wrapper first failed at NetMessage.SendData's null managed lock. The successful follow-up initializes real MessageBuffer, RemoteClient and RemoteServer containers through real constructors, with no active connections; original networking methods still run. This is local inactive-network bootstrap, not multiplayer correctness.
* Replay syntax/type errors and a high-damage callback test's initial mistaken RNG expectation remain in private logs. The corrected high-damage test isolates text with the ordinary empty callbacks. Compiler failures do not count as negatives.
* `controls/` preserves 20 fully compiled/linked/runtime-rejected controls for the earlier valid draft. `controls-fixed-owners/` is a stopped intermediate rerun and contributes no final-control count. Final acceptance uses `controls-final/` only.
* Existing Guide22 death / unported loot Except.error boundaries remain. No unsupported branch is silently converted to successful text/loot. Do not resume a world after an unsupported exception and claim an exact partial state beyond its exposed result.
* Bird has no distinct immune255 state yet; Root confirmed its existing Actor Nat is local-player immunity and will add a separate NPC-contact timer. This audit deliberately does not reuse that field or claim the current caller has that timer.
* realLife, Red Hat Skeletron, special town partners/bosses, retaliatory Dryad contact, PvP and multiplayer packet delivery are outside the normal-NPC contract. Whole app/GUI/font drawing acceptance is Root-owned.
