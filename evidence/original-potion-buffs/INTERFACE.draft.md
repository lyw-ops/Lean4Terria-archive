# OriginalPotionBuffs — interface for Main (leaf, NOT integrated)

Module: `Lean4Terria/OriginalPotionBuffs.lean` (namespace `Lean4Terria.OriginalPotionBuffs`).
Imports only `OriginalCandleBuffs` (`Slots`, `Slots.remove`, `clearExpired`) and the released
`OriginalHealingPotions` (`addBuffChain`, `isDebuff`); it does not re-implement them.

Native identity: desktop 1.4.5.8 `Terraria.exe` d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0.
`Player.AddBuff` 100665465, `AddBuff_DetermineBuffTimeToAdd` 100665471, `UpdateBuffs` 100665555,
`ResetEffects` 100665664 (+ `ResizeHitbox`), `ItemCheck` 100666014, `Player.Update` 100665742 (IL_225a..2276,
IL_23c5..2406, IL_3361..33a5), `DelBuff` 100665472.

## Data

* `Slots` — the 44 `buffType`/`buffTime` slots (`OriginalCandleBuffs.Slots`).
* `Stats` — the fields the transcribed `UpdateBuffs` branches write: `statDefense`, `lifeRegen`, `moveSpeed`,
  `magicDamage`, `thorns`, `arrowDamage`, `pickSpeed` (float32), the flags `lavaImmune fireWalk gills manaRegenBuff
  slowFall findTreasure invis nightVision enemySpawns waterWalk archery detectCreature gravControl ignoreWater
  accFlipper noItems cursed onFire`, `immuneOnFire` (= `buffImmune[24]`), and the carried `lavaOpacity`,
  `luckNeedsSync`, `oldLuckPotion`, `luckPotion`.
* `Body` — position (float32), width, height, `Main.gamePaused`.
* `Use` — `itemAnimation(Max)`, `itemTime(Max)`, `reuseDelay`, `altFunctionUse`, `controlUseItem`,
  `releaseUseItem`, `pendingItemReuse`, `lastItemUseAttemptSuccess`.  `Held` — selected slot `{type, stack}`.
* `Light` — a `Lighting.AddLight(int,int,r,g,b)` request that reached the engine.
* Buff ids in scope (`effectBuffs`): 1 Obsidian Skin, 2 Regeneration, 3 Swiftness, 4 Gills, 5 Ironskin, 6 Mana
  Regeneration, 7 Magic Power, 8 Featherfall, 9 Spelunker, 10 Invisibility, 11 Shine, 12 Night Owl, 13 Battle,
  14 Thorns, 15 Water Walking, 16 Archery, 17 Hunter, 18 Gravitation, 23 Cursed, 24 On Fire!, 104 Mining,
  109 Flipper.  Potion items (`potionItem?`): 288–305, 2322, 2327.

## Operations

* `addBuff ctx slots type time quiet` — `Player.AddBuff` (immunity, potion-station ×1.2f, refresh to the longer
  time, insertion / full-bar eviction via `addBuffChain`).  `ctx` = `buffImmune`, `deadCellsPotionStation`.
* `Stats.reset` — `ResetEffects` for the `Stats` fields + `buffImmune` clear.  `Body.resizeHitbox` — the
  `ResetEffects` hitbox resize (unmounted).
* `updateBuffs body slots stats` → `(slots, stats, lights)` — timer decrement + effect branches + tail.
* `removeImmune slots immune` — `Update` immunity loop.
* `itemCheck ctx noItems use held slots` → `(use, held, slots)` — `ItemCheck` for a buff potion or air.
* `frame player controlUseItem` → `(player, trace)` — the whole slice in native order: resize + reset,
  UpdateBuffs, `clearExpired`, immunity loop, ItemCheck.

All operations return `Except OutOfScope`: a live buff outside `effectBuffs` (`liveBuff`), an AddBuff type outside
`addBuffTypes`, a held item that is neither air nor a listed potion, or slot arrays that are not 44 long.

## Caller duties / not in this leaf

Everything else `Player.Update` does between these steps (movement, equipment, regeneration consumers of
`lifeRegen`, `UpdateEquips` immunities, light map consumption), multiplayer, expert scaling, mounts, grappling,
sound requests (`UseSound`), drink / held-item dust and `Main.rand` draws in ItemCheck (they feed only
`revolverCritChanceBonus` and dust), the buff bar UI (`OriginalPlayerBuffBar`), candle buffs (`OriginalCandleBuffs`),
healing potions (`OriginalHealingPotions`).
