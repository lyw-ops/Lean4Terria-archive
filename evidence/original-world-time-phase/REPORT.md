# World time phase2: helper RELEASE

This release adds the post-town-check Main.UpdateTime phase coordinator, StartNight/StartDay state work, natural event scheduling, meteor continuation and town census interfaces. **Root integration and whole UpdateTime/client acceptance remain outstanding.** No existing production caller was edited. No shared Lake target, GUI, Git, network/API call, original installation or real save was changed.

## Accepted evidence

| Capture | Declared persistent input / scope | Result |
|---|---|---|
| capture-uk6bi2du/native.json | HP100/120/400/500, defense12, Classic, four dawn and four dusk sequences; one ordinary7200-invocation daytime census; real town slots22/17/19/20/37 | 9 traces /7264 phase invocations |
| capture-zliytk9k/native.json | Complete original StartNight seed search selected Eye1, blood2, meteor35; starts53999 then persists8 updates each | 3 traces /24 invocations |
| capture-wwg5gt13/native.json | Complete original Eye, twins125→126, downed/first-kill Deerclops calls; meteor ambience, dropMeteor(false) on empty grid, lowTiles shower; Old Man census and QuickFindHome | 9 traces /45 invocations |
| capture-02w8jjky/native.json | HP100/120/400/500 census, rate24 threshold;20 dawn party seeds, blood life120/121, moon phase4, manual/queued lanterns | 30 traces /110 invocations |

**51 traces /7443 persistent invocations pass.** Final executable and object/source binding are in `build-final/receipt.json` and `replay-receipt.json`; `positive-release.log` ends in7443. `release-paths.txt` and the per-group provenance files bind lossless streaming partitions to each untouched native JSON. Streaming only limits parser memory; it does not reconstruct native state or reset the Lean simulation between rows.

Each trace initializes Lean from the declared input once. Both sides advance the same clock by the declared dayRate once per phase invocation. Comparison checks every Main.rand table entry (56 incl unused zero) and cursor before/after each invocation; raw Float64 clock bits / day / moon; Float32 starfall bits; scheduled Eye/mech/meteor, meteor count and ambience latch; checkForSpawns/priority; all697 town eligibility flags; blood/eclipse/dial cooldowns; angler quest/finished; five critter values; party flags/cooldown/selected slots; lantern flags/cooldown; badger/cake flags, tree shakes and tileBlockLight718. The callback tests additionally check the full phase state/RNG immediately **before** each actual external callee.

There are16 actual callee boundaries:8 original bestiary reports,4 complete SpawnOnPlayer calls,1 ForceEntitySpawn,1 dropMeteor,1 NPC.NewNPC and1 QuickFindHome. At these explicit boundaries the test driver supplies the **actual callee's resulting stream and owning actor/state projection** to `resume`, as the API requires; it does not claim to implement those external algorithms. All other phase state advances independently; there is no per-row outcome/RNG/NPC reset or production native-answer reader. SpawnOnPlayer searches fail to create an actor on the deliberately empty grid; OldMan NewNPC does create type37. Successful boss placement/AI or successful meteor world generation is not established. The native observer records method identity/entry/return, not evaluated argument arrays; ID/zero-ai call operands are separately visible in the exact source CIL.

The extra party matrix actually starts three genuine parties (seeds11,18,19), selecting slots[7,0], [8,13], [13,3]. This exercises original LINQ random-key evaluation per eligible NPC and the tail RNG; it is not just the no-party branch.

## Original source and host contract

All accepted hosts physically copy the **desktop** Terraria.exe, SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`; no server-image substitution or identity rename. Official FNA is unchanged, SHA256 `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`. Embedded ReLogic is extracted from that private desktop copy. Each native directory has `input-integrity.json`, verifying installed desktop/server/FNA hashes before/after; the runtime sandbox denies network, writes outside that private run and reads of Terraria installation/real saves. Source/runtime copies are physical regular files.

The phase harness adds a separate method copied exactly from original UpdateTime IL0758..end, initializing only the original entry-time local1 from a declared parameter. **It does not execute UpdateTime's earlier weather/event/travel prefixes.** Original StartNight, StartDay, HandleMeteorFall, SpawnTownNPCs, predicates and the actual called leaves execute complete bodies. Original methods remain intact except read-only boundary observations at17 call sites in the relevant Main methods. NPC/WorldGen callee algorithms are not replaced.

`cil-parity.json` in all four accepted captures verifies **all20204 original method bodies**, including locals/EH, after removing only the declared observations and normalizing short/long branch encoding. It also compares the added phase method against an independently reconstructed exact source tail (including its two-instruction declared-input prefix). Four runs give80816 original-body comparisons and4 exact phase-copy comparisons. No gameplay body is replaced with a constant or dummy sample.

This is a managed no-GPU fixture, not normal desktop GPU startup: Main.instance is an unconstructed real Main object with explicitly prepared fields; no Main/Game ctor or Draw is claimed. Real Player and Projectile constructors, original tile/NPC tables, original ContentSamples.Initialize, a real546-entry populated BestiaryDatabase and real tracker are initialized. Texture/font resources use actual shipped dimensions and Mouse_Text glyph metrics with Loaded asset containers and explicitly declared no-GPU texture storage. Actual ambience constructor runs after a bootstrap seed; every trace then receives its declared seed once. Sparse non-actor fixtures create the exact empty cells needed by Mystic Log scanning. Actor/meteor/housing fixtures create a4200×1200 grid of distinct real empty Tile objects. NPC AI, Player.Update, full outer weather, lighting, sound, draw and save/load are outside these phase-only captures.

## Source facts that matter to integration

* `Types.lean:287` predicate names the **blocked** condition: lunar event / NPC398 / countdown / lanterns. The original misleading method name must not be interpreted as permission.
* `OriginalWorldTimePhase.lean:37` and `:90`: dawn returns through meteor handling; dusk returns through town census. Time is not added by this module.
* `Transitions.lean:30` Eye eligibility uses active statLifeMax>=200 and defense>10, then the random roll, then4 town NPCs. Blood moon uses statLifeMax **>120**, not>=120.
* `OriginalWorldTimePhase.lean:42`: already-downed Deerclops performs Next(4); first-kill eligibility does not. Live townNPCs is the original **Int** and the gate is<=0. This corrected an initial draft inversion caught by actual execution.
* `Town.lean:131` home repair precedes counting that same physical NPC slot. `Town.lean:112` latches all five inventory/life eligibility booleans before the original bestiary report. New OldMan is not retroactively included in that census.
* `Town.lean:149` counter adds1 and compares integer7200/WorldGen update rate, capped24 by the actual source predicate. This is not7200 ticks of dayRate accumulation.
* `Events.lean:46` natural birthday order samples one Next() key for every party candidate, preserving stable tie order. Party candidate count differs from town census and travel counts.
* `OriginalWorldTimePhase.lean:124` resumes meteor failure only after the real callee: false→Next(3), optional shower Next(650,751)*4. The *4 here is after sampling; the separate Clock travel bound's *4 is inside its range bound.

Fresh CIL is stored in the accepted hosts' `il/` directories, including the complete Main.UpdateTime / StartNight / StartDay / SpawnTownNPCs / HandleMeteorFall bodies, helpers, SpawnOnPlayer / SpawnMechQueen / dropMeteor / QuickFindHome / GetEffectiveDye, original special-seed getters and birthday achievement. Older dump directories retain the initial reading history; method names/signatures, not rewritten assembly RIDs, identify corresponding methods.

## Compiled runtime negatives

`negative-results.json` and each `controls/*/receipt.json` show **19 distinct production-source mutations** that all compiled to Lean/C, linked, and were rejected during runtime comparison. `negative-release-results.json` repeats those exact binaries against the final four accepted captures, again19/19. Compiler errors are not counted as negative success.

The mutations cover duplicate clock advancement, inclusive dusk/dawn boundaries, skipping post-dusk census, reversing Deerclops roll ownership, dropping the second twin, retaining Eye flag, dropping meteor prefix clear, inverted meteor return, inverted event blocking, census threshold/counter/sample, nurse threshold, blood threshold, Eye defense, extra star draw, wrong meteor count and wrong angler filter. Their exact first differences and hashes are recorded. This is a behavioral check against original outputs, not a test that merely restates implementation definitions.

## Preserved failures and limits

No cold failure was swallowed. Early runs retain null tiles in Mystic Log scan; ZoneSnow field-vs-property error; missing real BestiaryDB; missing players during ContentSamples; attempted unnecessary Mount/full-entity bootstrap resource failures; missing ambience singleton / initial RNG; missing projectile slots during NewNPC. A rejected callee-return instrumentation experiment produced InvalidProgram on SpawnOnPlayer; accepted captures instead observe caller boundaries and keep the callee intact. The early snapshotter also retained mutable array references; those old results are **not accepted**. Accepted outputs clone arrays/lists and explicitly reset per-fixture globals; the stale meteor-count fixture was likewise recaptured. Diagnostic raw files/logs remain under the task directory.

No whole-game completion claim follows from this release. Root still has to integrate Clock/weather and this phase once, persist/import all new fields, implement/route each typed actor/world continuation, apply chat/achievement/network/home effects, and perform whole Main.UpdateTime/session replay. Actor AI/placement, successful meteor generation, full housing, invasions and bestiary ownership are delegated boundaries. Hard-boss natural announcements, solar eclipses, many special-seed/unlock/inventory-rich census and seasonal-event combinations have source translation but lack broad dynamic matrix coverage here. Network modes and rendered effects are not jointly accepted. Eligibility flags alone do not deliver full town arrivals.

## Ownership / release

The five new formal files and `.lake/original-world-time-phase/` are RELEASED and no longer being edited by this agent. Existing released modules and Root callers were not edited. `source-sha256.json` binds all formal sources/dependencies, scripts, accepted native binaries/results and verification receipts; `RELEASE.json` binds that manifest. Parent owns subsequent integration; no further Codex subtask is started here.
