# Luck at run time — caller integration of the released spawn / luck modules (Claude, 2026-11-19)

Released inputs (unchanged): `OriginalForestSpawn.lean` `55676f1a…`, `OriginalLuck.lean` `f3afb287…`
(`.lake/original-spawn-luck/RELEASE.json` `93ec5eab…`). Their B mirror's caller preview showed the
minimal wiring; this integration replaces its "equipment only" luck with every factor the session
can prove and boundaries for the others.

## What the session computes (`State.updateLuck`, right after UpdateEquips / UpdateArmorSets)

| factor | source in the session | evidence |
|---|---|---|
| equipmentBasedLuckBonus | `OriginalPlayerEquipment.Effects` (horseshoe translated) | native survey: 12 items change luck (`luck-items-from-equipment-survey.json`); a worn one the equipment model does not translate is a **boundary** |
| torchLuck | new `OriginalTorchLuck` (TryRecalculatingTorchLuck + ConsumeCountersAndCalculate, IL) | captures below |
| usedGalaxyPearl | character file, Serialize IL_0167 (byte after usedArcaneCrystal) | Serialize IL |
| hasGardenGnomeNearby | scene metrics, `AggregateTileCounts` IL_0021..0032 (tile 567 in the scan) | IL |
| stinky | buff 120 | UpdateBuffs IL_0d08 |
| luckPotion | buff 257 present → **boundary** (not ported) | UpdateBuffs IL_0d3f |
| ladyBug, coinLuck, brokenMirror, kite | no producer in the session; a loaded player has 0 (not in the file) | listed in `luckBoundaries` |
| lanternsUp | LanternNight state belongs to the time / weather owner; not tracked yet | listed in `luckBoundaries` |

Also: `ZoneLihzhardTemple` (CalculateZones IL_01d2: centre wall 87) added to the forest player
flags; the Torch God event is a boundary.

## Native captures (`.lake/original-player-death-client/`, recorder also writes luck, torchLuck,
luckyTorchCounter, nearbyTorches, equipmentBasedLuckBonus every update)

| capture | result (dev build) |
|---|---|
| hurt_fall_horseshoe, hurt_fall_landing_horseshoe (luck 0.05) | pass, 45 updates — failed before at update 43 |
| hurt2_contact_twice, the original two-NPC fixture, 72 updates | pass |
| luck_bone_torch / _horseshoe / luck_ice_torch (surface, 72) | luck and torch luck equal on every update (0.1 / 0.15 / 0, torch 0.5 / 0.5 / 0); the run stops on a SpawnNPC draw offset from update 1 — `FINDING-surface-first-update-spawn-draw.md` |
| luck_cave_scan (underground forest, scan around the remembered centre while walking away) | equal through update 64 (counter, floor dust); update 65: a natural Yellow Slime (-9) the session has no actor for. Native: luck becomes 0.1 at update 82 (counter-80 call) |
| luck_snow_ice_torch, first cave attempt at x 1500 (jungle) | `spawner-biome-boundary/`: the spawner stops on ZoneSnow / ZoneJungle |

Found on the way and fixed: on a client, `MakeFloorDust` on dirt allocates its dust in the real
pool (the session only took the rolls) — `OriginalPlayerRandom.dirtFloorDust`.

## Consumers of the luck (Claude, 2026-11-19, later the same day) — DEV, not frozen yet

The value above now reaches the RNG sites that read `Player.luck` (IL scan of every caller:
`../death-runtime/il/DamageVar-and-RollLuck-callers.txt`):

| site | IL | session |
|---|---|---|
| player melee strike | `ProcessHitAgainstNPC` IL_02f5: `DamageVar(damage, luck)` | `OriginalStarterMelee.damageVar … luck` via `Owner.luck` |
| the shortsword's stab | `Damage_PVE_Inner` IL_0cea: owner's luck when `OwnedBySomeone` (`!npcProj && !trap`) | same; the Guide's arrows (npcProj) keep 0 (IL_0cfe) |
| NPC contact | `Update_NPCCollision` IL_02a7: `DamageVar(damage, -luck)`, after `UpdateLuck` (IL_24cb < IL_7186) | `OriginalAngryBones.contactNpc … luck`; Cursed Skull with luck ≠ 0: boundary (its curse wrapper) |
| `Main.DamageVar` | second roll on `NextFloat() < ±luck`, larger / smaller kept | `damageVar` |
| drop rules | `CommonDrop`: `RollLuck(denominator) < numerator`; `Luck.RollLuck` | `Loot.rollLuck`; slime gel / Slime Staff |
| coins | `NPCLoot_DropMoney`: `NextFloat() < |luck|` → value rolled twice, max (min if luck < 0) | `Loot.dropMoneyAt` |
| hearts / stars | `NPCLoot_DropCommonLifeAndMana`: `RollLuck(6)`, `Next(2)`, `Next(2)`, `RollLuck(2)` | `Loot.dropHealsAt` |

Still at luck 0, so a kill with luck ≠ 0 is a boundary: the NPC-specific rules of Angry Bones, Dark Caster,
Dungeon Slime, Cursed Skull, Skeletron / Guardian (rule types not re-checked) and the released night
enemies. Other luck readers not in the session yet: tree shaking, pots, bait, StartRain, travelling shop.

Found on the way: a player's strike on a Green / Blue Slime never ran the slime's `HitEffect` (dust 4);
`OriginalCombat.onStrike` has it now (the Guide's arrow path had it already).

Native captures (luck 0.25 = Lucky Horseshoe + a Garden Gnome tile in the scene scan), dev build:
`luck_contact_bones` pass 72 (two contact Hurts), `luck_melee_slime` pass 150 (kill at 89: gel, staff,
coin and heal rolls with luck, items compared every update).
