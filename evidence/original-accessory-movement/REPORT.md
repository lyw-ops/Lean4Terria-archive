# OriginalAccessoryMovement — report (leafkit/1 re-release, 2026-11-20)

Formal source: `Lean4Terria/OriginalAccessoryMovement.lean` (hash in `source-sha256.json` / `RELEASE.json`); API:
`INTERFACE.md`; CIL notes and the investigation log: `NOTES.md`; history of this re-release: `WIP-CHECKPOINT.md`.
Supersedes the reviewed version (module e761969b…, REVIEW verdict ACCEPT-WITH-NOTES, `root-review/REVIEW.md`).

## What was transcribed
The local player's `Player.Update` movement-accessory slice on dry ground in native order: fall step (released
`OriginalPlayerFall`), stat setup and gravity factor, `ResizeHitbox`, ResetEffects/UpdateEquips (released
`OriginalPlayerEquipment.apply` plus 20 own `ApplyEquipFunctional` entries), moveSpeed scaling, `UpdateJumpHeight`,
double-jump refresh/clear, run boosts of active double jumps, `HorizontalMovement`, `JumpMovement` (Cloud / Sandstorm /
Blizzard / Fart / Sail), `CancelAllJumpVisualEffects`, `DashMovement` + `DoCommonDashHandle` (Tabi, Master Ninja Gear,
Shield of Cthulhu), `WallslideMovement`, the sandStorm flag/spin, gravity, release flags, the collision finish (released
`Body` operations, own `finish`), the `Collision.StepConveyorBelt` float round trip, `BordersMovement`. 31 accessories.

## Native harness: the REAL Player.Update, unpatched
`TrajProbe.cs` runs inside the shipped bundled Mono (APFS clone of `Terraria.bin.osx`, unmodified `Terraria.exe`
d52c7ea7…, sandbox-exec, install and saves hashed before/after: unchanged) and calls the real `Player.Update(0)` per frame
in a small test world (dirt floor, tall wall, platform, ceiling at rows 101..102, a 1-tile staircase x 100..112, two
walls). `CaptureManager`'s cctor is run under `dedServ = true`; nothing in the game is patched. The player has
`isControlledByFilm`, so the probe sets the controls. Per frame, bit for bit: position, velocity, jump, direction,
dash/dashDelay/dashTime/eocDash/eocHit, fallStart, slideDir, spikedBoots, dashType, extraFall, jumpHeight, miscCounter,
gravity, maxFallSpeed, runAcceleration, maxRunSpeed, accRunSpeed, runSlowdown, moveSpeed, gfxOffY, jumpSpeedBoost,
stepSpeed, jumpSpeed, every release/sliding/autoJump/sandStorm/justJumped/jumpBoost/noFallDmg/onWrongGround flag and all
15 hasJumpOption/canJumpAgain/isPerformingJump flags, plus "fall Hurt requested ⇔ native life dropped".

## Replay (bound executable `builds/b1/replay`, shared link, linkcheck identical to the static link)
Five seeds, each recorded on arm64 and on x86_64 (Rosetta); the two corpora of a seed are byte-identical. All 10 replays
`TOTAL failures 0`, 0 refusals of any kind, 0 native errors.

| corpus (captures/…) | seed | cases | frames | fall hurts | step-offset | sliding | dashing | extra-jump | \|gfxOffY\|>30 |
|---|---|---|---|---|---|---|---|---|---|
| traj-*-dyscbm8j / sn0l3bti | 20261127 | 260 | 60439 | 16 | 1290 | 689 | 1736 | 3927 | 14 |
| traj-*-pn0majn3 / zf_3gjw1 | 20261126 | 220 | 51884 | 12 | 706 | 372 | 1802 | 3246 | 1 |
| traj-*-bi0woftv / xi6qv38l | 20261124 | 200 | 47727 | 22 | 63 | 178 | 826 | 3101 | 0 |
| traj-*-9q1wdh1n / 47rxab0r | 20261123 | 160 | 38046 | 22 | 0 | 78 | 861 | 3161 | 0 |
| traj-*-a84mwq6_ / t44t1fdg | 20261121 | 150 | 34818 | 0 | 0 | 70 | 976 | 2526 | 0 |

`captures/<legacy dir>/` wraps each legacy capture (`traj-<arch>-<id>/`, which keeps the host clone, sandbox profile and
`native.log`) for leafkit: an APFS clone of `corpus.txt`, the legacy `capture.json` plus `capture`,
`vanillaTerrariaExeSha256`, `legacyCaptureDir`, `legacyCaptureSha256`, the integrity file and the probe source
(`wrap_captures.py`). The older four seeds were captured with earlier TrajProbe versions (smaller fixtures); they replay
unchanged because every corpus carries its own world header.

## The three coverage holes and the binade refusal of Root's review
| finding | now |
|---|---|
| `wall-upper-tile-dropped` untested | DETECTED: scenario 7 (claw/spike item, wall-slide along the short wall's top edge, second short wall x 132..133) |
| `gfx-offset-clamp-30` untested (±32 clamp) | DETECTED: scenario 9 injects \|gfxOffY\| > 34 (beyond ±32 after the easing) as the probe's initial state; scenario 8 (dash up the staircase) adds organic step-up runs; 14 frames with \|gfxOffY\| > 30 in the newest seed |
| `ceiling-stop-0.02` untested | **declared unreachable in scope** (Root's decision, hole in `leaf.json`); jumping into the ceiling (scenario 5) is covered natively and matched, 707 frames |
| `straddlesBinade` refusal (23 % of cases, whole rows refused) | **removed**: exact model, 0 refusals |

### Why `ceiling-stop-0.02` cannot be reached (IL, checked by `checks/ceiling_stop_unreachable.py`, output `.out`)
Update IL_8d5d reads `Collision.up` and then stores `velocity.Y = 0.01` (IL_8d6a, `jump := 0`). Between
`Player.SlopingCollision` (IL_8c6b) and IL_8d5d only `StepConveyorBelt` runs, and nothing stores `Collision.up`.
`Player.SlopingCollision` → `Collision.SlopeCollision` always ends with `TileCollision(position, V_4 − position)`
(IL_067c); `TileCollision` clears `Collision.up` first (IL_0001) and sets it only at IL_0619 on an upward-moving scan.
Without slope tiles `V_4 == position`, so the requested velocity is 0 and `up` stays false (SlopeCollision also clears it at
IL_0706). Natively the ceiling is nevertheless hit (y = tile bottom + 0.01 from the normal collision, `jump` 0, `vy` ≈ 0;
707 frames), and Lean matches; no native frame in any corpus has `velocity.Y == 0.01f` (337 928 frames read). The `0.01`
stop is therefore dead code in a slope-free world; reaching it needs slope tiles, which are out of scope (not extended).

### Why the binade cases now match
Two float round trips happen every frame and were modelled only partially before: `ResizeHitbox` (Update IL_037e and
ResetEffects IL_0e73: `y := (y + h) − 42`, h = 42 here) and `Collision.StepConveyorBelt` (Update IL_8c80 after
`SlopingCollision`; for a player that is not shimmering/tongued/locked, with no grapple or pulley and `|gfxOffY| ≤ 2`
it lowers the hitbox top by 5 and restores it): `y := (y + 5) − 5`, which rounds exactly when `y + 5` reaches the next power
of two (measured natively: y ≥ 1019.0 for 2^10). Found with `MicroProbe.cs`. Both are in the Lean `frame` / `finish`.
`refreshDoubleJumps` was also fixed: `RefreshDoubleJumps` only sets `canJumpAgain` for owned jumps and never clears it
(exposed by the new mid-case accessory swaps).

## Negative controls (`negatives.json`, run `negatives/n1`): 42 mutants, 39 DETECTED, 3 SURVIVED (all declared)
Float-heavy tier, ≥ 15 controls in ≥ 5 categories (float: rounding, epsilon, compare, arith). Each detected control is
rejected by the first corpus that exposes it. The survivors:
* `refresh-autojump-dropped` — equivalent: ResetEffects clears `justJumped`, and inside the start-jump block it is set only
  under `sliding || vy == 0`, which already refreshes the jumps, so `(autoJump && justJumped)` adds nothing.
* `wallslide-epsilon` (1E-05f → next float) — equivalent: `-g + e0` and `-g + e1` are bit-identical for every float32 g in
  [0.0625, 1) (exhaustive, `checks/wallslide_epsilon.py`, run by `lk verify`).
* `ceiling-stop-0.02` — unreachable in scope (above), declared hole.
Newly detected since the review: `wall-upper-tile-dropped`, `gfx-offset-clamp-30`, and the controls added at the
checkpoint (`conveyor-round-trip-dropped`, `resize-round-trip-dropped`, `conveyor-gfx-threshold-3`, `refresh-assigns`).
`conveyor-gfx-threshold-3` needs 2 < |gfxOffY| ≤ 3 at IL_8c80 with y just below 2^10: the scenario-9 cases inject
gfxOffY ≈ ±3.x and a hitbox top in [1018, 1023.5] and let the first frames fall through the binade edge.

## Probe changes since the checkpoint (TrajProbe.cs, new corpus pair seed 20261127)
Scenario 8 (1 in 7 cases): dash item (Tabi / Master Ninja Gear / Shield of Cthulhu forced), start left of the staircase,
double tap right then hold right, random jumps. Scenario 9 (1 in 7): the player hangs in the open air, y = 1018 + [0, 5.5),
x tiles 8..18, with an injected gfxOffY (45 % in (3,4], 15 % in (−4,−3), 20 % in (34, 74), 10 % in (−74,−34), 10 % in
(−6, 6)) and no controls for 4 frames. The injected state is recorded in the case's `C` line, which the replay reads.

## Side findings
* The released `OriginalPlayerMovement.State.finishOnFootWith` clamps velocity to ±16 unconditionally; in the CIL that clamp
  belongs to the wet mount-49 branch (IL_82ba..8367). A 16.9 Tabi dash exposed it; this module has its own `finish`.
* Sandstorm spin (`PlayerFrame` + `UpdateMiscCounter`) flips `direction`; `BordersMovement` clamps x to 40 tiles.
* worldSurface 300 made the platform region "space" (no fall damage possible); later corpora use worldSurface 100.

## Scope and limits
Local player, dry ground, gravity 1, full-block world only (no slopes / platforms / conveyors), the 31 accessories;
everything else is an explicit `OutOfScope` or the caller's (see `INTERFACE.md`). Scan: no sorry/axiom/opaque/unsafe;
`Float` (64-bit) appears where the original computes in double (jump height factors 1.5/1.25/0.75: `conv.r8` in the IL;
`vy > 0.5`; `worldSurface`); one `| _ => none` (equipment table fall-through, intended).
