# OriginalPotionBuffs — working notes (CIL readings)

Dumps: `dump-*/il/` (Cecil, float bits). Compacted copies: `ic.flat` (ItemCheck), `ub.flat` (UpdateBuffs),
`re.flat` (ResetEffects), `upd.flat` (Player.Update), `cu.flat` (ItemCheck_CheckCanUse_Inner), `pet.flat`
(ItemCheck_ApplyPetBuffs), `sets.flat` (BuffID.Sets cctor).

* UpdateBuffs: prologue (soulDrain → AddBuff 151; dontStarveWorld) inactive in scope; loop over maxBuffs slots,
  `type>0 && time>0` → local && !TimeLeftDoesNotDecrease → time−1, then ONE else-if chain on type. Before the
  in-scope branches only equality tests and the `MountType != -1` test (all in-scope = −1). Tail: UpdateHungerBuffs,
  luck sync, lavaOpacity (lavaVision false after reset).
* Constants: 0.25f 3E800000, 0.2f 3E4CCCCD (ManaV2 same), 1.1f 3F8CCCCD, Shine 0.8/0.95/1, 0.04f 3D23D70A, 1.2f 3F99999A.
* ResetEffects: field resets of `Stats`; IL_0e73 ResizeHitbox (Y += h; w=20; h=42+HeightOffsetBoost; Y −= h) —
  found by the first replay (Shine light y off by 2 tiles on a height-6 case).
* Player.Update order: ResetEffects 2006 → buffImmune clear 225a → UpdateBuffs 2281 → expiry 23c5 → UpdateEquips →
  immunity loop 3361 → … → ItemCheckWrapped 8e4e → ItemCheck.
* ItemCheck for a buff potion: start (0451) controlUseItem && releaseUseItem && itemAnimation==0 && useStyle!=0 &&
  !bufferedChange → TryStartUse (= !noItems for these items) → lastItemUseAttemptSuccess → StartActualUse →
  SetItemAnimation(useAnimation); 071b animation tick + pendingItemReuse; 0783 TurnToAir; 07a8 release latch;
  07ce itemTime tick; 087f use frame → 0928 AddBuff(buffType, buffTime) (not 27/90) + ApplyItemTime; 188a consumption.
* AddBuff: immune → (netMode 1 remote) → fed-state purge → DetermineBuffTime (potion station ×1.2f, expert, cold)
  → TryUpdatingExisting → pet/melee/related → ActuallyTryToAdd. Released `addBuffChain` covers the last two.
* Storage incident 2026-11-20: the file provider evicted repo files to `dataless` (reads block). build.py uses
  hash-bound copies from build-r1/src for the two evicted pinned sources; safeio uses a hash-checked earlier copy
  of the shared Probe.runtimeconfig.json. Reported to Root.
