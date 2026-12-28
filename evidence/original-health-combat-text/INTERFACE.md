# Health → shared CombatText channel — RELEASED

2026-11-19. Owner `/root/scene_metrics_clock`. Formal ownership released:

- `Lean4Terria/OriginalPlayerLiquidHealth.lean`: `62e3e2474ff80f2547cdcf27e1ddd31612ec6037ae9d0faa69d1637b07cdbb31`
- New `Lean4Terria/OriginalCombatTextChannel.lean`: `311120a84ca637146498b7dc6a60461d3732feb4e6dd7f5f3e5f16e6c120bf4f`

No Session/Combat/StarterMelee/Desktop/native/caller edits by this agent. CombatText core stayed read-only at SHA `4394727de94e100779357ed22cc93ef20d040be94bf4df6932397ccc35ef157d`. Exact tested source copies are in `tested-source/`.

## Stable API

```
namespace OriginalCombatTextChannel
Channel { state:OriginalCombatText.State, context:OriginalCombatText.Context,
          rect:OriginalForestChatLayout.Rect, measure:OriginalCombatText.Measure }
channel.number amount:Int color dramatic:Bool dot:Bool rng
  : Except String Output
Output { channel, random:UnifiedRandom, draws:Nat, created:Option CombatText.Created }

namespace OriginalPlayerLiquidHealth
Rng { stream:UnifiedRandom, draws:Nat:=0,
      text:Option Channel:=none, boundary:Option String:=none }
rng.skip samples                  -- preserves text AND boundary via record update
rng.combatNumber amount color dramatic dot
h.hurtLifeRegen damage rng : Health × Rng
-- existing updateLifeRegen / beginFrame / liquidChecks / step API signatures retained
```

`Channel.number` actually calls the released `OriginalCombatText.newNumber`. Its draw counter is derived after real allocation; it does not skip instead of executing NewText. Success commits the returned pool/RNG. Full100 or netMode2 returns created=none, unchanged pool/RNG and draws0, without font access. A measurement error remains Except.error.

`Rng.text=none` is the **explicit legacy assumed-free popup contract**: it keeps the former fixed two samples for these ordinary health owners, without materializing text. Default callers need no changes. A real client must provide Some channel; querying hasFreeSlot or retaining a constant available flag does not occupy the pool.

`Rng.combatNumber` adapts the optional channel. It records any real measurement error in `Rng.boundary`, preserving channel/state/RNG. The current health operation then returns immediately. Root must surface boundary and stop later phases; do not report it as a successful allocation or replace it with a skip. `Rng.skip` preserves a pre-existing boundary rather than erasing it.

## Exact owner requests and ordering

**HurtLifeRegen / UpdateLifeRegen DOT:**

1. UpdateLifeRegen first adds `120*n` to lifeRegenCount.
2. HurtLifeRegen subtracts `n` from statLife.
3. Request integer text at **the then-current player body rectangle**: `(int)position.X/Y`, body width/height, color `CombatText.LifeRegen` (255,60,70,255), amount=n, dramatic=false, **dot=true**.
4. SetOrRequestSpectating(−1), then the ordinary caller can check death.

The channel rectangle must be supplied at this actual early regeneration phase. It is not a later moved body rectangle. On a font failure the life/count changes above have already happened, but later loop work/death handling must not continue.

**Lava / ordinary Player.Hurt:**

1. Calculate the actual damage, at least1; the text amount is its integer conversion.
2. Request body-rectangle text with `DamagedFriendly` (255,80,90,255), amount=damage, dramatic=false, **dot=false**.
3. Only then subtract life, set lava cooldown, reset regen time and run later blood/sound/death/buff work.

Therefore a font failure here leaves life/cooldown unchanged (the earlier liquid-check lavaWet flag can already be true). `liquidChecks` returns with an explicit boundary before those later operations or random samples.

## Root wiring

At each actual health phase, create a transient channel from the **same global text pool**, local-player context/gravDir, real fonts.measure and the stage's current integer body rectangle. Pass it in `Rng.text`. Commit `rng.text.state` and `rng.stream` back after the operation; propagate `rng.boundary`. Rebuild the stage rectangle/context when the next owner runs, preserving only the shared pool. Do not also retain the old popup skip2 on the client path.

Other owners (pickup, NPC/player/projectile damage, etc.) must commit their own allocations to this same pool before later health calls. This delivery connects only the two existing health popup sites. It does not claim all owners are integrated. `stepOn` remains the old stream-only convenience API and does not accept/recover a client channel; use the Rng-carrying stage APIs for client integration.

## World floating-text clock, verified from fresh desktop CIL

DoUpdateInWorld_Inner order:

```
Players → SpawnNPCs → PressurePlates → NPCs → Gores → Projectiles → Items → Dust
→ Leashed entities → FloatingText → Time → WorldGenAndInvasion → ServerOrClient
```

FloatingText is IL016c, after Dust012d / Leashed014c and before Time018c. It has its own `SwapRandom("UpdateFloatingText")`; internal `UpdateWorld_FloatingText` gates netMode2, then updates CombatText **before** PopupText. Advance the shared text pool once here, never per Player.Update or per draw.

WorldGenAndInvasion01c8 (netMode1 early-return) calls WorldGen.UpdateWorld. That method refuses generation/loading, performs Wiring/TileEntity/Lunar work, then increments Liquid.skipCount and invokes Liquid.UpdateLiquid00d8 only when skipCount>1, resetting to0. Thus ordinary default0 liquid updates happen every second WorldGen update, **after FloatingText and Time**. Exact source is in `phase-audit/`.

## Signed-division correction, both legacy and client

The original CIL uses signed truncating `div`. Health now uses `.tdiv(-120)` for every path. Native counterexample: start count−119, OnFire−8 →−127; native quotient1 → life500→499, count−7, text"1". Old Lean Euclidean `/` yielded2 →life498/count113/text"2". `division-counterexample.json` and compiled Mutant00 preserve this real difference. Root explicitly authorized fixing it in legacy too; API/default sample behavior is retained, not the old arithmetic error.

## Receipts and limits

`formal-replay.log`: 576 full-method invocation cases (480 normal returns,96 deliberate real font exceptions),48 default legacy assumed-free comparisons,4 independent shared-pool sequences /720 steps with44 earlier other-owner attempts. Every modeled Health field, Float32 bit, all100 Entries, full56-table/cursor and actual sample count match. `controls/results.json`:18 compiled+linked formal mutants all runtime-rejected.

Original desktop methods are complete and unmodified: HurtLifeRegen, UpdateLifeRegen, Hurt, AddBuff, NewText and UpdateCombatText. Audio is explicitly unsupported/false; players are outside the viewport, so actual blood NewDust calls return sentinel with zero allocations while their real scalar prefix samples still run. Nonlethal Classic unequipped scope; these are declared method-operation sequences, **not whole Player.Update/world/client/GPU acceptance**. Screen-visible blood dust, audio-enabled hurt pitch, equipment and KillMe side effects remain existing owner boundaries.

All compile/link outputs and source snapshots are private; shared `.lake/build`, old evidence, game installation and real saves were not modified. Root owns application integration/replay/GUI acceptance after this release.
