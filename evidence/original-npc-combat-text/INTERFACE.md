# NPC strike CombatText interface

Owner: `/root/scene_metrics_clock`. Current files: `OriginalNpcCombatText.lean`, `OriginalStarterMelee.lean`, `OriginalTownCombat.lean`, `OriginalForestGuideArrow.lean`, `OriginalForestBird.lean`. Shared Combat/Session/Desktop, CombatText core/channel and Health are not edited. Release status is recorded in REPORT.md.

## One shared pool

`OriginalNpcCombatText.State` is a small caller adapter:

```lean
{ channel : Option OriginalCombatTextChannel.Channel := none
  fromNet : Bool := false
  fromPlayer : Int := 0
  netMode : Int := 0      -- legacy-only; real channel.context.netMode wins
  legacyAvailable : Bool := true
  boundary : Option String := none }
```

Supply `some channel` containing the **current** world pool, real Combat_Text/Combat_Crit font measurement, current local-player gravity, netMode and NoPooling. The adapter overwrites `channel.rect` with the NPC's pre-strike `(int)position.X/Y,width,height`; the input rect can be a placeholder. Commit returned `text.channel.state` and returned RNG immediately at each owner boundary. Do not also skip 2/3 samples or collect all hits and allocate text afterward. No state.advance occurs here: the world floating-text phase owns the single advance.

`none` explicitly preserves the old headless assumed-free-pool RNG contract: two samples, or three for crit, except genuine strike gates/netMode2/legacyAvailable=false. It does not claim to simulate a real absent font or saturated pool.

Colors follow real StrikeNPC_Inner IL 009c..0144: friendly uses DamagedFriendly / DamagedFriendlyCrit regardless of fromNet; hostile uses DamagedHostile / DamagedHostileCrit, or OthersDamagedHostile / OthersDamagedHostileCrit for fromNet. Amount is the final damage after defense/crit/takenDamageMultiplier, dramatic=crit, dot=false. Requests are suppressed when lifeMax<=1 or **pre-defense inputDamage>=9999 and fromPlayer=255**. NewText itself handles a full pool and netMode2 before font access/RNG.

## Starter melee

```lean
strikeNpcWithText n dmg knockBack hitDirection crit rng (text := {}) : Strike
rollAndStrike n baseDamage critChance knockBack hitDirection extraDraws rng (text := {}) : Strike
```

`Strike.text` is the updated adapter; `Strike.random` is the stream **after text, before HitEffect/loot**. A font boundary leaves NPC.life/justHit/velocity unchanged at that point. `rollAndStrike` retains crit roll -> DamageVar -> optional two stab-position samples -> text order.

The original `strikeNpc` three-tuple remains an explicit no-channel compatibility wrapper. The original `meleeHitNpcs`, `Stab.updateOnce`, `Stab.updateFrame` result shapes remain compatibility wrappers. Client callers use:

```lean
meleeHitNpcsWithText w o u box npcs grid rng onKill onStrike text
  : Use × Array Npc × Array MeleeHit × UnifiedRandom × OriginalNpcCombatText.State
Stab.updateOnceWithText s owner ownerDirection critChance npcs grid rng
  onKill onStrike priorDust text
  : Stab × Array Npc × Array StabHit × UnifiedRandom × Bool × OriginalNpcCombatText.State
Stab.updateFrameWithText s owner ownerDirection critChance npcs grid rng
  onKill onStrike text
  : Stab × Array Npc × Array StabHit × UnifiedRandom × Bool × OriginalNpcCombatText.State
useFrame w o u controlUseItem mouse npcs grid rng onKill onStrike (text := {}) : Frame
```

`Frame.text` returns the latest pool even on a no-hit frame. Within sword/stab loops every strike commits the next text state before onStrike and onKill; the next target and the second stab pass see that state. `OnStrike` sees `strike.text` and post-text RNG. An error records the failed attempt but does not set cooldown/immunity, run callbacks, hit another target or run another stab pass. Existing pending boundaries stop entry before consuming more RNG.

## Town contact

`Effects.text : OriginalNpcCombatText.State := {fromPlayer:=255}` and `Hit.text` carry input/output;
this fixed StrikeNPCNoInteraction owner forces fromPlayer=255/fromNet=false at the actual call even if a reused adapter carries other flags. the existing `hurt` tuple shape is unchanged. On a hit commit `hit.text`; no hit preserves the input. Friendly target color is explicitly true, matching this module's friendly NPC contract. Text is allocated after DamageVar and before town panic's Next(300), life writes, dust/gore/loot. Font failures return a hit with boundary and unchanged target/pool, retaining the DamageVar sample already consumed.

Existing unsupported death paths still raise Except.error (including Guide22 death); they are boundaries, not completed loot simulations. Do not resume/retry the old world after such an exception or claim an exact partial state beyond the exposed result. Fatal callbacks for supported Starter/Guide paths are ordered and covered by the pure caller checks; full original NPC loot/death resources are not this audit's native scope.

## Guide wooden arrow

`Context.text` defaults to fromPlayer255 and this fixed npcProj path normalizes fromPlayer=255/fromNet=false; `Step.text` is always returned. The old `combatTextAvailable` bool affects only the legacy no-channel path. With a real channel the actual shared pool controls availability. `step` performs DamageVar -> strike text -> slime/effect dust -> onStrike -> onKill -> arrow death dust; text errors stop before hit result/timeLeft/death dust. Commit Step.text even when Step.hit is none (including an explicit boundary).

## Bird / Blue Jay

Actual filename is `OriginalForestBird.lean`.

```lean
update world players rng bird time dropTarget playChirp hostileHit loot
  (text := {fromPlayer:=255}) : Step
strikeByHostileWithText bird damage attackerCenterX loot rng text
  : Bird × OriginalGreenSlime.Rng × OriginalNpcCombatText.State
```

`Step.text` survives no-hit/early-return branches. The contact helper normalizes fromPlayer=255/fromNet=false (the original StrikeNPCNoInteraction arguments), uses current bird.friendly, actual pre-movement body, DamageVar -> text -> death gore/loot ordering. `update` applies the contact before tile movement and exposes a text boundary before movement/frame bookkeeping. Existing bird NPC update/world limits are unchanged.

## Error contract and scope

Always check `text.boundary` before continuing world phases; never replace a measurement error by static samples or a successful hit. Root owns surface/stop policy and global-pool integration. This audit validates ordinary Classic normal-NPC strike semantics: no realLife sharing, Red Hat Skeletron, special town partner/special bosses, PvP, Dryad retaliatory contact, or multiplayer packet correctness. No GUI/window/GPU validation is claimed here.

All compilation/link/replay objects live in `.lake/original-npc-combat-text/build` and controls. No shared `.lake/build` is used for acceptance.

## Existing bird contact-immunity boundary

Root confirmed the Bird Actor's existing second Nat is local-player immunity, not immune[255], and current hostileHit does not maintain the separate 255 contact timer. This task does not repurpose that field. Native continuous contact fixtures explicitly reset immune255=0 before each eligible call; they validate full BeHurtByOtherNPC/text/panic/lifecycle for that declared schedule, not the whole NPC.Update contact interval. Root owns the subsequent separate NPC-contact-immunity fix.
