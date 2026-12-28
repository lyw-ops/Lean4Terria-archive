# OriginalHealingPotions — interface

`Lean4Terria/OriginalHealingPotions.lean` (imports UnifiedRandom, OriginalCollision, OriginalPlayerLiquidHealth, OriginalCombatTextChannel, OriginalManaHeat).

```lean
structure Player  -- health : Health, statManaMax2, potionDelay, manaPotionDelay, potionDelayTime, restorationDelayTime,
                  -- mushroomDelayTime, eggnogDelayTime, pStone, frozen/webbed/stoned, manaSick, pending,
                  -- inventory (59 slots), bank4 (40), manaHeat, position, width, height
quickHeal  : Player → Rng → Outcome      -- Player.QuickHeal
quickMana  : Player → Rng → Outcome      -- Player.QuickMana
Player.quickHealItem / quickManaItem : Player → Option SlotRef   -- *_GetItemToUse
tryChoosingHeal                                                    -- *_TryChoosingItem
applyPotionDelay : Player → Nat → Rng → Outcome                  -- Player.ApplyPotionDelay(item type)
applyLifeAndOrMana                                                -- needed callee
applyManaPotionManaHeat : Player → Nat → Player × Array Effect   -- Player.ApplyManaPotionManaHeat
Player.tick : Player → Player           -- delays, ResetEffects flags, UpdateBuffs (21/94/396/flags), expiry cleanup
Outcome { player, rng, effects : Array Effect }
Effect = sound | addBuff | text | achievement    -- in the order the original emits them
```
`Rng` is `OriginalPlayerLiquidHealth.Rng`; pass `text := some channel` for the real shared 100-slot CombatText pool (rect is set per call to the body rectangle). A font failure leaves `rng.boundary` set after the earlier changes (sound/buff/life), the stack is not consumed — same as the native exception.

Facts for callers: `ApplyManaPotionManaHeat` has no caller in 1.4.5.8 and `QuickMana` does not apply mana heat; ManaV2 makes QuickMana ignore full mana; mana sickness (94) is additive up to 600; ResetEffects clears frozen/webbed/stoned. `Player.tick` is only the potion-relevant slice of `Player.Update`; the caller keeps owning everything else (mana regen, equipment-derived pStone, text pool update).

Evidence: `RELEASE.json`, `formal-replay.log` (467 native scenarios, 2308 full state comparisons, 1879 ordered requests, 484 tick snapshots), `controls/` (25/26 compiled mutants detected; the survivor `addbuff-search-from-zero` is an equivalent mutation), round 1 kept in `controls-round1*`.
Not covered: mounts, multiplayer, expert debuff scaling, buffImmune, audible LegacySoundPlayer pitch draws, buffs with side effects in `tick` (fixtures use verified-inert ones).
