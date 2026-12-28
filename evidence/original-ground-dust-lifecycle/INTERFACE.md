# Released private basic ground dust lifecycle proposal

2026-11-19. Owner `/root/scene_metrics_clock`. **RELEASED / STOPPED. Private only, not integrated.**

Use `GroundDustLifecycleProposal.lean`, namespace `Lean4Terria.GroundDustLifecycleProposal`. It is a private copy of current generic Dust with the narrowly audited changes below. `Reference.lean` and `GroundDustLifecycleReference.lean` preserve the earlier pool-only proposal. The formal `OriginalCombat/Dust.lean` remains byte-for-byte unchanged.

## Inputs and outputs

- Only established ordinary dust IDs **0,1,2,7,8,9,10,11** (`supportsBasicGround`). These cover external prefix audit dirt/stone/grass/wood and four common ores. They do not cover all 58 tile types or every dust routed through the existing generic module.
- `DustPool.capacity`: physical allocation capacity, normally **6000**.
- Added `DustPool.drawBudget`: **Main.maxDustToDraw**, normally 6000; independent from physical capacity. Do not set physical capacity to the visual budget. `create` still may allocate slots >= drawBudget after pressure RNG.
- `advanceParticles particles drawBudget updateView : Array DustParticle`: common original UpdateDust motion and forced deletion of slots >= drawBudget. Call once per actual dust update, not per draw.
- `drawParticles particles drawBudget drawView lightAt : DrawOutput`: returns **both survivors and FNA Sprite records**. No RNG, movement, shrink or clock advance. `lightAt : Int → Int → UInt32` supplies the actual independently computed `Lighting.GetColor(tileX,tileY)` in project **0xRRGGBBAA**, not FNA packed color. The helper computes tile coordinates as signed truncation of `(double(position)+4) / 16`, matching CIL.
- `DustPool.withLiveParticles pool ALL_live_particles density`: rebuild shared occupancy, including draw removals. Supply every live particle represented in the physical shared pool, not just the basic ground cohort. The ordinary update tail sets density to 0 in this assembly; DrawDust leaves density unchanged.
- `drawColors` now clamps each GetAlpha channel to [0,255]. This makes negative/out-of-range alpha correct over the recorded matrix. Ordinary tile prefix alpha=0 already matched.

## Draw phase contract the next coordinator must preserve

For each real DrawDust invocation, iterate active slots in ascending physical index, only processing `slot < maxDustToDraw`. The effective rectangle in this desktop CIL is:

```
(trunc(screenPosition.X)-1000, trunc(screenPosition.Y)-1050,
 screenWidth+2000, screenHeight+2100)
```

The earlier smaller rectangle is overwritten in the same `V_1` local before the loop. Test intersection against a **4×4** rectangle at integer-truncated dust.position, with strict Rectangle.Intersects edges.

1. Outside this rectangle: set active=false, emit no sprite.
2. Inside: sample lighting, call GetAlpha, draw base sprite. Origin (4,4), frame 8×8, original scale/rotation; real Dust texture is 1000×120. If own color is nonzero and GetColor(base) is nonzero, draw overlay in the same pose.
3. **After those sprites**, if base GetAlpha result equals **Color.Black = RGBA(0,0,0,255)**, set active=false. Transparent black is a different value and stays active.

Commit the returned survivors to persistent state before the next update, allocation, or repeated draw. A skipped draw must skip this mutation. A repeated draw sees the first draw's removals. Do not turn these culls into per-update culls. Current `OriginalDesktop.drawGuideDust` returns `IO Unit`, skips at ±8 screen pixels, and does not write removals; this proposal is deliberately not wired there.

The desktop interleaves generic and mana particle draw records by physical slot. Preserve that order: call this basic helper per supported particle while walking the shared sorted slots, or retain slot metadata when merging its output. Do not append all basic sprites as a separate batch and reorder mana sprites.

## Minimal handoff steps (next conversation, not this frozen round)

1. Read `REPORT.md` and `proposal.diff`; decide which private changes to promote.
2. Keep the physical pool separate from quality maxDustToDraw.
3. At the existing dust update phase, advance supported core types once using the update viewport. Keep specialized dust dispatch for other IDs.
4. At actual DrawDust phase, use the actual drawing camera/lightAt; render and persist survivors. Preserve shared slot order and update occupancy before subsequent births.
5. Run the existing private native replay, then add the integrated caller replay. The private helper success does **not** certify integrated Session/Desktop order.

## Verification receipts

`proposal-build.log`: successful Lean compile.
`proposal-replay.log`: **29 / 29 continuous scenarios, 3570 UpdateDust calls, 3452 full DrawDust calls, 39622 FNA sprites, 336 GetAlpha/GetColor pairs**, full RNG table/cursor and exact Float32 fields.
`controls/results.json`: **13 successfully compiled mutations**, all rejected by runtime comparisons.
`game-cil-parity.json`: all **21041 game methods** preserve CIL, locals and EH between physical original desktop and the fixture assembly.
`audit-results.json` contains current source/proposal hashes. `sha256-manifest.json` binds this released directory.

No additional task is active. Parent owns all integration. No GUI/window, network, Git, installation or user save changes were made.
