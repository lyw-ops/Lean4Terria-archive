# Formal basic-ground dust API — RELEASED

2026-11-19. Owner `/root/scene_metrics_clock`. Formal modules are complete and released to Root. **This agent did not edit Combat/Session/Desktop/native or connect callers.**

## Formal source ownership released

- `Lean4Terria/OriginalCombat/Dust.lean`: SHA256 `c7bb7a310232c0d43dba38b1141fc9e8c5eaa324fe06209f34c85d0a3840714d`.
- New `Lean4Terria/OriginalBasicDustDraw.lean`: SHA256 `f67db65f02b53c07a8aa10a4ecbcaccdfdc1eee2ed585eb753b29e225027ad66`.

Exact tested copies are in `formal-sources/`. The base Dust module retains its two original imports; only the new drawing module imports `OriginalForestChatLayout`. Its imports compile without a cycle. The old `DustParticle.advance`, `drawColors`, `DustPool.create` and `occupy` signatures remain available.

## Base module: namespace `Lean4Terria.OriginalForestGuideArrow`

```
DustPool.capacity : Nat := 6000      -- physical allocation capacity
DustPool.drawBudget : Nat := 6000    -- Main.maxDustToDraw, independent
supportsBasicGround (typeId : Nat) : Bool
advanceParticles (particles : Array DustParticle) (drawBudget : Nat)
  (updateView : Viewport) : Array DustParticle
DustPool.withLiveParticles (pool : DustPool) (ALL_live_particles : Array DustParticle)
  (density : Float32) : DustPool
```

`supportsBasicGround` is exactly **0,1,2,7,8,9,10,11**. For these types, `advanceParticles` runs ordinary movement once and removes slots >= drawBudget. **Other types return unchanged**, including their over-budget slots; this deliberately leaves their existing specialized dispatch to the caller. Original UpdateDust globally clears all types above maxDustToDraw, so a mixed-type caller must apply that global physical-slot rule around its full dispatcher. Do not replace the full mixed dispatcher with this partial helper.

`withLiveParticles` rebuilds occupancy and supplies density explicitly. Pass **all cohorts sharing the physical pool**, including mana/refill and other special dust allocations. Passing only the ground cohort would incorrectly free occupied special slots. UpdateDust's final density is 0 in the audited assembly; DrawDust does not change density.

Creation pressure now uses drawBudget; the physical hard allocation bound still uses capacity. Old tests using `capacity=8` to represent visual quality should instead specify `capacity=6000, drawBudget=8`. Default6000 behavior is unchanged. `drawColors` clamps GetAlpha RGBA channels, preserving ordinary alpha0 behavior and fixing negative alpha wrapping.

## Drawing module: namespace `Lean4Terria.OriginalBasicDustDraw`

```
structure DrawOutput where
  particles : Array OriginalForestGuideArrow.DustParticle
  sprites : Array OriginalForestChatLayout.Sprite

drawParticles particles drawBudget drawView lightAt : DrawOutput
-- lightAt : Int → Int → UInt32, project 0xRRGGBBAA Lighting.GetColor
```

The helper handles only the eight basic types. Unsupported types are returned unchanged, emit no sprites, and still need their existing special renderer. Slots >= drawBudget likewise return unchanged during drawing; UpdateDust owns clearing those slots. Inputs must use the **actual DRAW camera**, not a cached update viewport. Normal basic inputs assume fadeIn0, fullBright=false, shader=null, customData=null.

Effective native rectangle: `(trunc(screenX)-1000, trunc(screenY)-1050,width+2000,height+2100)`. Test strict intersection with the integer-truncated particle's 4×4 rectangle. Outside: remove without drawing. Inside: sample actual lighting at signed-truncated `(int)((double)position+4)/16`; emit the base sprite, optional nonzero own-color overlay; then remove only if base equals **opaque** Color.Black (project `0x000000ff`). Transparent black survives. Pose is the original Dust1000×120 texture, frame, rotation/scale and origin(4,4). FNA color values are preserved for AlphaBlend rendering.

Persist `output.particles` before subsequent allocations, updates, or repeated draws. No actual draw means no draw cull. Repeated draw sees the prior removal. Do not delete a black particle before its final sprite, or run draw culls on update-only ticks.

Maintain global physical-slot ordering across ground and mana/special cohorts. Root can invoke `drawParticles #[particle]` while walking its existing merged slot list; append its sprites at that slot and keep/delete the returned particle. Drawing all basic particles as a separate batch would reorder shared-pool sprites.

## Verified receipts and remaining caller work

- `build_replay.py` compiles the **actual formal source files directly**, using only this directory's `build/lib` for project imports. It generates C/object files and links `build/bin/ground-dust-replay`. No shared `.lake/build` files are read or written.
- `formal-replay.log`: **29/29 original desktop continuous scenarios**, 3570 updates, 3452 full draws, 39622 sprites, 336 standalone color pairs; full Float32 fields, RNG table/cursor, occupancy/density, per-draw survivors.
- `run_controls.py` compiles and links **13 exact single-mutation variants of the two formal modules**. Every variant executes against the full29 native data and is rejected at runtime. `controls/results.json` binds source/binary hashes and exact commands.
- `compatibility.log`: 40-module isolated source compatibility closure for existing HeldItemLight, DarkCaster, ManaRefillEffects and GuideArrow consumers; all pass unchanged.
- `boundary-checks.log`: the new helpers preserve 4/5/6/26/29/45/172 and emit no special sprites. This is an API dispatch guard test, not a replacement proof of their native lifecycles.

Root still owns caller integration, mixed-cohort update/draw scheduling, actual lighting input, shared occupancy and application/GUI acceptance. This delivery does not certify those not-yet-run integration changes. No native recapture, game installation, save, GUI, Git or network changes were needed this round.
