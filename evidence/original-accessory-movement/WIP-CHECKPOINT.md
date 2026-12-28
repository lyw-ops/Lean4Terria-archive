# OriginalAccessoryMovement — WIP checkpoint (2026-11-20, paused on the user's instruction)

Status: NOT re-released. `RELEASE.json` / `REPORT.md` / `INTERFACE.md` in this directory describe the reviewed version
(module e761969b…) and are STALE for the current formal source.

Current formal source `Lean4Terria/OriginalAccessoryMovement.lean`: sha256 ecdb1819d680128a7ac1c99668dbb849d810a3621ec5295b78fc94045ca9ed97
Checkpoint build: build-r13 (base build-r2 for the pinned units), unit source ecdb1819d680128a… (= formal),
ReplayTraj executable baa74ee50e044400…

## Changes since Root's review (root-review/REVIEW.md)
1. `straddlesBinade` refusal REMOVED; exact model instead. Cause found with MicroProbe.cs: `Collision.StepConveyorBelt`
   (Update IL_8c80, after SlopingCollision; not shimmering/tongued/locked, no grapple/pulley, |gfxOffY| ≤ 2) lowers the
   hitbox top by 5 and restores it → float round trip y → (y + 5) − 5, which rounds exactly when y + 5 reaches the next
   power of two (threshold measured natively: y ≥ 1019.0 for 2^10). Added to `finish`. Together with the existing
   `ResizeHitbox` round trip (h = 42) every previously refused frame now matches.
2. `refreshDoubleJumps` fixed: RefreshDoubleJumps only SETS canJumpAgain for owned jumps, never clears (exposed by
   the new mid-case accessory swaps when landing).
3. Fixtures: ceiling lowered to rows 101..102, 1-tile staircase x 100..112, second short wall x 132..133; scenarios
   5 (jumps under the ceiling), 6 (run/dash up the stairs with boots or a dash item), 7 (wall-slide along short-wall
   top edges with a claw item).

## Evidence at this checkpoint (build-r13, 0 refusals of any kind)
| corpus | arch | seed | cases | frames | failures |
|---|---|---|---|---|---|
| traj-arm64-pn0majn3 / traj-x86_64-zf_3gjw1 (byte-identical) | both | 20261126 | 220 | 51884 | 0 |
| traj-arm64-bi0woftv | arm64 | 20261124 | 200 | 47727 | 0 |
| traj-arm64-9q1wdh1n | arm64 | 20261123 | 160 | 38046 | 0 |
| traj-arm64-a84mwq6_ | arm64 | 20261121 | 150 | 34818 | 0 |
Fall-hurt checks all consistent. Coverage (final pair): 3246 extra-jump, 1802 dashing, 372 sliding, 706 step-offset
frames, 50 accessory swaps, 12 fall hurts.

## Negative controls run3 (42 mutants = 38 + 4 new; last 42 lines of negatives.ndjson; negatives-run3/)
37 detected, 5 survived:
* `refresh-autojump-dropped`, `wallslide-epsilon` — equivalent (accepted in the review).
* `wall-upper-tile-dropped` — now DETECTED (scenario 7).
* `ceiling-stop-0.02` — unreachable in scope by the CIL: `Collision.SlopeCollision` always ends with
  `TileCollision(position, V_4 − position)` (IL_067c), which clears `Collision.up` first; without slope tiles V_4 ==
  position, so Update IL_8d5d never sees `up`. Natively the ceiling is hit (scenario 5) and Lean matches, but the
  0.01 stop needs slopes (out of scope). Needs Root's decision: accept as unreachable or extend scope to slopes.
* `gfx-offset-clamp-30` — still untested: the ±32 clamp only acts if gfxOffY exceeds 32 BEFORE easing, i.e. step-ups
  on three consecutive frames (≥ 16 px/frame: a dash up the 1-tile staircase). Scenario 6 has dashes and stairs but no
  such run yet. TODO: force a Tabi/Master-Ninja-Gear dash (double tap) at the stair foot.
* `conveyor-gfx-threshold-3` (new) — untested: needs 2 < |gfxOffY| ≤ 3 at IL_8c80 (an easing tail after a step-up
  with the right speed). TODO: targeted stair scenario or a micro-probe sweep of the easing.

## To resume
1. Add the forced dash-up-stairs scenario and a gfxOffY-tail scenario to TrajProbe.cs; recapture both archs.
2. Rerun negatives (all 42); expect gfx-offset-clamp-30 and conveyor-gfx-threshold-3 detected.
3. Then rewrite REPORT/INTERFACE (drop the straddlesBinade boundary, describe the StepConveyorBelt round trip and the
   refresh fix), source-sha256.json and RELEASE.json from a fresh full build.
