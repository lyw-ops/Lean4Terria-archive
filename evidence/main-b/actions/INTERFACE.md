# OriginalPlayerActions — interface for Session (main B glue)

MiningTools v2 re-release (Root ACCEPT-WITH-NOTES 2026-11-20) has the same sources (9d63d03b… / c9fdd8c2…) this module pins; nothing changed.

File (owned by main B): `Lean4Terria/OriginalPlayerActions.lean`. Imports the released leaves `OriginalMiningTools`
(9d63d03b… / Tables c9fdd8c2…), `OriginalHealingPotions` (165e5dbd…) and `OriginalItemUse`.

## API (namespace `Lean4Terria.OriginalPlayerActions`)

| call | native |
|---|---|
| `actionOf itemType : Action` (`.pickaxe p` for 3509 / 1 / 3521 / 103) | `Item.SetDefaults` stats used by `ItemCheck` |
| `usePickaxe rules pick input state : PickaxeResult` | `ItemCheck` swing bookkeeping + `ItemCheck_UseMiningTools` (the leaf-verified caller recipe) |
| `quickKeys player rng keys : QuickResult` | `Player.Update` IL_0d87..0dd3: QuickHeal gate then QuickMana gate |

`PickaxeInput` = the player's timing at `ItemCheck` start, `controlUseItem`, `poundRelease`, body, `pickSpeed`,
`noBuilding`, `tileTargetX/Y`. `PickaxeResult` = entry `swing`, new `timing` (a returned `itemTime` stored directly,
`itemTimeMax` untouched), `releaseUseItem = !controlUseItem`, the leaf `Outcome` (state, events, `unsupported`).

## Caller contract (Session `useSelected`)

1. `actionOf stack.item = .pickaxe p` → `usePickaxe`, with `state.hits` = the ONE `Player.hitTile` table shared by
   pickaxe/hammer/axe (Session currently keeps `miningHits`/`swapHits`/`hammerHits` apart — must be unified first).
2. If `outcome.unsupported = some why` and nothing changed, route the target to its existing owner (chest/bank/
   gravestone/tree/platform); never accept a partial result.
3. Emit the leaf `events` in order (sound/dust are already resolved — play/apply, do not draw again).
4. `quickKeys` once per `Player.Update` at the IL_0d87 position (after the `isOperatingAnotherEntity` control
   clear, before `controlCreativeMenu`), with the `Rng`/text channel of the session.

## Evidence (`.lake/main-b/actions/`)

* Mining leaf native corpora through `actionOf` + `usePickaxe` (`ActionsMiningReplay.lean`, build `build-a1`):
  `replay-input.json` **4544/4544**, `replay-input-goodworld.json` **680/680** frames (identical to the leaf).
* Healing leaf native corpus through `quickKeys` (`ActionsPotionReplay.lean`, `potion-link/`): **PASS 467 scenarios,
  2308 state comparisons, 1879 ordered effects, 484 tick snapshots**; every press also checks the key latch.
* Negatives (`negatives/results.txt`): 5/6 detected (toolTime before decrement, itemTimeMax written, releaseUseItem
  inverted, gold dispatched as iron, heal key not latched). Survivor `mana-gate-reads-heal-release`: the native corpus
  only has fresh single presses (both releases true), so cross-key gate reads are not observed — corpus gap, not
  proven equivalent.

## Known limits

* No session-level (State.step) replay yet: needs the S02 socket in Session.
* Swing sound / swing dust draws of `ItemCheck` outside `UseMiningTools` (1–8 `Main.rand` draws per frame natively) are
  not in this module; the leaf corpus injects `Main.rand` at entry.
* Radial quickbar QuickHeal/QuickMana (gamepad) not wired; key-gate interleavings not natively checked.

## Buff potions (2026-11-20; `OriginalPotionBuffs` fe544dcc…, Root ACCEPT without notes: hashes, 20 pins, 22 units, 4 corpora rerun 0 failures, 40/40 negatives detected)
| call | native |
|---|---|
| `actionOf t = .buffPotion item` (288–305, 2322, 2327) | `ItemCheck` for a buff potion |
| `buffUpdate p` (every frame, any held item) | `ResetEffects` resize/reset, `UpdateBuffs`, expiry loop, immunity loop |
| `useBuffPotion p u controlUseItem` (held air or buff potion) | `ItemCheck` (`Player.Update` positions per leaf INTERFACE) |
| `buffFrame p ctrl` | the leaf's whole `frame`, via the two entries |
Evidence (`.lake/main-b/potionbuffs/`): leaf corpora arm64 + x86_64 through `buffFrame` + dispatch check: **20,335 frames,
290 drinks, 0 failures**, output identical to the leaf's `replay-r9.txt`. Negatives: immunity loop skipped (27 failures),
2322 not dispatched (253, after fixing a driver that printed but did not count dispatch failures; r1 kept as INVALID).
Earlier corpora relinked against this source: mining 4544/4544 + 680/680, heal/mana 467, bow 27 cases — all pass.

## Accessory movement — WITHDRAWN 2026-11-20 (Root review: 3 coverage holes + straddlesBinade refuses 23%; leaf being fixed). The entries below are NOT in `OriginalPlayerActions` now; the code is kept in `.lake/main-b/accessories/WITHDRAWN-accessoryFrame-snippet.lean`, and the evidence describes that withdrawn code.
| call | native |
|---|---|
| `accessoryMovementCovers items` | the 31 movement accessories the leaf covers (armor slots 3..7; air allowed) |
| `accessoryFrame world player items controls` | the leaf `frame`: one local `Player.Update` movement slice; `fallDamage` → caller's `Hurt` |
Evidence (`.lake/main-b/accessories/`): all six leaf corpora (3 arm64 + 3 x86_64; 150/160/200 cases, 31,785 / 29,540 /
38,371 frames) through `accessoryFrame`: output byte-identical to the leaf's `replay-r10.txt`, 0 failures.
Negative: `gate-rejects-air` SURVIVED — the probe only lists equipped accessories, so an empty slot never reaches the gate
(corpus gap; the air rule is from the leaf's `equip`, which skips 0).

## Boss spawners (2026-11-20; `OriginalEyeOfCthulhu` 662a5c75…, leafkit ACCEPT-WITH-NOTES; Root: item-summon branch cleared to wire)
`actionOf 43 = .bossSpawner 43`; `OriginalPlayerActions/BossSpawners.lean`: `useSuspiciousEye env tiles plr activeTypes rng`
= `SummonItemCheck` gate → item-43 branch of `ItemCheck_UseBossSpawners` (night: roar via `playSound`, `SpawnOnPlayer(4)`,
`spawnEye = false`) → `ApplyItemTime` 45. Kept in a subfile so the boss's dependencies stay out of `OriginalPlayerActions`.
Evidence (`.lake/main-b/bossspawners/`): all four leaf corpora (main + terrain, arm64 + x86_64) pass with the leaf's exact
expected lines (fight 6 / loot 300 / natural 5+12 / summon 6+33 cases); negatives 2/2 (useTime 44, gate ignored).
Not covered here: the generic `ItemCheck` start / consume flow for item 43 (caller), NPC slot placement and AI (main A).
