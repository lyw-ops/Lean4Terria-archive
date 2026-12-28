# Basic ground dust lifecycle audit — released, private only

2026-11-19. `/root/scene_metrics_clock`. **No formal source edits or integration. Work released and stopped for the user's requested conversation handoff.**

## Findings

The existing generic `DustParticle.advance` and ordinary `drawColors` match the tested normal lifecycle for **dust 0,1,2,7,8,9,10,11**. This includes wood dust 7, for which the older lifecycle evidence was incomplete. Floor collision and wind do not alter these ordinary branches in the recorded inputs. Alpha=0 tile births need no color correction.

Three separate limitations were found:

1. **Physical slots versus visual budget.** Existing `DustPool.capacity` conflates the 6000 physical slots with Main.maxDustToDraw. At budget 8, native NewDust can consume pressure RNG and allocate slot 8 or 9, before UpdateDust forces such slots inactive. A model capacity of 8 returns early and shifts RNG. Existing production baseline: **21 pass / 1 fail**, first difference `mixed-low-cap tick0 after NewDust RNG index: Lean 55, original 1`. The private proposal keeps physical capacity=6000 and adds independent drawBudget. Default budget6000 behavior is unchanged.
2. **DrawDust writes active state.** Its behavior cannot be replaced by a pure rendering function that leaves particles untouched. Full native black-light case: tick0 has 16 particles after UpdateDust; DrawDust emits 16 base sprites, then removes all 16. A transition to black at tick30 likewise removes 16 after emitting their last sprites. Moving camera outside the expanded drawing rectangle removes 16 at tick30 **without** sprites. Existing Desktop `drawGuideDust` returns IO Unit and skips at ±8 visible-screen pixels, so it does not implement either state removal and also skips native offscreen draw records.
3. **Generic alpha clamps.** The current packed-color math lacks GetAlpha's channel clamping for negative alpha. Recorded alpha−4 / white light yields native 0xffffffff; unclamped packed math wraps to 0x03030303. This is outside ordinary tile prefix alpha0, but the private proposal fixes the exact generic color conversion over the recorded matrix.

The proposal is `.lake/original-ground-dust-lifecycle/GroundDustLifecycleProposal.lean`, SHA256 **63b3b7319a7073b3ab1e1c4bb3825c4a08389a5aa197f863a6661b2b12a34ee0**. Parent deliberately froze formal integration this round; it is **not** part of the application build.

## Original source, execution and backend boundary

Physical original Steam desktop `Terraria.exe`, 1.4.5.8, SHA256:

```
d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0
```

The fixture copies the original desktop PE, runs its **complete NewDust, UpdateDust, GetAlpha, GetColor and Main.DrawDust** methods, and does not rewrite any game method. `game-cil-parity.json` independently verifies all **21041** game methods preserve instruction streams, locals and EH in the fixture, with zero differences. This is desktop source, not TerrariaServer.

FNA seam: existing private guide-grid recording FNA keeps SpriteBatch PushSprite records and avoids actual GPU flush/scissor. This audit additionally changes **private FNA EffectPass.Apply** to count calls and return, solely for DrawDust's final graphics-state restoration. The original game DrawDust tail runs and calls that seam exactly once per draw. No game method tail was removed. Texture instances are declared no-GPU Loaded metadata containers; Dust's real XNB is **1000×120**, asset SHA256 `db9911e7ce280f6756db718aac1b3918029fd2a3b26e68aee2ecef656739ff29`. Every FNA textureHash is checked against that actual container instance before recording the asset name.

This verifies full game methods under an explicit backend seam and state projection. It does **not** claim a GPU window, actual shader execution, full client startup, DoDraw scheduling, or screen pixels. Main instance is a managed uninitialized instance; required sprite matrix, SpriteBatch, shader-pass containers, player, tiles and globals are declared. The fixed map below is a declared Lighting input, not a proof of lighting propagation.

Installation guard compares original Terraria.exe, TerrariaServer.exe and FNA.dll hashes before and after every native run. All match. Source FNA is `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`. Native runs are physically private, sandbox write-only within their run directory, with real Terraria saves denied. No GUI, network, save, Git or install mutations.

## Declared environment and independent carry

`GroundProbe.cs` constructs the real Tile objects in a 120×260 world, worldSurface80, rockLayer160. Normal viewport is 1920×1080 at camera(0,900); one case uses height720, one changes camera X by150.5 at tick60, one jumps X to4000 at tick30. Real stone-floor tiles x45..61 / y102 are present only in the floor case; all other tiles are empty. Wind is 0 or .8. Player is at(800,1550). netMode0, dedServ=false during measured methods, gameMenu=false, gamePaused=false, ChildSafety.Disabled=true. Lighting.Initialize first runs with dedServ=true to avoid cold GPU dependencies, then is restored false before every measured game method.

The actual original LightingEngine and LightMap are used. `_activeProcessedArea=(-200,-100,600,400)`; its active map is filled with a fixed declared RGB(1,.5,.25) or black. Original Lighting.GetColor is left intact, yielding FNA packed **0xff4c99ff** in the colored fixture (project RGBA ff994cff) and opaque black in dark fixtures. No synthetic GetColor replacement is installed. This separates draw lifecycle from lighting generation. No ProcessArea/blur proof is claimed here.

Native dust pool, full RNG state and all live particles are carried continuously for every scenario. The Lean side independently starts from the declared seed and empty pool, carries its own particles/pool/RNG and never imports post-tick particle state to continue. Birth requests are explicit test inputs. Every live particle's identity, position/velocity/scale/rotation Float32 bits, frame, alpha/color/noGravity and ordinary default flags are compared. Both RNG cursor and full 56-entry table are compared before/after each NewDust, UpdateDust and DrawDust. Occupancy is rebuilt from the independently predicted live particles after update/draw removals; density is checked at every stage.

All ordinary births use original NewDust width/height16, speed0, scale1 (native random factor remains), alpha0 and transparent own color. Selected color fixtures use alpha75 + own(200,40,90,128), or alpha255. Default fadeIn0, fullBright=false, noLight=false, noLightEmittance=false, customData=null, shader=null. There is no attempt to prove arbitrary high-scale (>10), fadeIn, custom, shader, child-safety-transform, liquid, or special dust branches.

## Positive continuous results

Final native `ground-nqem0atc/native.json`:

- **29 scenarios / 3570 complete UpdateDust calls / 3452 complete DrawDust calls / 39622 FNA sprites.**
- **29 passed / 0 failed** against `ReplayDraw.lean` and the private proposal.
- Every sprite's texture, all 13 Float32 fields, packed color, effects and ordering match. Every draw's actual active state writeback and GPU seam call count match.
- 39759 post-update and 39647 post-draw live-particle observations. The difference112 is the black-light/transition/offscreen culling, not a dropped capture.
- **336 GetAlpha/GetColor pairs**: 8 types × alpha[−4,0,1,75,128,255,256] × 3 lighting colors × 2 own colors, all pass. These are standalone original method calls as well as per-survivor continuous color checks.

Scenarios include each of the eight types alone, mixed repeated births/reused slots, budget8 pressure, solid floor, wind.8, moving camera, viewport bottom death, each type noGravity, opaque black light, transition to black, far camera, zero/multiple draws per update, no draws, tinted alpha75 with overlays, and alpha255 in black light. Full regular lifetimes continue to scale/bottom death under nonblack lighting. Wood7 alone: 150 ticks, 169 sprite/live observations; noGravity7 also passes.

Earlier `ground-d7phfxx8/native.json`: 22 scenarios /2800 full UpdateDust calls, no drawing. Production baseline21/22; pool-only private Reference22/22. Earlier `ground-p7flh8w2/native.json`: complete black-light draws, retained as a separate state-removal counterexample. It does not demonstrate ordinary nonblack lifetimes by itself.

## Exact DrawDust contract

For active slots below maxDustToDraw, the CIL's effective rectangle is **(trunc(screenX)−1000, trunc(screenY)−1050, width+2000, height+2100)**. Both initial rectangle constructors target V_1; the later constructor overwrites the earlier smaller one. It tests a strict 4×4 integer-truncated particle rectangle for intersection. Out-of-rectangle particles are deactivated at IL_0cd3 before any sprite.

For these ordinary types the color query is at `(int)((double)position+4) /16`, signed integer truncation; the actual drawing camera is subtracted from the Float32 particle position. Base color is original GetAlpha(light). Sprite pose: Dust asset, frame, GetVisualRotation() (ordinary rotation), origin(4,4), GetVisualScale() (ordinary scale), effects0/depth0. If own color packed !=0 and GetColor(base) packed !=0, draw a second identical pose with overlay. After that, **base == opaque Color.Black** deactivates at IL_0cc9. **Transparent black does not deactivate**; `alpha255-black` passes with 2831 live/draw observations.

Draw is an independent mutation clock. No draw means no draw cull. Repeated draw sees prior removals. A black particle's final base/overlay sprites still occur before removal. Do not force black inactive at UpdateDust time or remove it before its final sprite.

## Compiled negative controls and retained failures

`controls/results.json`: **13 mutants compiled successfully and all 13 were rejected at runtime**. The mutations are: quality budget used as physical capacity; wrong horizontal drag; gravity; noGravity drag; shrink; spin; missing opaque-black removal; treating transparent black as opaque-black; missing overlay; wrong origin; wrong draw rotation; missing offscreen-only removal; and missing alpha clamp. Their exact first differences are retained. Offscreen-only mutant11 first fails `far-camera tick30 after DrawDust active count: Lean16, original0`. Black removal mutant06 fails at black-light tick0; transparent-black mutant07 fails alpha255-black tick0; no-overlay mutant08 yields16 versus32 sprites.

`controls.log` is the initial aggregate13 receipt; `control11-refined.log` records narrowing mutant11 to offscreen-only and its successful compile/rejection. Final `controls/results.json` contains the refined result. Other controls were not needlessly repeated.

Historical unsuccessful setup is preserved: `capture-first.log` has a reflection AmbiguousMatchException at Player construction, fixed by selecting the actual zero-argument constructor. Initial baseline mixed-case ordering failures were a test harness comparison-order issue; `baseline-sorted.log` sorts physical slots and retains only the real quality-pool difference. `draw-test.log` initially had no births because its viewport was not initialized; it is not used as a positive particle lifecycle receipt. No original exception was hidden to obtain the final result.

## Next conversation boundary

Read `INTERFACE.md` for integration steps. Root's formal source and app are frozen; this proposal is **not integrated**. Preserve specialized particle dispatch and shared physical-slot ordering with mana dust. A real integrated replay must still verify Session update/draw clocks, actual lightAt values and draw survivor persistence. This report does not certify those future caller changes, every dust type from the external58-tile prefix audit, full Lighting, or actual GPU output.
