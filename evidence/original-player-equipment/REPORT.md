# Player equipment: character file records and equipment effects

2026-11-19, Claude session, bounded assignment from Root. Written: three new files under
`Lean4Terria/OriginalPlayerEquipment*`, the existing `Lean4Terria/OriginalPlayerFile.lean` (assigned),
and this directory. No other source, `.lake/build`, native code, GUI, installation or save was touched;
nothing was committed. Caller contract: `INTERFACE.md`.

Original: desktop `Terraria.exe` 1.4.5.8, SHA256
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, always a physical private copy in a
run directory, started under a write-jail sandbox with a private HOME; the user's Terraria save
directories are denied even for reading. No IL patch is applied in this delivery: the probe
(`EquipProbe.cs`) loads the unmodified copy and calls its methods by reflection. Each run directory
has `input-integrity.json` with the installed hashes before and after (unchanged in every run).

## Part 1 — character file

### Layout established from IL (`Player.Serialize`, release 326)

After the name: difficulty (1 byte), play time (8), hair (4), hair dye (1), team (1),
`hideVisibleAccessory` bits 0–7 and 8–9 (2), `hideMisc` (1), skin variant (1), life / max life / mana /
max mana (4 × 4), `extraAccessory` (1), nine more flags, tax and death counters, seven RGB colours; then
`armor[20]` and `dye[10]` as type (int32), prefix (byte), favourited (bool) — six bytes a slot, no
stack; `inventory[58]` ten bytes a slot; `miscEquips[i]`, `miscDyes[i]` alternating, type and prefix,
five bytes each; the banks; … ; `SaveTemporaryItemSlotContents` (flag byte, nine-byte items);
`CreativePowerManager.SaveToPlayer` (`true`, power id, payload … `false`); the minecart flags;
`CurrentLoadoutIndex` (int32); three `EquipmentLoadout`s, each `Armor[20]` and `Dye[10]` as
`Item.Serialize(w, true)` (type, stack, prefix, favourited: ten bytes) and ten `Hide` booleans.
`Player.Deserialize` reads the same for release ≥ 322 and runs `netDefaults` and `Prefix` on each item.

The module before this change already skipped armor and dye as 30 six-byte records and the misc
block as 50 bytes; it did not decode them and knew nothing about the loadouts.

### Evidence (zero tolerance)

`codec-c8rhacdx/native.json`, `codec-decode.log`: **4 characters written by the real
`Player.InternalSavePlayerFile` and read back by the real `Player.LoadPlayer`** (status Ok, the loaded
state equals the written one in the original itself): Bare; Copper (armor, prefixed and favourited
accessories, vanity, dyes, all five misc slots and two misc dyes, hidden bits 0, 3, 8, 9, `hideMisc`,
Demon Heart, changed life and mana); Loadouts (index 1, items with favourites and hidden flags in
loadouts 0 and 2, inventory items, cursor / guide / reforge items); Dead (dead with a respawn timer,
index 2, a buff). The plaintext is the file decrypted with the key the probe reads from
`Player.ENCRYPTION_KEY`. Lean's `decodePlain` of each plaintext equals the original's loaded player in
`armor`, `dye`, `miscEquips`, `miscDyes`, the ten hidden flags, `hideMisc`, `extraAccessory`,
`CurrentLoadoutIndex`, all three loadouts, and in the fields the module read before (name, 58 inventory
slots, life, mana, death, hair, skin). `encodePlain` with nothing changed returns the original bytes.
The Journey power ids and payload sizes (5 and 11 one byte, 14 four bytes) are the ones the original's
own registry lists; the loadout offsets only line up with them.

`readback-070j11cx/native.json`, `codec-verify.log`: **4 plaintexts written by Lean after declared
edits, encrypted and loaded by the real `LoadPlayer`: status Ok, and the loaded player equals the
edited state** in all the fields above. The edits (in `CodecReplay.lean`): a full gold set with
favourites, prefixed accessory, vanity, dye, hook and hook dye, hidden flags, Demon Heart, loadout
index and loadout contents on the bare character; everything unequipped plus a new cursor item (the
temporary section grows in front of the loadouts); a cursor item removed while the player dies (one
section shrinks, the death record grows); a dead player revived with new equipment. The original then
saved each loaded player again and Lean reads the same equipment from that re-save. Where the lengths
are equal, 7 bytes differ per file: the save timestamp, and in one file also the two Journey power
values, which the original resets on load. The other two re-saves are shorter because the probe
re-saves with empty cursor, guide and reforge slots.

`CompatCheck.lean` (built privately, runs): every existing use of the archive in `OriginalDesktop.lean`
compiles unchanged.

## Part 2 — equipment effects

### Rules established from IL

- `Player.Update` order and the pieces around the equipment: see `INTERFACE.md`. `Update` IL_0080
  copies `maxRunSpeed` to `accRunSpeed`; IL_2408..2416 clears `beetleDefense`, `beetleOffense`,
  `setSolar` just before `UpdateEquips`.
- `UpdateEquips`: slots 0–9 — `GetEffectiveArmor(i)`; skipped when air, when
  `IsItemSlotUnlockedAndUsable(i)` fails (slot 8: Demon Heart used and expert world or menu; slot 9:
  master world or menu), when `expertOnly` outside expert mode, or when
  `UpdateEquips_CanItemGrantBenefits` fails (slot 0 needs `headSlot ≥ 0`, 1 body, 2 legs, others
  `accessory`); then `GrantPrefixBenefits` for accessories and `GrantArmorBenefits`
  (`statDefense += defense`, `lifeRegen += lifeRegen`, `shieldSlot > 0` → `hasRaisableShield`, then
  type-specific code). Slots 3–9 — `ApplyEquipFunctional`. Then tails, of which the luck bonus
  (`+0.05` for the local player's Lucky Horseshoe) is in scope. Slots 13–19 — `ApplyEquipVanity`.
- `GetEffectiveArmor`: the slot's item, or for an empty slot the first non-air favourited item in that
  slot of `Loadouts[0..2]`; it is used when `CanShareArmor` holds and the search ends there either way.
  For slots 0–2 `CanShareArmor` is: right kind, and `DualEquipArmor[type]` or the type is not in the
  player's vanity armor slots.
- `UpdateArmorSets`: `ArmorSetBonuses.GetCompleteSet` — the sets listed under the head type, then under
  the body type; first one whose non-zero parts are all worn; its `Effect` runs.
- `GrantPrefixBenefits`: 62–65 defense +1…+4; 66 mana +20; 67 / 68 all crit +2 / +4; 69–72 all four
  damage classes +0.01…+0.04; 73–76 `moveSpeed`; 77–80 `meleeSpeed`.
- No item has `expertOnly` after `SetDefaults` in this binary (the gate is translated but never taken).

### Data (`gen_tables.py`, `tables.json`, `Tables.lean`)

From `survey-xesocg2_/native.json` — one run of the real `Item.SetDefaults` for all 6,195 item ids, the
real `ArmorSetBonuses.Initialize` / `BuildLookup` registry (170 entries, 64 benefit methods),
`ItemID.Sets.DualEquipArmor`, and 1,162 runs of the real `ResetEffects`, `UpdateEquips`,
`UpdateArmorSets` with one equippable item each on a fresh player (55 of them threw in this fixture and
are excluded) — and from `ilscan.py`, which lists every constant the IL of `GrantArmorBenefits`,
`ApplyEquipFunctional`, `UpdateEquips`, `RefreshInfoAccsFromItemType`, `RefreshMechanicalAccsFromItemType`
compares with an item type or a local (and the id ranges of their switches).

An item is **plain** when its type is in none of those comparisons, it has no wings, shield or expert
flag, and its single run changed exactly `statDefense` by `defense` and `lifeRegen` by `lifeRegen`:
512 of the 1,162 equippable items. 142 further items pass the IL test but changed something else
(music boxes and other field-driven effects); they are not plain. The model of the lookup
(head-as-head, then as body, then as legs, registration order) equals the original's `SetsContaining`
for all 243 item types that have an entry.

### Evidence (zero tolerance)

`effects-cmix2z2a/native.json`, `effects-replay.log`: **20 declared timelines, 2,998 updates** of the
real `ResetEffects`, `UpdateEquips`, `UpdateArmorSets` (with the two `Update` statements above
replicated by the probe). In the timelines of kind "exact" one original `Player` object lives through
the whole timeline. The original drew no random number in any update.

- **2,475 updates in which Lean reports nothing unsupported: all 42 modelled fields equal (103,950
  comparisons, floats by bits), and the original changed no field outside the modelled ones** except
  the declared inputs and three bookkeeping / visual fields (`luckNeedsSync`,
  `lastEquipmentBasedLuckBonus`, `vanityRocketBoots`). The comparison is against a dump of every
  primitive field of the player (1,035 fields).
- **521 updates in which Lean reports something unsupported:** the set found is the same as
  `GetCompleteSet` in the original (fields are not compared there). In 2 of them (Stardust and
  Forbidden sets) the original threw inside the update in this fixture (projectile setup); recorded,
  not hidden.

Timelines: the early armor progression changing one slot per update (19 sets completing and
breaking); 21 accessories with all 19 prefixes; every supported item alone (534 updates, the whole
plain table); all 170 registered sets complete (21 fully supported, 149 flagged); 400 seeded mixes of
set pieces (set detection); slot rules in classic, expert, master and menu (Demon Heart and Master
slots, wrong kinds, vanity slots, duplicates, stacking spikes); loadout-shared armor (favourited or
not, each loadout index, wrong kind, a blocking earlier candidate, a copy in the vanity slots,
dual-equip) and loadout-shared accessories (flagged); another local player; large base life and mana;
equipment on top of values a buff step left (float addition order); soaks of 900 / 500 / 300 random
supported states in the three world modes.

### Negative controls

`controls.py`, `controls/results.json`, `controls.log`: **86 single text edits — 23 of
`OriginalPlayerFile`, 58 of `OriginalPlayerEquipment`, 5 of the generated tables. All 86 elaborate,
compile to C, compile to objects and link into the replay; 80 are then rejected at run time by the
native records** (23 / 23 codec, 52 / 58 effects, 5 / 5 tables). A build failure is listed as such and
never counted as a detection: one mutant (`share-any-kind`) first failed to elaborate because my edit
left broken syntax (`controls/share-any-kind.build-failed-first/`); it was rewritten, built and run.
All mutant executables are kept (8.7 GB).

Codec controls cover record sizes, field offsets, favourite and prefix bytes, the hidden-bit order and
high byte, loadout index / order / stack / hidden flags, the Journey payload sizes, the temporary item
size, the minecart flag byte, and seven write-only faults. Effect controls cover both slot locks in
every mode, the kind test, twelve prefix faults, defense, life regeneration, shield, each translated
accessory, the luck tail, the set bonuses, the set lookup, loadout sharing, the base values, `apply`
ignoring its start state, and the two reporting rules (plain table, unsupported items).

Not detected, 6:

- `set-lookup-head-only`, `set-lists-as-head-only`, `set-needs-every-part`: equivalent on this
  registry. No registered set has head 0 (the 16 sets with a 0 part have no legs), so a complete set
  is always found in the list of its head type as a head; the body lookup and the head-is-optional
  case are translated from the IL but cannot be reached with the real data.
- `unknown-set-silently-ignored`: every registered set whose benefit is not translated has at least
  one piece outside the plain table, so the pieces already report it.
- `share-any-kind`: a shared piece of the wrong kind is rejected by `CanShareArmor`; without that test
  it would be "worn" but still grant nothing (`UpdateEquips_CanItemGrantBenefits`) and complete no set,
  so no compared field changes.
- `aglet-added-in-double` (one addition done in double precision and rounded): no tested state lands
  on a rounding boundary. This one is a real gap of the scenarios, not an equivalence.

## Failures and corrections kept

- `effects-replay-first.log`: Band of Starpower gave `statManaMax2` 60 where the original has 80 — I
  had written +20 from memory; the IL (`ApplyEquipFunctional` IL_1164) and the original say +40. Fixed;
  control `starpower-twenty`. The same log shows `setSolar` changing under a tungsten set: the probe
  kept one player through a timeline that had worn a solar set earlier and did not replicate `Update`
  IL_2408..2416. The probe now does, and flagged timelines use a fresh player per update.
- `superseded/codec-v3ykddrz`: first codec capture; `LoadPlayer` returned status 2 for every file
  because `PlayerFrame` needs item textures, and the Journey registry was empty. The fixture now gives
  every item a loaded 32 × 32 texture asset object and runs the game's own `CreativePowerManager.Initialize`.
- `codec-verify-first.log`: my first check demanded equal lengths for the original's re-save.
- `survey-capture*.log`: the first surveys stopped on items 269–271 (they read `Main.player[myPlayer]`)
  and on an empty set lookup (`BuildLookup` not run); both are now part of the declared fixture.
- Scenario mistakes found by the replay itself: a timeline I had declared fully supported contained
  Mining pieces and the Shield of Cthulhu, which the module correctly reports as unsupported; and
  prefixes on vanity accessories, which the original refuses (1,442 slots in the first capture).
- `manifest.py` refused to write the hashes once: the compatibility check had been built before `update`
  was split into `reset` and `apply`. It was rebuilt from the released sources and runs
  (`superseded/build-compat-before-apply-split/` is the old one); all three replays were then run again.
- `superseded/` holds every earlier capture. One thing was deleted, against the instruction not to
  delete large products: the partial directory of an aborted first control run (17 mutants, about 2 GB),
  removed before the rerun. Everything else, including all mutant executables of the final run, is kept.

## Seams and boundaries of the native side

- Fixture state: an uninitialised `Main`, real `Initialize_TileAndNPCData1/2`, real
  `ArmorSetBonuses.Initialize` and `BuildLookup`, `Main.player[0]` (and `[1]`) present; for the file runs
  item texture asset objects without GPU resources and the real Journey registry.
- Not the whole `Player.Update`: the three real methods are called in its order with two of its
  statements replicated. What `Update` does between them (buffs, mounts, merman / werewolf, luck update,
  armor lights) is not run, and nothing after `UpdateArmorSets`.
- File runs use the real save and load methods end to end; the AES step outside them is .NET's with the
  game's key.

## Not covered

- Whole `Player.Update` / in-world behaviour; anything that consumes the flags (movement, double jumps,
  fall damage, thorns, mana cost, damage and crit application, regeneration timing).
- Items outside the supported list (629 of the 1,162 equippable ones) and 45 of the 64 set benefits:
  reported through `unsupported`, their generic defense and life regeneration applied.
- Conditions the single-item survey did not vary (wet, time, biome, held item, health); the plain rule
  relies on the IL scan for those.
- `ApplyEquipVanity`, dyes, `miscEquips` effects (pets, mounts, hooks), info / mechanical accessories
  from the inventory, `UpdateArmorLights`, and the `UpdateEquips` tails other than the luck bonus.
- Loadout switching; favourited accessories shared from another loadout (reported, not applied).
- `Item.Prefix` validation on load; journey, mediumcore and hardcore characters are still refused by
  `decodePlain` as before.
- Session / Desktop wiring, inventory-to-armor UI, full build, regression, GUI and package acceptance:
  Root.
