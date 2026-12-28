# OriginalAccessoryMovement — interface for Main (leaf, NOT integrated)

Module: `Lean4Terria/OriginalAccessoryMovement.lean` (namespace `Lean4Terria.OriginalAccessoryMovement`).
Imports (read-only, not re-implemented): `OriginalPlayerEquipment` (`reset`, `apply`, `Effects`, `Equipment`, `Slot`),
`OriginalPlayerMovement` (`State.horizontalMovement`), `OriginalPlayerFall` (`step`, `gravityFactor`), and through
them `OriginalPlayerCollision` (`Body.slopeDownMovement / stepDown / stepUp / dryCollision / slopingCollision`).

Native identity: desktop 1.4.5.8 `Terraria.exe` d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0.
`Player.Update` 100665742 (IL_0031..0260, 0672, 037e, 092a..09ec, 188d..1c06, 2006, 248f, 3307..335c, 34d0..357f,
46af..4847, 4b5e, 4d81..4dea, 67f8..69bf, 71c6..7204, 81e0..8c80, 8e19, 8e54), `ResizeHitbox` 100665782,
`UpdateJumpHeight` 100665673, `RefreshDoubleJumps` 100665707, `JumpMovement` 100665691, `CancelAllJumpVisualEffects`,
`DashMovement` 100665692, `DoCommonDashHandle`, `WallslideMovement` 100665696, `DoubleJumpVisuals` (sandStorm flag),
`BordersMovement` 100665733, `PlayerFrame` IL_1da9..1ddd, `UpdateMiscCounter` 100665785, `Collision.StepConveyorBelt`
(Update IL_8c80; only its float round trip is modelled),
`ApplyEquipFunctional` 100665594 (entries of `ownEntry`).

## Data
* `Player` — `body : OriginalPlayerCollision.Body` (position, velocity, gravity, jump, fallStart, gfxOffY, stepSpeed,
  width/height …) plus direction, release flags (jump/left/right/dash), sliding, slideDir, autoJump, sandStorm,
  justJumped, `has / canJumpAgain / performing : JumpKinds` (cloud, sandstorm, blizzard, fart, sail), dash, dashDelay,
  dashTime, eocDash, eocHit, dashType, spikedBoots, extraFall, noFallDmg, jumpBoost, jumpSpeedBoost, moveSpeed, the run
  stats, the static `jumpHeight` / `jumpSpeed`, onWrongGround, miscCounter, and the frame's `fallDamage` request.
* `Controls` — left, right, jump, down, dash (the caller's input block; `isControlledByFilm` semantics).
* `World` — collision `Grid`, `maxTilesX`, `worldSurface`, `solid x y` (`WorldGen.SolidTile` / `SolidOrSlopedTile`),
  `tileAt` (fall cloud check), left/right/top world, `doubleTapDash` (`Player.Settings.DashControl == 0`).
* Accessories: armor slots 3..7 as item ids; `accessories` lists the 31 in scope.

## Operations
* `frame world player items controls : Except OutOfScope Player` — one local `Player.Update` slice in native order
  (see the module doc). Returns `fallDamage = some d` when the fall step requests `Hurt(ByOther(0), d)`; applying
  `Hurt` (defense, immunity, life) is the caller's.
* Pieces usable on their own: `equip`, `updateJumpHeight`, `refreshDoubleJumps`, `jumpMovement`, `dashMovement`,
  `commonDashHandle`, `wallslideMovement`, `doubleJumpVisuals`, `finish` (collision finish incl. the `StepConveyorBelt` round trip and the ceiling stop).

## Out of scope (explicit `OutOfScope`)
Items outside `accessories` (incl. rocket boots), dash types other than 0/1/2 and the Shield-of-Cthulhu NPC bounce.
There is no other refusal: the earlier `straddlesBinade` refusal is gone. Its 1-ULP cases were two float round trips
the original performs every frame and which are now modelled: `ResizeHitbox` (`y := (y + h) - 42`, hitbox height 42)
and `Collision.StepConveyorBelt` (Update IL_8c80, after `SlopingCollision`; with `|gfxOffY| <= 2` it lowers the
hitbox top by 5 and restores it: `y := (y + 5) - 5`, which rounds exactly when `y + 5` reaches the next power of two).
Every frame of every recorded corpus (0 refusals, 232 914 compared frames per architecture, incl. frames at the
binade edges: removing either round trip is detected by the negative controls) matches bit for bit. Caller duties: everything else `Player.Update` does (wings, mounts, liquids, grapples, NPC contact, items, buffs,
life regeneration), `Hurt` for `fallDamage`, dust / sounds / `runSoundDelay`. The world must contain full blocks only:
slope tiles, platforms and conveyors are not modelled (the 0.01 ceiling stop of Update IL_8d5d is only reachable with
slope tiles, see REPORT).

## Note on the released OriginalPlayerMovement
`State.finishOnFootWith` clamps the velocity to ±16 unconditionally; in the CIL that clamp belongs to the wet
mount-49 branch (IL_82ba..8367). This module uses its own `finish` (same released `Body` steps, no clamp), which a
16.9 Tabi dash requires.
