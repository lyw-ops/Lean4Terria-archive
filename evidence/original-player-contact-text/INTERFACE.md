# Player Hurt text / blood API

Ownership: new `Lean4Terria/OriginalPlayerHurtText.lean` and this private directory
only. Root owns all contact wrappers, Combat, Session, Desktop and their final
integration. The module is released with the receipt in RELEASE.json.

Namespace `Lean4Terria.OriginalPlayerHurtText`:

```lean
actualDamage (damage defense : Int) (endurance : Float32 := 0)
  (difficulty : Difficulty := .classic) : Int
-- Difficulty.classic / expert / master

emit (text : Option OriginalCombatTextChannel.Channel)
  (actualAmount : Int) (crit : Bool) (random : UnifiedRandom) : TextResult
-- TextResult { text, random, draws, created, boundary }

blood (input : BloodInput) (pool : OriginalForestGuideArrow.DustPool)
  (random : UnifiedRandom) : BloodResult
-- BloodInput { position, width, height, damage, lifeAfter, lifeMax,
--              hitDirection, stoned:=false, unsupported:=none }
-- BloodResult { pool, random, particles, requests, prefixDraws, boundary }

ordinaryPrefix (input : Input) (text : Option Channel) (random : UnifiedRandom)
  : Prefix
-- Input { damage, defense:=0, endurance:=0, difficulty:=classic, crit:=false,
--         creativeGodMode:=false, immune:=false, immuneTime:=0, dead:=false,
--         life, lifeMax, longInvince:=false, unsupported:=none }
-- Prefix { accepted, damage, lifeAfter, immune, immuneTime, text,
--          needsDeathContinuation, boundary }
```

## Root's minimal contact integration

At each old `combatTextDraws rng false` / fixed two-sample text site:

1. Retain the caller's earlier contact gates and DamageVar roll. Use actual
   post-defense/endurance damage as `emit`'s amount. Ordinary NPC contact passes
   crit=false. The rectangle in the Channel must be the player's actual current
   integer body rectangle before knockback/movement.
2. Execute `emit`, commit its returned **same shared** Channel.state and RNG.
   Carry boundary through every wrapper/result; stop that operation if nonempty.
   Do not retain the old skip2 and also allocate, discard the returned pool, or
   silently fall back to a fixed skip when fonts fail.
3. Subtract life and apply immunity/regen/retaliation/knockback at their existing
   original points. The text precedes life subtraction and uses full damage,
   even when remaining life is smaller.
4. Preserve actual PlayHurtSound before blood. This module does not resolve or
   sample audio. The native evidence here declares audioSupported=false.
5. For a nonlethal ordinary hit, call `blood` with the then-current shared dust
   pool and stream, commit its pool/RNG and append its particles once. The helper
   already runs NewDust creation; `requests` is a diagnostic event list, not an
   instruction to create the same particles again. Each failed/culled/full-pool
   request still has its own preceding NextFloat sample.
6. Continue original StatusFromNPC **after** Hurt/blood. In particular, the
   existing Cursed Skull roll must consume the returned stream, not an earlier
   stream with the text or blood samples omitted.

Suggested compatibility plumbing: optional trailing `text : Option Channel :=
none` in common contactNpc and every forwarding wrapper; result fields to carry
returned Channel/created text/boundary through to Combat. Root chooses exact
shared result types. This task does not edit or assume those signatures.

`ordinaryPrefix` is a convenience implementation of the ordinary local General
prefix and a validation target. It does not roll DamageVar or implement the full
Player.Hurt object. Its lifeAfter is clamped to0 for Root's existing death owner;
the text still receives full damage. The caller must run the actual death
continuation when needsDeathContinuation=true. It also owns lifeRegenTime=0,
DamageTracker, spectating changes, knockback, sound, eye helper and status effects.

## Important exact semantics

- Crit selects DamagedFriendlyCrit (255,100,30,255), the critical font and a third
  allocation sample. Ordinary color is DamagedFriendly (255,80,90,255).
- Player.Hurt always passes **dot=false**. The life-regeneration/DOT owner is a
  different path. Crit does not double this ordinary player's life/text amount;
  Hurt doubles another local used by the final PVP return calculation.
- Defense factors are .5 / .75 /1 in Classic / Expert / Master; clamp to1, apply
  `(double)(1f-endurance)`, truncate Int32, clamp to1 again. `actualDamage` mirrors
  that sequence for the ordinary branch, not accessory reductions.
- Some Channel executes real 100-slot allocation: full pool or netMode2 means
  no allocation and zero text samples. NoPooling and stale pooled velocity.x
  are delegated to the actual existing CombatText implementation.
- None explicitly preserves the old assumed-free headless two/three-sample
  contract. It is **not** a full-pool or server-equivalent model. Supply Some
  with actual context/state to obtain those gates.
- God mode/General immunity block before text. Dead is not a direct Hurt gate:
  complete direct Hurt and direct Update_NPCCollision still act on an artificially
  dead=true fixture. Normal Player.Update returns through UpdateDead earlier;
  keep Root's dead contact gate. Do not promote the artificial direct-method
  fixture into a natural dead-player damage bug.
- Blood count is ceil(actualDamage/statLifeMax2*100), calculated in Double, only
  when life remains positive. Each iteration runs NextFloat then real NewDust5;
  stoned selects earlier NewDust1. Frost/bone armor need shader handling and must
  be declared unsupported. Dust pool.enabled must encode actual menu/pause/world
  loading/net2 gates, with real viewport/occupancy/budget. dedServ by itself is
  **not** a Dust.NewDust gate.

## Boundaries

Ordinary local General damage only: shimmer/dodge accessories, panic and armor
set effects, magic cuffs, Solar/Beetle/Paladin reductions, retaliation, special
cooldown semantics, PVP/remote networking, costume/special hurt sounds, shader
blood and KillMe continuation are not implemented here. Caller must classify
those branches explicitly via unsupported/its own boundary before pretending
the ordinary prefix covers them. No full Player.Update/Session joint replay,
audio-supported comparison, particle lifecycle or GPU draw is claimed here.

The primitive passes through actual ordinary shared DustPool creation already
used by the project. PrefixDraws counts only the blood loop's extra NextFloat,
not NewDust's own six/pressure samples. All inputs are actual Int32 game values;
nonpositive lifeMax is an explicit unsupported blood boundary.

## Reproduction

`audit-results.json` binds source, private binary, final native runs and totals.
`tested-source/` freezes the exact formal module and its imported project files.
`validate.py` checks retained data, guards, all100 text slots/full56 RNG tables,
event order, all positive logs and17 compiled/linked/runtime-rejected mutants.
The source/binary replay commands are in build/replay receipts. Only private
build/lib, build/ir, build/bin and controls are written. No shared target is built.
