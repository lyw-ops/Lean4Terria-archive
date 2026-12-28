# Private candle-removal client dust audit

The assignment was narrowed after discovering an active Claude root modifying
the shared BankMining/ChestMining implementation. That root retains the formal
removal path. This agent changed only `.lake/original-candle-removal`, created no
`Lean4Terria/OriginalCandleRemoval.lean`, and did not touch or revert shared code.

## Result

Final native data: `removal-8a30wera/native.json`.
`replay-final.log`: **48 native cases /312 NewDust calls /87 allocations**, plus
**39 one-step particle-motion comparisons**, all equal. The replay uses a private
snapshot of the actual production HeldItemLight.newDust helper. `Reference.lean`
advances independently from each declared seed and initial occupied pool; it does
not load native return values into production or the next reference state.

Native calls the actual installed desktop1.4.5.8
`WorldGen.KillTile(50,100,fail,effectOnly:true,noItem:true)`. It executes the real
KillTile dust loop, real KillTile_MakeTileDust and real Dust.NewDust, returning at
the original effectOnly guard before item drops/terrain clearing. The unchanged
tiles/no items and actual entry flags are asserted. Therefore this is a complete
creation-prefix contract, **not** an independent full PickTile/removal/drop/Session
or packaged-GUI claim. Sound and HitTile.AddDamage are outside this prefix.

Cases cross candle IDs49/372/646, failed-hit3/break10 requests, menu and netMode2
sentinels, fresh client allocation, mixed slots, full pool, last free5999, pressure
at4300/density0.5, and offscreen rejection. Before/after every NewDust compare all56
UnifiedRandom table entries and cursor. Compare exact returned slots, position,
velocity, scale/rotation bits, atlas rectangle, alpha/gravity, firstFrame and
noLight; compare final density and all actual particles. The one-step comparison
uses real Dust.UpdateDust for fresh client cases and verifies no additional RNG.
It is not a claim of a full lifetime or complete drawing equivalence.

Reusable expected cases are in `contract-summary.json`, produced by summarize.py.
Every sample count is independently checked against the complete RNG state from
its declared seed. Fresh fail3 uses21 samples, break10 uses70; full/culled/menu/
netMode2 use0. Mixed holes1,3,8,21 allocate in order and stop sampling once full.
Pressure cases demonstrate both acceptance and rejection before allocation.

## Confirmed caller boundaries

The audited BankMining.World has terrain/items/random and no particle pool,
particles or sound output. Its new candle support therefore establishes the
documented headless path; it cannot alone establish the client allocation/RNG
path. This is an acknowledged coverage boundary, not a newly discovered
headless regression. Source snapshots and their hashes are under audited-source/.

Two additional29-specific requirements are concrete:

1. Session dispatch in the audited snapshot sends29 through generic
   DustParticle.advance because handlesDust29 is false. Generic gravity is+0.1;
   original29 is+0.05, as observed in the fresh native step. For seed710's first
   failed-hit particle, velocityY goes−1→−0.95 natively; ordinary advance would
   produce−0.9. The existing HeldItemLight.advance reproduces the compared motion.
2. It must not simply be dispatched to all existing held-light outputs. Original
   UpdateDust IL_169f..16f4 explicitly emits capped blue light
   `v=min(1,scale*1.4); (0.1v,0.4v,v)`. Existing advance uses an orange fallback.
   Original GetAlpha(white) for these alpha0 particles is native0xffffffff,
   observed in every29 case, while existing dustAlpha treats29 as alpha25.
   The242 result is native0x19ffffff, which agrees with its current special path.

The lighting formula above is owning-CIL evidence; this probe does not record
the light propagation or DrawDust commands. Do not claim the29 lifecycle, RGB
lighting or drawing is complete from the earlier25 held dust types' checks.

## Removal ordering audit

Owning CIL confirms ordinary KillTile dust precedes DropItems, which precedes
clear and SquareTileFrame(resetFrame=true). Framing is column-major over3×3;
CheckOnTable1x1 can nest another KillTile. Thus a normal support's own item is
created before its candle, while a Work Bench/object's per-cell framing can drop
the candle before the object's final multi-tile item. The current BankMining
comments explicitly account for the latter. No additional original full-drop
trajectory was completed here; existing y_pick_candle/y_support_removed records
and the owning Claude root's full headless comparisons remain their evidence.
WorldGen.get_genRand in this original image directly returns Main.rand, so
cosmetic framing draws must remain in their original position too.

## Instrumentation, safety and exclusions

The patched file is a physical private copy of installed Terraria.exe, whose
SHA256 is `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
RemovalPatch inserts recording calls at KillTile/NewDust entry and return; it
does not replace the expected creation algorithm. The copied recording FNA is
the existing guide-grid seam; no GPU window is created. Lighting.Initialize runs
with dedServ=true so no screenshot camera/device is needed. gameMenu/netMode
remain declared independent inputs to the original Dust.NewDust.

The sandbox permits writes only to the private run and blocks actual Terraria
save reads. Program.SavePath is private. Installed Terraria.exe, TerrariaServer.exe
and FNA.dll hashes are unchanged before/after, recorded by input-integrity.json.
No API key, messaging, GUI, network mutation, Git mutation or save write was used.

Earlier private setup attempts failed before a valid data file: GPU lighting
initialization before dedServ, the1.4.5.8 WorldItem wrapper being mistaken for
Item, and a full-removal fixture's incomplete Player array reaching DropBait.
Those are probe setup failures, not production findings or passing evidence.
The final scoped effectOnly contract avoids that uninitialized full-world path
and retains original dust behavior. Runs without native.json are not certified.

Explicit limits: default unpainted frame0 candles, alpha0/scale1, maxDust6000,
child safety disabled; no complete particle lifetime, no complete GetAlpha color
matrix, no DrawDust, sound, actual drop creation or real packaged-game trajectory.

## Reproduction

```sh
bash .lake/original-candle-removal/replay.sh
python3 .lake/original-candle-removal/mutations.py
python3 .lake/original-candle-removal/summarize.py
```

mutations/* logs and mutation-results.json require successful compilation before
runtime assertion rejection. Controls cover wrong3/10 counts, wrong dust type,
alpha, missing pool reservation, dummy samples on sentinel failure, ignored
headless gates, missing seventh sample, wrong atlas bank, ordinary gravity and
the incorrect29-as242 alpha assumption. Hash manifests identify the exact source
and evidence snapshots. INTERFACE.md gives the caller contract and expected values.
