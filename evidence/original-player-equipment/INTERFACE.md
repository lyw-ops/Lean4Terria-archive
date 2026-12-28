# Player equipment: character file records and equipment effects — caller contract

2026-11-19. Desktop 1.4.5.8, character file release 326. Files of this delivery:

| file | role |
|---|---|
| `Lean4Terria/OriginalPlayerEquipment/Model.lean` (new) | `Slot`, `Loadout`, `Equipment` |
| `Lean4Terria/OriginalPlayerEquipment/Tables.lean` (new, generated) | item fields, plain items, set registry |
| `Lean4Terria/OriginalPlayerEquipment.lean` (new) | `reset`, `apply`, `update`, `Effects`, `Context` |
| `Lean4Terria/OriginalPlayerFile.lean` (existing, changed) | reads and writes the equipment records |

Imports: `OriginalPlayerFile` now also imports `OriginalPlayerEquipment.Model` (no other new
dependency); `OriginalPlayerEquipment` imports only its two submodules. Nothing imports back.
Hashes: `source-sha256.json`. Root owns Session / Desktop wiring, joint build and acceptance.

## 1. `OriginalPlayerEquipment` data model (`Model.lean`)

```lean
structure Slot where item : UInt16 := 0; stack : Nat := 0; prefixId : UInt8 := 0; favorited : Bool := false
Slot.isAir, Slot.ofItem (item) (prefixId := 0) (favorited := false)
structure Loadout where armor : Array Slot /-20-/; dye : Array Slot /-10-/; hide : Array Bool /-10-/
structure Equipment where
  armor /-20-/ dye /-10-/ miscEquips /-5-/ miscDyes /-5-/ : Array Slot
  hideVisibleAccessory : Array Bool /-10-/; hideMisc : UInt8; extraAccessory : Bool
  currentLoadout : Nat; loadouts : Array Loadout /-3-/
Equipment.wellFormed : Bool
```

`armor`: 0 head, 1 body, 2 legs, 3–7 accessories, 8 Demon Heart slot, 9 Master slot, 10–12 vanity
armor, 13–19 vanity accessories. `miscEquips`: pet, light pet, minecart, mount, hook. The active
loadout lives in `armor` / `dye` / `hideVisibleAccessory`; `loadouts[currentLoadout]` is whatever the
file holds. Switching loadouts is not implemented (the fields are read, kept and written).

`prefixId` must be the prefix the item really has in game. The original runs `Item.Prefix` on load and
refuses or re-rolls a prefix the item cannot take (vanity accessories, armor); this module does not.

## 2. `OriginalPlayerFile`

Existing API unchanged: every call shape `OriginalDesktop.lean` uses today compiles against the changed
module (`CompatCheck.lean`, built privately). Additions:

```lean
Archive.equipment : Equipment                      -- decoded from the file
Archive.encodePlain … (savedAt := …) (equipment : Equipment := archive.equipment)
Archive.exportCopy  … (health := none) (equipment : Equipment := archive.equipment)
```

- Decoding now also reads `armor[20]` and `dye[10]` (type, prefix, favourite: six bytes a slot),
  `miscEquips[5]` / `miscDyes[5]` (alternating, type and prefix), the ten visibility bits, `hideMisc`,
  `extraAccessory`, `CurrentLoadoutIndex` and the three loadouts (ten-byte items with stack, then ten
  `Hide` booleans). To find the loadouts it walks the temporary item slots and the per-player Journey
  power section; a power id other than 5, 11, 14 (the three the game registers) is an explicit error.
- Encoding writes only equipment records that differ from the archive's, at the offsets they were read
  from, before the cursor-item and death-record splices. Every other byte keeps its value.
  `equipment.wellFormed` is required.
- Pass the session's current equipment as `(equipment := …)` on export; leaving it out writes the
  equipment the file came with.

## 3. `OriginalPlayerEquipment` effects

```lean
structure Context where expertMode masterMode gameMenu : Bool := false; localPlayer : Bool := true
                        statLifeMax : Int := 100; statManaMax : Int := 20; accRunSpeed : Float32 := 3
structure Effects where  -- fields named as in Terraria.Player
  statDefense lifeRegen statLifeMax2 statManaMax2 meleeCrit rangedCrit magicCrit extraFall spikedBoots rocketBoots : Int
  moveSpeed meleeSpeed meleeDamage rangedDamage magicDamage minionDamage manaCost pickSpeed
    accRunSpeed jumpSpeedBoost equipmentBasedLuckBonus : Float32
  noKnockback fireWalk noFallDmg hasRaisableShield hasJumpOption_Cloud hasJumpOption_Blizzard
    hasJumpOption_Sandstorm autoJump jumpBoost accFlipper autoReuseGlove accDivingHelm
    hasLuck_LuckyHorseshoe cactusThorns ashWoodBonus ammoCost80 spaceGun shadowArmor crimsonRegen
    anglerSetSpawnReduction : Bool
  extraAccessorySlots : Nat
  armorSet : Option String            -- Benefits method of the complete set
  unsupported : Array Unsupported     -- slot, item, reason

reset  (equipment) (context := {}) : Effects                 -- what ResetEffects leaves
apply  (start : Effects) (equipment) (context := {}) : Effects   -- UpdateEquips + UpdateArmorSets
update (equipment) (context := {}) : Effects                 -- apply (reset …) …
supported (item : UInt16) : Bool;  stats (item) : Option ItemStats;  completeSet head body legs : Option String
slotUsable, effectiveArmor, grantPrefix
```

### Where it sits in `Player.Update`

`ResetEffects` (IL_2006) → `UpdateDyes` → `UpdateBuffs` (IL_2281) → … → `UpdateEquips` (IL_248f) →
`UpdateArmorLights` → `UpdateArmorSets` (IL_264b) → … → `UpdateLifeRegen` (IL_3228) → `UpdateManaRegen`.

- With no buff contribution: `update equipment context`.
- With buffs: `apply start equipment context`, where `start` is `reset equipment context` with the
  buff step's additions already applied to the same fields. Float additions are done in that order;
  doing equipment first changes low bits.
- `context.statLifeMax` / `statManaMax` are the player's base maxima; `accRunSpeed` is `maxRunSpeed`
  as `Update` IL_0080 copies it (3 before any change by the caller).
- `Effects.lifeRegen` is the equipment's addition to `Player.lifeRegen`, to be given to the life
  regeneration step; `statLifeMax2` / `statManaMax2` are the effective maxima; `statDefense` the total
  from equipment. Nothing here clamps (`statManaMax2 > 400` and the like happen later in `Update`).

### The rule about `unsupported`

`unsupported = #[]` means every worn item and the complete set are translated: all fields then equal
the original bit for bit and the original changes no other field (apart from the visual / network
ones listed in the report). A non-empty list names what was not applied: the generic `defense` and
`lifeRegen` of those items are still added, their type-specific effect or the set bonus is not.
Root decides what to show the player; do not treat a non-empty list as "no effect".

Supported today (`supported item`): 512 plain items (armor and accessories whose only effect is
defense / life regeneration, among them the Copper, Tin, Iron, Lead, Silver, Tungsten, Gold, Platinum,
every Wood family, Ash Wood, Cactus and Pumpkin pieces, Mining Helmet, Shackle), Band of Regeneration,
Diving Helmet, and 19 accessories: Hermes / Spectre / Rocket Boots, Cloud / Blizzard / Sandstorm in a
Bottle, Band of Starpower, Lucky Horseshoe, Aglet, Anklet of the Wind, Feral Claws, Cobalt Shield,
Obsidian Skull, Shiny Red Balloon, Flipper, Climbing Claws, Shoe Spikes, Nature's Gift, Frog Leg.
Accessory prefixes 62–80 are complete. Set bonuses translated: Wood, MetalTier1, MetalTier2, Platinum,
AshWood, Cactus, Pumpkin, Gladiator, Ninja, Fossil, Necro, Jungle, Meteor, ShadowScale, Crimson, Mining,
Angler, Wizard, MagicHat (19 of 64 benefit methods); the lookup itself covers all 170 registered sets.

Several outputs are flags other systems must act on (double jumps, `accRunSpeed`, `noFallDmg`,
`cactusThorns`, `spaceGun`, …); this module only computes them.

### Extending

A new accessory: add its branch to `functional` (or `armorSpecific`) from the IL; a new set bonus: add
it to `benefit`. `Tables.lean` is regenerated by `gen_tables.py` from a native survey; never edit it by
hand. Add the item to `scenarios.py` (the timeline `every-supported-item-alone` is built from the
supported list) and rerun the capture, the replay and the controls.
