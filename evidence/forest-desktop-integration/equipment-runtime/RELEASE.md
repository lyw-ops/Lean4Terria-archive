# Equipment at run time — RELEASED to Root for review, 2026-11-19 (Claude session)

Changed: `Lean4Terria/OriginalSession.lean` (+90 −9), `Lean4Terria/OriginalDesktop.lean` (+12 −1).
`OriginalCombat.lean` needed no change (its `contact` already takes `defense`). The equipment modules
and `OriginalPlayerFile.lean` are the released ones, untouched. The files as received are in `before/`.
No commit, nothing deleted, no GUI window was opened. Hashes: `source-sha256.json`.

| file | SHA256 |
|---|---|
| `Lean4Terria/OriginalSession.lean` | `b042065029d3bd52096f52cc4f61df554d4dab24de178200724d64b77411495a` |
| `Lean4Terria/OriginalDesktop.lean` | `d4a211e3c40f8644d076f60076b6fcac2a398f51cdf24d8e1e7daff559c9fb39` |
| `Lean4Terria/OriginalCombat.lean` (unchanged) | `c2503d1c13710096b4a39391a4a43af7bda7c32c27e9fffac8d3670ecbfb3019` |

Frozen application build of exactly these sources: `../pickup-dust-client/equipment-frozen-build/`
(468 jobs, 230 linked modules, receipt `bfdaa141350c2338…`, executable `e541fb459a730ea2…`).

## What the session does now

- State: `equipment`, `voice`, `equipmentEffects` (latest `UpdateEquips` / `UpdateArmorSets` result).
  `State.withCharacter equipment voice` sets them and computes the effects at once.
- Each living update, between `UpdateBuffs` and `UpdateLifeRegen` (the original's IL_248f..264b):
  `OriginalPlayerEquipment.update state.equipment context`, with `expertMode` / `masterMode` from the
  world header and the base maxima from the health record.
- Consumers:
  - `statDefense` (clamped at 0) → NPC contact damage and the lava damage of `liquidChecks`;
  - `lifeRegen` and `statLifeMax2` → written into the health record before life regenerates;
  - `statManaMax2` (clamped at 400) → mana regeneration, the cap after it, mana-star pickup and its
    cap, the loot "needs mana" test, the refill effect's maximum;
  - `moveSpeed` → `runAcceleration` and `maxRunSpeed`; `accRunSpeed` as `UpdateEquips` left it;
  - `jumpBoost` → `jumpHeight` ≥ 20, `jumpSpeed` ≥ 6.51; `jumpSpeedBoost` added to `jumpSpeed`.
- `State.equipmentBoundaries` names everything worn that is not acted on: items and set bonuses outside
  the translated list (from `Effects.unsupported`), and translated outputs with no consumer in the
  session yet — `noKnockback`, `fireWalk`, `noFallDmg`, `extraFall`, `hasRaisableShield`, the three
  bottle jumps, `autoJump`, `accFlipper`, `autoReuseGlove`, `accDivingHelm`, equipment luck,
  `spikedBoots`, `rocketBoots`, `meleeSpeed`, the damage multipliers, crit chances, `manaCost`,
  `pickSpeed`, and the set flags. The desktop prints each one at start and adds a note to its status line.
- Desktop: a loaded character's equipment and voice go into the session (`withCharacter`) and back out on
  F5 (`exportCopy … (equipment := …) (voice := …)`). The voice is only carried; no sound uses it yet.
- A state that never had a character keeps `equipmentEffects = none` until its first living update; the
  maxima then fall back to the health record, so older drivers behave as before.

## Whole `Player.Update` against the original

Harness: `.lake/original-player-equipment-client/` — a copy of the real-client harness of
`.lake/original-health-client/` (complete `Player.Update`, world stages, real lighting scan; desktop
`Terraria.exe` `d52c7ea7…03e0`, private copy, installed hashes unchanged in every run) with an equipment
fixture (the game's own `SetDefaults` / `Prefix`, base maxima, immunity, `lifeRegenCount`) and 19 more
player fields recorded after every update. Driver: `EquipmentReplay.lean`, Root's `Replay.lean`
(`1712f6d90d6932c1…`) plus the fixture and the comparison of `statDefense`, both pairs of maxima,
`lifeRegen` / `lifeRegenCount` / `lifeRegenTime`, `manaRegen`, `moveSpeed`, the four run statistics, the
jump counter, three flags and `extraAccessorySlots`; all its other assertions are unchanged. Built with
`build-replay.sh` from the frozen closure only.

**14 timelines, 865 updates, all pass** (`traces-accepted/results.json`, `replays.log`):

| timeline | updates | what the original did |
|---|---|---|
| equip_contact_bare / wood / gold | 45 each | Angry Bones hit at update 23: 22, 20 and 11 damage with defense 0, 3, 21 |
| equip_slots_classic | 45 | leggings in the head slot, accessories in the Demon Heart and Master slots: defense 2, 21 damage |
| equip_regen_bands / bare | 72 each | Band of Regeneration: life 40 → 42; Arcane Band of Starpower: `statManaMax2` 160, mana 3 → 39 (bare: 100, 3 → 25) |
| equip_mana_cap | 72 | two Bands of Starpower on base 400: `statManaMax2` stays 400 |
| equip_run_hermes / aglet / bare | 72 each | `moveSpeed` 1.19 / 1.05 / 1; `maxRunSpeed` 3.57 / 3.15 / 3; `accRunSpeed` 6 / 3 / 3 |
| equip_sprint_hermes / bare | 72 each | one long run: 3.81 px per update in the boots' band against 3.08 |
| equip_jump_balloon / bare | 37 / 72 | take-off speed 6.11 against 4.61 after the first gravity step, jump counter 20 against 15 |

Caller negatives (`negatives.py`, `caller-negatives/results.json`): **13 edits of the frozen
`OriginalSession.lean`, each elaborated with the frozen setup, compiled, linked and rejected at run time
with a MISMATCH** — defense not passed to the contact, defense off by one, life regeneration dropped,
mana regeneration on the base maximum, the 400 clamp removed, `moveSpeed` not applied to either run
statistic, the boots' band not applied or scaled by `moveSpeed`, both balloon statistics, a classic world
treated as master, and equipment ignored in the update.

Regression on this build: the nine existing native cases with Root's unchanged driver pass
(`regression-nine-cases.log`: the partial font case, 3 × 72, 3 × 12, snow and ice 162 each);
`lake exe lean4terria_test` exits 0 (`full-regression.log`, 402 jobs).

## Limits of this evidence

- Five timelines end at update 45 or 37, one update before a natural NPC spawn that the Lean spawner
  does not port in this fixture ("marble or granite nearby"); the 72-update captures that showed it are in
  the harness's `superseded-72-spawner-boundary/`. A lone player gets such a spawn at update 38, so every
  timeline keeps the two actors of the `npc_shared_text` scenarios.
- `statLifeMax` is 100 in every timeline: with 400 the Lean world clock stopped in the first update at
  its unported weather boundary (`client-replay-…-lifemax400-weather-boundary/`).
- Not exercised natively: lava damage with defense, `jumpSpeedBoost` (the Frog Leg also needs
  `autoJump`), expert and master worlds, equipment changing during play (there is no way to change it in
  the Lean game yet), a dead player, the negative-defense clamp.
- No GUI run and no F5 export through the desktop were done; the two desktop edits are covered only by
  the build and by the file codec's own evidence. No sound uses the voice.

## For Root

Fall damage, knock-back immunity, the double jumps and the other listed flags need consumers in
movement / hurt code that is not in my files; until then they stay in `equipmentBoundaries`.
The build binding fix is separate: `../pickup-dust-client/BUILD-BINDING-RELEASE.txt`.
