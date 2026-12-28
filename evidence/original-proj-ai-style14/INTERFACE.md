# Lean4Terria.OriginalProjAiStyle14 — interface

Module: [`Lean4Terria/OriginalProjAiStyle14.lean`](../../Lean4Terria/OriginalProjAiStyle14.lean), namespace
`Lean4Terria.OriginalProjAiStyle14`. It is the aiStyle-14 branch of Terraria 1.4.5.8 `Projectile.AI()` for the **Glowstick**
(`type = 50`) and nothing else.

## Entry point

```lean
Lean4Terria.OriginalProjAiStyle14.step (s : State) : Option State
```

One call = one invocation of the original `Projectile.AI()` for one projectile. A pure function: there are **no callees**
(the path reads no tile, player, NPC or static) and **no random draws** (the replay checks the original's raw `Main.rand`
counter is unchanged across every call, so the caller's `UnifiedRandom` is left alone).

Where to call it: in the port of `Projectile.Update(i)`, exactly where the original calls `AI()` — after `oldVelocity`/`whoAmI`
are set and `netUpdate` has been cleared (`Update` writes `netUpdate = false` just before `AI()`), only while the projectile is
`active`, and before the original's wind/water/tile-collision movement code that follows `AI()` in `Update`. That movement code
is **not** part of this module.

Result: `some s'` for a Glowstick whose `aiStyle` is 14; `none` (nothing changed) for any other `type` or any other `aiStyle`.
`none` means "not this module's path" (other aiStyle-14 types run other blocks of the same original method: 870, 473, 352, 346,
196, 53, 277, 261, 378, 483, 538, 450, 480, 326–328, 400–402 and 1107–1109 each have their own code; 24, 183, 185, 515, 928 and
1089 run the shared block like the Glowstick but are outside this leaf's members).

## `State`

The projectile fields the Glowstick path reads or writes; the caller copies them from / back to its projectile record.

| field | original | read | written |
| --- | --- | --- | --- |
| `type` | `Projectile.type` | yes (must be 50) | – |
| `aiStyle` | `Projectile.aiStyle` | yes (must be 14) | – (only type 870 rewrites it, to 170) |
| `velX`, `velY` | `velocity.X`, `velocity.Y` | yes | yes |
| `ai0` | `ai[0]` (frame counter, clamped to 5) | yes | yes |
| `rotation` | `Projectile.rotation` | yes | yes |
| `netUpdate` | `Projectile.netUpdate` | – | set `true` when the rolling stick comes to rest |

Every other projectile field (`position`, `ai[1]`, `ai[2]`, `localAI[]`, `timeLeft`, `alpha`, `frame`, `penetrate`, `owner`,
`damage`, `width`/`height`, `wet`, …) is **not touched**; the corpus reads 32 such fields before and after every call and the
replay requires that none changed (`touched = []`).

## Preconditions

* `Float32` values are IEEE singles, compared by bits (NaN = NaN in the replay). All comparisons are ordered (`ble.un`/`bge.un`
  skip for NaN), so a NaN `ai0`, `velY` or `velX` passes through the corresponding block unchanged.
* The two `±0.01` seam constants are the original's `double` literals (`ldc.r8`) compared with `(double)velocity.X`; do not
  replace them by `Float32` constants (`float32(0.01)` is below the double 0.01, and the corpus has velocities exactly there).
* `velY == 0` is IEEE equality, so `-0.0` counts as resting.
