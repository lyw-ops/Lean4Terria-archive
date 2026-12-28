# Pickup caller events — native audit contract

Scope: evidence only under this private directory. Production Items/Session/Desktop and all earlier release directories remain read-only. Native source is original desktop Terraria.exe SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.

## Native datasets

- `run-audio-on-cbsejg1_`:16 independent initial inputs ×3 consecutive complete original `Player.GrabItems(1)` calls, audio supported.
- `run-audio-off-40tdz1lq`:the same declared inputs/calls with audio unsupported.
- `run-audio-off-gwh8mqch/pickup-metadata.json`:one readonly export of the complete IgnoresEncumberingStone table's true IDs.
- `run-audio-off-dmtvf8go/pickup-metadata.json`:one readonly query of WorksInVoidBag[4346], false.

These are complete **GrabItems/GetItem caller** executions, not full Player.Update/world frames. No world Items phase or timer decrement runs between the three calls. Each case starts with a new original Player and WorldItem objects and one declared RNG seed42. State then advances without per-call reseeding or inventory/world answers fed back. Separate cases explicitly reinitialize the Player/inventory/world/popup pool and RNG. The same process retains its declared managed resources and recording sound backend; type7/38 replace their reached instances without a duration gate, so this is not separate cold application startup per case. `cases.json` declares the initial inputs. A row `[slot,type,count,space?,delay?]` uses native default maxStack−space when space is given; no native result is used to choose later inputs.

The world/main/client fixture, physical-private original assembly identity rename, official private FNA hidden SDL dummy window and recording audio backend follow the released candle client protocol, with all projections preserved in this directory's copied source. Device seams do not replace any Player/GetItem/CombatText/LegacySoundPlayer algorithm. The host runs no full GPU draw or physical sound playback. Native writes and saves stay private; real Steam/save reads are denied to the gameplay process. No network/API tool is used. Exact source copies, source image and guards are retained per run.

Combat_Text/Combat_Crit/Mouse_Text fonts are read from real original XNBs; `fonts.json` retains complete pages/glyphs/kerning/spacing and `font-provenance.json` retains hashes. Original DynamicSpriteFont/FontPage constructors and SetPages initialize real measurement behavior. Only texture page GPU resources are dimension-only shells. No MeasureString/CombatText/NewText body is replaced. Ordinary item popup setting `showItemText=false` is declared; heal/mana CombatText remains enabled and executes fully.

## Exact producer events

The current world's `GetItemSettings.PickupItemFromWorld` has NoSound=false, NoText=false, NoCoinMerge=false, CanGoIntoVoidVault=true, LongText=false. A producer can return an ordered `PickupEffect` array alongside the final inventory/world state. Preserve **world item slot order0..<400**, then each actual destination-slot transfer's native order.

For normal carried merges:

1. After type/room/CanItemSlotAcceptPickup gates succeed, emit `sound(coin ?38:7)` **before** stack mutation. A partial fill still emits and continues to the next matching slot, so one world drop can emit multiple sounds.
2. Empty main/hotbar slot: emit the same request before writing it.
3. VoidVault occupied and empty slots: same type selection and one request per actual transfer. A partially transferred drop retained in the world emits no additional sound on later calls when all destinations are now full.
4. FillAmmo occupied slots: one type7 per actual compatible transfer, gated by settings.NoSound. FillAmmo empty ammo slot: write/log/PopupText/DoCoins first, then type7; this original branch does **not** check NoSound. The world setting is false, so the producer's normal world path still counts one. Arbitrary UI NoSound callers need their own exact contract.

All ordinary carried/void/coin/ammo sound requests above are `(type,-1,-1,style1,volumeScale1,pitchOffset0)`. Type7 resolves global SoundGrab and samples Next(-10,11) once when audio/gates allow it. Coin type38 uses its own legacy branch and two samples in these actual fixtures: Next(5), then Next(-40,41)×float32 .002; do not implement it by calling type7. Requests remain in the event array when audio is disabled; the audio helper gates them without consuming legacy samples.

For each overlapping heart58: `sound7 → Heal(20) → HealEffect(20,true) → CombatText.NewText → clamp life → TurnToAir`. Sound precedes both text samples. For each star184: `sound7 → add100 mana → local TryApplyManaHeat(.2,2) → ManaEffect(100) → clamp mana → TurnToAir`. The requested text amount stays20/100 even when already full. A health aggregate or a frame-end collected Boolean cannot preserve this interleaving. Interleaved example from `heart_star_mixed`:

```
sound7, healText, sound7, manaText, sound7, sound7, healText, sound7, manaText
```

Native CIL additionally identifies heart aliases1734/1867, star aliases1735/1868, ManaCloakStar4143 (50 mana), and Nebula pickups3453/3454/3455. They are not expanded into this task's native matrix or current producer implementation. Nebula's type7 uses the player's integer position instead of(-1,-1), so supporting it requires carrying request coordinates, not merely a type ID.

## Pickup gates

GrabItems skips inactive/shimmer-time/delayed/reservation-mismatched/unacceptable items before geometric pickup. In the direct-overlap branch only the local player can collect; an empty selected inventory slot while itemAnimation>0 blocks all pickups. There is **no life/mana-full overlap gate** for hearts/stars. Delay2 remains2 across this caller-only test because no world timer stage runs.

Encumbering: Player.ResetEffects clears `preventAllItemPickups`; RefreshMechanicalAccsFromItemType sets it for actual **EncumberingStone4346**. UncumberingStone5391 does not set that field. With prevent=true, CanAcceptItemIntoInventory returns the literal ItemID.Sets.IgnoresEncumberingStone[item.type]. Exact full true list:

```
58 184 1734 1735 1867 1868 3453 3454 3455 4143
```

UpdateEquips scans carried inventory **0..<58**, irrespective of stack count, and calls RefreshMechanical for every type. It excludes mouse slot58; the separate slot58 block only checks football4743. Armor0..<10 reaches GrantArmorBenefits and then Refresh only through original effective-armor/unlocked/expert/benefit gates; an artificially equipped4346 is not part of this matrix.

UpdateEquips scans bank4 when item4131 was found in carried0..<58, and then only for WorksInVoidBag[type]. **WorksInVoidBag[4346]=false**, so ordinary bank4 storage of this stone does not activate the gate. Do not invent a void-bag activation from the presence of4346 alone.

## Text pool / owner split

Main.combatText is a100-slot shared pool. NewText searches slot0 upward for !active. If all100 are active, it returns sentinel100 before fonts, mutation or RNG. If a slot is available, the noncrit/non-dot heal/mana path samples exactly two ranges derived from the hitbox: for20×42, Next(-10,11), then Next(-21,22). Busy slots are not reclaimed by GrabItems; the original CombatText.Update lifecycle owns reclamation.

Producer `healText`/`manaText` means an actual call request, **not unconditional skip2**. Root's separate shared CombatText owner must decide whether allocation succeeds and consume RNG at this exact event position. Ordinary showItemText PopupText is distinct from this pool.

Fresh complete CIL and metadata: `cil-yy705_q_/il/{NewText-791.il,NewText-792.il,clearAll-793.il,get_TargetScale-794.il,Update-795.il,UpdateCombatText-796.il,CombatText.metadata}`. The CombatText agent received these and the real font inputs; this task does not implement its lifecycle.

## Event data and independent comparison

`events.ndjson` contains callEnter/callReturn with actual arguments and call stack, soundRequest/Return with full pre/post RNG and resolved parameters, pickupRandomBefore/After for every reached Next in GrabItems, and per-step complete inventory/vault/world/player/CombatText/full56-table snapshots. No swallowed legacy exceptions are permitted. `native.json` summarizes the untouched event data.

`formal-comparison-before-encumbering.json` and `formal-before-encumbering/` preserve a successful private compilation of the actual production Items draft and its independent48-step event replay:47 matches and one runtime-detected encumbered counterexample. No shared lake/app build is run. The final `formal-comparison.json` and `formal/` privately compile the production producer with its last optional preventAllItemPickups input: **48/48 events match**, including passing true for encumbered. Source SHA256 is c1ec80a3648592616f446155a94c7d6b02c1a1f54e56fd28ecc0ea699f627354. The previous compiled runtime failure remains intact.

A frame's sound count must not be inferred from `collected`, number of drops, or net stack change alone. Native event order and the producer's ordered array are the reviewable contract.
