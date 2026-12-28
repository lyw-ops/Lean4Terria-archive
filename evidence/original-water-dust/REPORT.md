# OriginalWaterDust — report (dustWater types 33, 98‥105, 123, 288)

2026-11-19, Claude session, isolated assignment. New files only: `Lean4Terria/OriginalWaterDust.lean`
and this directory. No shared source, Lake build, installation or save was touched; nothing committed.
Caller contract: `INTERFACE.md`. Desktop 1.4.5.8 `d52c7ea7…3e0`, physical private copy per run,
write-jail sandbox, isolated HOME, real save folders read-denied, `input-integrity.json` unchanged in every run.

## What the CIL says (dumps: `capture-*/il/`, reachability: `tools/il_reach.py`)
- NewDust: gates menu/paused/generating/net2, camera box widened by `(int)(400*(1-dCount))`, first free of
  6000 slots, pressure draws vs `maxDustToDraw`, constructor with atlas wrap per hundred (X-1000, Y+30);
  only 33/98‥105 get alpha 170, velocity*0.5, vy+1 (123/288 keep request values). None of the 11 is
  DangerousDust (checked natively) → child-safety has no effect. NoPooling false.
- UpdateDust: ordinary path plus water block IL_444d‥45b5 (SolidCollision 2×2 when vx==0, WetCollision 4×4
  with Collision.honey/shimmer side effects, alpha+2, vy≤4, no-gravity spin); running dCount shared by all
  cohorts; closing dCount from a never-incremented counter (→0).
- GetAlpha/GetColor/GetVisualScale/Rotation/DrawDust: same path as type 51 (only fall-through range tests differ).

## Native evidence (zero tolerance, nothing native assigned to the model)
- Released rain corpora (159 Rain→NewDust calls, 45 sentinel returns): 159/159, 5088 checks, 0 mismatches
  first run (`rain-corpora-first.log`).
- Own probe, final corpus `capture-q9_ay6hy`: 25 scenarios, 6795 ops (2134+ real Rain.Update, NewDust,
  UpdateDust, DrawDust, GetAlpha/GetColor), 35696 FNA sprite records, 2376 colour-matrix rows,
  641183 checks, 0 mismatches (`replay-fifth.log`). After every op all 6001 entries are diffed both ways,
  plus RNG table+cursor, dCount bits, honey/shimmer, AddLight count (0), returned shared occupancy.
  Coverage counters (all birth outcomes, sentinel chains, pressure thresholds, black/offscreen removal,
  vx0+solid, wet water/honey/shimmer, alpha>255, vy cap, fadeIn, dCount==0.5, budget clears, server) in the log.
- Declared projections: Lighting.GetColor table over a declared LightMap; recording FNA SpriteBatch
  (no GPU End/flush, texture without pixels); poked objects / fractional dCount / forced active flags are
  declared fixtures; foreign type-0 dust modelled by the released basic model.

## Failure records kept (never deleted)
- `replay-first.log`: 6001 mismatches = driver fixture declaration error (full-table fill sets only active+type).
- `replay-fourth.log`: 60 mismatches, all in FOREIGN type-0 slot 1: the released basic dust model
  (`OriginalForestGuideArrow.DustParticle.advance`) ignores the UpdateDust tail `dCount == 0.5` adjustment.
  Only reachable with a fractional dCount (never produced naturally). Finding for Root; fixture changed.
- Negatives first run (`controls/first`, `negatives-first.log`): 81 compiled+linked mutants, 0 build
  failures, 73 detected, 8 survived → 1 proven equivalent (`birth-min-size-4`: Next(1) and Next(0) both
  return 0 and consume one sample), 1 driver weakness (returned occupancy unchecked — fixed), 6 corpus gaps
  (fixed by scenarios 17‥21). All attempts: `negative-attempts.ndjson`.
- Negatives final run (`controls/final`, `negatives-final.log`): 82 mutants against the final corpus;
  0 build failures, 81 detected, 1 equivalent (birth-min-size-4), 0 survived.

## Not verified here
Root/Session/Desktop integration; real lighting (LightTiles) and GPU; other dustWater() callers'
post-blocks (only generic `birth`); cohorts spawning during UpdateDust; negative maxDustToDraw;
non-finite / out-of-Int32 positions; ArmorShader dust. Root goal remains active.
