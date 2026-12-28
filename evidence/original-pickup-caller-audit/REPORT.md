# Pickup caller audit — release

This audit changes no production code. It supplies original-desktop CIL, complete original GrabItems/GetItem caller executions, and an independent private compilation/replay of the production event producer. Source is actual Terraria.exe d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0, identity-renamed for the existing private Mono RPC host. All original install/world/FNA hashes checked before/after successful native runs match.

## Delivery result

Two audio modes each execute16 declared initial caller cases with3 continuous complete GrabItems calls: **32 cases /96 caller steps**. No per-step RNG, inventory or world answers are reset or supplied. One declared seed42 starts each independent Player/inventory/world case. Audio resources are retained by the same process; this is not32 complete application boots.

AudioOn `run-audio-on-cbsejg1_`:

- 48 complete steps,1840 balanced call entries/returns.
- 31 actual sound requests/returns,31 resolved instances,34 individually observed legacy-sound Next calls.
- 54 total pickup Next calls:34 audio +20 ordinary heal/mana text calls.
- No legacy exceptions; finish sentinel present.

AudioOff `run-audio-off-40tdz1lq`:

- The identical48 calls and1840 balanced entries/returns.
- The same31 original sound requests, all gated to null by unsupported audio.
- Zero legacy-sound Next calls;20 actual heal/mana text samples remain.
- No legacy exceptions; finish sentinel present.

Private production-event replay:

- Initial source7117f8a079e01870f6a50cc5c50eead7ecf3b1119680c2ac57648cf119a709db compiled successfully and matched47/48 steps. Encumbered step1 produced one extra ordinary sound7 because preventAllItemPickups was absent. This is a runtime-detected counterexample after successful compilation, preserved with original source, copied dependency oleans and logs in `formal-before-encumbering/` and `formal-comparison-before-encumbering.json`.
- After Root added the real optional prevent input and complete exception-ID set, current production source **c1ec80a3648592616f446155a94c7d6b02c1a1f54e56fd28ecc0ea699f627354** compiled privately and matched **48/48** actual event arrays. The true encumbered input is passed, without suppressing or deleting its native observation. Evidence: `formal/` and `formal-comparison.json`.
- No shared lake/app build was run by this agent. The exact production source snapshot and its transitive existing compiled dependencies were copied into the private formal package before compilation. Parent owns full Session/desktop integration and reports its results separately.

## Cases and observed event sequence

All events below are first-call events; steps2/3 have no new sounds/text, including the retained partial drops when destinations have become full.

| declared case | actual requests | AudioOn final RNG cursor | remaining world stack |
| --- | --- | ---: | --- |
| single stone3 |7|1|none|
| one stone drop split into3 slots |7,7,7|3|none|
| stone partially fills last available slot |7|1|stone3×3|
| full inventory |none|0|stone3×5|
| two world slots2/9 |7,7|2|none|
| void bag split into3 slots |7,7,7|3|none|
| last void slot partially filled |7|1|stone3×3|
| coin promotion/cascade |38,38,38|6|none|
| ammo occupied+empty split |7,7,7|3|none|
| empty ammo slot |7|1|none|
| heart/star/stone/heart/star by world slot |7,heal,7,mana,7,7,heal,7,mana|13|none|
| already full life/mana heart/star/heart/star |7,heal,7,mana,7,heal,7,mana|12|none|
| heart/star with all100 text slots busy |7,heal-request,7,mana-request|2|none|
| grabDelay2 on all3 drops |none|0|all3 retained|
| selected slot empty and animation2 |none|0|all3 retained|
| preventAllItemPickups=true |7,heal,7,mana|6|ordinary stone3 retained|

Inventory/vault/world/player/text-pool/full56-entry RNG snapshots remain in the raw event data. Input row syntax `[slot,type,count,space?,delay?]` declares native item defaults followed by exact count or maxStack−space. Ordinary test items are stone3/dirt2; ammo97; coins71→72→73 promotion. Actual original SetDefaults constructors and all original NotifyItemPickup calls run.

## Exact source conclusions

1. `GrabItems` loops world slots0..<400. Delayed/shimmered/reservation/unacceptable gates precede pickup. Overlap pickup is local-only and blocked by selected inventory slot being empty during an item animation. It invokes complete `PickupItem`, not a synthetic transfer loop. Pulling and actual collection are separate branches.
2. Normal `GetItem` delegates to FillAmmo, occupied main/coin slots, hotbar/empty search and then VoidVault. Each actual accepted transfer may emit its own sound. A partial occupied-slot fill returns false and continues while retaining its already emitted sound. Therefore a frame-end collected Boolean or one event per world drop loses information.
3. Ordinary main/void slot transfers use global type7; coins use global **type38**. Each ordinary type7 call consumes one Next(-10,11) for pitch when audio is supported. Coin38 selects Next(5), then pitch Next(-40,41)×float32 .002; original starGame=true additionally scales volume by.15. Current ordinary fixture starGame is false. Parent's independent sound helper owns these algorithms.
4. FillAmmo occupied transfers emit7 before mutation and honor NoSound. The empty-ammo branch writes/logs/PopupText/DoCoins first, then emits7 **without checking NoSound**. Current world pickup settings have NoSound=false, so producer event counts match, but an arbitrary UI settings caller cannot assume identical gating/order. Root's store compatibility wrapper discards effects outside the world-pickup owner.
5. Each heart58 sound7 precedes Heal20/HealEffect and each star184 sound7 precedes mana addition, local ManaHeat and ManaEffect100. Life/mana clamping happens after the text call. Full life/mana does not prevent overlapping pickup, and the requested popup number remains20/100. The complete per-world-slot interleaving is now represented by the production effects array.
6. CombatText.NewText is a shared100-slot allocator. With space, this20×42 player consumes Next(-10,11), Next(-21,22). If all100 active, it returns sentinel100 before fonts, changes or RNG. Both full-pool heal/mana requests still occur and life/mana still change; their samples are zero. A producer effect is a request, not an unconditional two-sample skip. The parent split full shared CombatText allocation/lifecycle into a separate module; this audit supplies its complete CIL/input/font evidence only.

Fresh original CIL lies in `cil-cmb7x5e5/il`, with lifecycle expansion in `cil-yy705_q_/il` and inventory caller expansion in `cil-oqeenp1i/il`. Files retain instruction offsets, full method names and exception tables. `DumpPickup.cs`/`dump.py` reproduce these readonly dumps with private copies/hash guards.

## Encumbering inventory caller

Actual EncumberingStone is **4346**, not an older-version remembered ID. UncumberingStone is5391. `Player.ResetEffects` IL0e4b..0e4d clears preventAllItemPickups; `RefreshMechanicalAccsFromItemType` IL0073..007d sets it for4346.

`CanAcceptItemIntoInventory(WorldItem)` forwards its inner Item. The Item overload, when prevent is true, returns ItemID.Sets.IgnoresEncumberingStone[type]; otherwise true. `run-audio-off-gwh8mqch/pickup-metadata.json` exports the actual complete6196-entry table's true IDs once:

`58,184,1734,1735,1867,1868,3453,3454,3455,4143`.

`UpdateEquips` invokes RefreshMechanical for every carried inventory type at indices **0..<58**, with no stack-count test. Mouse slot58 is excluded; its separate block only checks football4743. A carried4131 enables the subsequent bank4 loop, which refreshes only item types marked WorksInVoidBag (plus original invalid-ID handling). The requested single real metadata query in `run-audio-off-dmtvf8go/pickup-metadata.json` proves **WorksInVoidBag[4346]=false**. Thus normal bank4 storage cannot activate EncumberingStone, even with carried4131.

GrantArmorBenefits also calls RefreshMechanical, but it is reached only after effective armor, unlocked/usable, expert and benefit gates. Artificially equipping a nonaccessory4346 was not tested or added as a normal supported path. The source caller is preserved in `MechanicalCaller_Player_UpdateEquips_2285.il` and `MechanicalCaller_Player_GrantArmorBenefits_2286.il`.

The runtime `encumbered` fixture directly declares prevent=true to isolate this gate. It is not a full Player.Update inventory-effect derivation test; that derivation is source-audited above and integrated by Root. Existing default callers remain unchanged when the optional new flag is false.

## Fixture / scope / retained cold failures

The native host physically copies the original desktop image and official FNA/dylibs. Cecil only renames its identity before adding readonly observation hooks/new RPC helpers. The previous released original-vs-identity audit found20204 identical method bodies and zero field differences; this task does not modify that release. Private FNA omits GPU-only SDL3 window attributes while preserving real Game/Main constructors and a hidden SDL dummy window; the recording SoundEffect backend captures actual original LegacySoundPlayer decisions without playing waveforms. It does not emulate clip duration or arbitrary audio lifecycle.

One-time managed resource inputs include the real AssetRepository/Loaded texture dimensions, inactive shader/camera projection and font inputs inherited from the earlier client protocol. A real original DynamicSpriteFont and FontPage set is constructed from complete original Combat_Text/Combat_Crit/Mouse_Text XNB metadata. Page textures hold real dimensions without GPU pixels. Original MeasureString, HealEffect, ManaEffect and CombatText.NewText execute unchanged. showItemText=false gates ordinary pickup PopupText at its original entry; this does not disable heal/mana CombatText. This setting qualifies the matrix and does not certify ordinary popup drawing/effects.

The initial ordinary wood9 fixture exposed first-TIMBER-achievement chat dependencies: first missing MouseText, then ChatManager.LayoutSnippets cold state. Both native failures, complete exceptions and input hashes remain at `run-audio-on-c387r717` / `run-audio-on-bf72afjm`. No NotifyItemPickup/achievement call was skipped or patched. The final ordinary test uses stone3, so this task does not claim the wood first-achievement UI branch is bootstrapped. Parent explicitly ended this resource expansion and retained it as a separate boundary.

Other boundaries: complete Player.Update/world evolution; engine timer decrements between these caller-only steps; pull-range movement; arbitrary modes/encumbering equipment injection; all unique/favorite/UI setting combinations; special pickup aliases/Nebula/ManaCloakStar dynamic matrix; physical audio; GPU text/drawing; full shared CombatText integration. Source CIL identifies heart aliases1734/1867, mana aliases1735/1868,4143's50mana and Nebula3453/3454/3455. Nebula's sound7 is position-based, not global, so future support must carry coordinates rather than only a sound type.

No production files, old evidence directories, original install/saves, Git/index or visible windows were modified. No network/API tools were invoked. Native file writes are sandboxed to the private run and real install/save reads are denied; the recorded primary sandbox policies are retained verbatim rather than retrospectively claimed to enforce additional gates.

## Released files

Stable contract: INTERFACE.md. Exact source/native/formal hashes and derived event arrays: release-results.json and source-sha256.json. Native outputs are immutable; reports and comparison artifacts are derived separately. This completes this bounded caller audit and releases this directory to Root, whose full application replays remain separate evidence.
