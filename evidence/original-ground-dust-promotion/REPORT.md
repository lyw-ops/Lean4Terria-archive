# Formal promotion of audited basic ground dust

2026-11-19. **RELEASED**. Scope: only `Lean4Terria/OriginalCombat/Dust.lean`, new `Lean4Terria/OriginalBasicDustDraw.lean`, and `.lake/original-ground-dust-promotion/`. No shared caller, Combat, Session, Desktop or native changes by this agent.

## Result

The released private ordinary dust proposal is now promoted into formal modules, with the old API retained. A separate drawing module avoids importing chat-layout rendering into the base particle physics module. The formal drawing and new bulk-update helpers explicitly pass non-basic dust through unchanged, preserving existing specialized dispatch ownership.

Formal tested SHA256:

| Source | SHA256 |
|---|---|
| OriginalCombat/Dust.lean | `c7bb7a310232c0d43dba38b1141fc9e8c5eaa324fe06209f34c85d0a3840714d` |
| OriginalBasicDustDraw.lean | `f67db65f02b53c07a8aa10a4ecbcaccdfdc1eee2ed585eb753b29e225027ad66` |

Base changes: independent physical capacity and visual drawBudget; GetAlpha channel clamping; supported-basic predicate; ordinary basic update helper with quality-budget removal; shared occupancy reconstruction from all live particles. Drawing changes: full ordinary pose/lighting/overlay outputs plus accurate survivors, including native draw-stage opaque-black and expanded-rectangle removals. Only IDs **0,1,2,7,8,9,10,11** are covered by the new ordinary dispatch. The `DustParticle.advance` calculation itself is unchanged.

The preceding formal Dust SHA was `8a281f6496b540127704fdcc0c3531916c10e1e952e2975169fb0d582444c579`. `Dust.before.lean` and `Dust.promotion.diff` preserve the exact promotion. `formal-sources/` freezes the tested new source copies. Root has not been credited with caller integration by this report.

## Actual formal-source build and replay

`build_replay.py` reads formal source files directly from `Lean4Terria/`, recursively checks local imports for cycles, and uses **only** private `build/lib` project imports. It compiles OriginalWorld, OriginalCollision, UnifiedRandom, formal Dust, ForestChatLayout and formal BasicDustDraw from source to olean/C/object files, then compiles and statically links `ReplayFormal.lean`. There is no import of the private GroundDustLifecycleProposal and no use of shared `.lake/build`.

Lean4.35.0, bundled toolchain C compiler, floating-point contraction disabled by normal Lean C flags. The linked executable SHA256 is `54aa0c185cb7fb31d0e6dbe9afb475fea8f661e0242b4641ee26cbc473b552e5`. `build-receipt.json` records each formal source SHA, exact commands and binary hash. `build-and-replay.log` and `formal-replay.log` both preserve the success.

**29/29 scenarios pass**, carrying the Lean pool/random/particles independently from declared seeds and inputs:

- 3570 complete original Dust.UpdateDust calls.
- 3452 complete original Main.DrawDust calls.
- 39622 original FNA Sprite records, all 13 float fields, color, texture, effects and order compared.
- 336 standalone original GetAlpha/GetColor pairs, plus continuous survivor color checks.
- Birth, post-update and every post-draw active state; all particle Float32 bits/default fields; full RNG table/cursor; density and slot reuse.

Replay now calls formal `withLiveParticles` after both update and draw, so that API is exercised through repeated births and slot reuse, not merely compiled. Normal lifetime, wood7, noGravity, budget8 pressure, floor, wind.8, moving viewport, bottom death, black and changing light, far camera, absent/multiple draws, overlays and transparent-black cases all remain exact. Full details and original CIL facts remain in the previous audit REPORT; this round replays its immutable original data instead of repeating native capture.

## Successfully compiled AND linked negative controls

`run_controls.py` takes the exact current formal two-file snapshots and applies one mutation in the matching formal file per variant. Canonical module names are preserved. Both modules and ReplayFormal are freshly Lean/C compiled and linked inside each private variant directory. The 13 binaries dynamically link the same installed Lean toolchain runtime; all are retained with per-variant receipts. **13 compiled /13 linked /13 rejected at runtime** against the complete29-scene original data.

The controls cover physical budget conflation; horizontal drag; gravity; noGravity drag; shrink; spin; omitted black removal; incorrectly removing transparent black; omitted overlay; origin; rotation; omitted offscreen-only removal; and missing channel clamps. `controls/results.json` includes exact first differences. For example, black removal fails at black-light tick0 (16 versus0 survivors), transparent-black removal at alpha255-black tick0 (0 versus16), offscreen-only removal at far-camera tick30 (16 versus0), and overlay removal yields16 versus32 sprites.

The initial control setup used a two-entry LEAN_PATH assuming module-level fallback; Lean selects the first package directory and therefore could not find OriginalCollision. That was a **harness compile setup failure**, not a killed mutation. `controls-first-setup.log` and `controls-first-Dust-lean.log` are retained. Corrected variants physically copy the already isolated positive dependency oleans into their own package root and all13 then compile/link/execute. No compile failure is counted as a successful negative control.

## Compatibility and specialized dispatch

`check_compatibility.py` separately compiles the40-module project dependency closure of existing OriginalHeldItemLight, OriginalDarkCaster, OriginalManaRefillEffects and OriginalForestGuideArrow sources. Positive dependency oleans are copied from the private formal build; every other module is freshly compiled from unchanged source with hashes checked. All consumers compile unchanged, and no import cycle appears. Existing modules are read only. The repository contains no positional DustPool.mk call sites requiring a constructor-arity migration.

`BoundaryChecks.lean` is a narrow dispatch-contract check: unsupported types4/5/6/26/29/45/172 stay unchanged through both new helpers even in a deliberately non-basic out-of-view/over-budget state; no special sprites are emitted. This protects against accidentally applying common motion or black culling to established special dust branches. It does not prove those types' complete native paths. Root must continue their existing specialized update/draw implementations and apply the global maxDustToDraw slot rule around the mixed dispatcher.

## Original evidence and safety boundary

The reused native source is physical original desktop1.4.5.8 `Terraria.exe`, SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`. `native-evidence-references.json` binds the original29-scene file, original integrity guard, complete game-CIL parity receipt, private proposal and old manifest. All **354 old evidence files** still match the released manifest; no original evidence was overwritten.

The old capture ran complete game methods with unchanged CIL/locals/EH for all21041 game methods. It declared a real fixed LightMap and no-GPU Loaded texture/container state; private recording FNA suppresses actual GPU flush/scissor and final EffectPass.Apply state restoration. The complete methods execute under that explicit backend seam. No full GPU/window/startup or computed Lighting propagation proof is claimed. The formal replays inherit this evidence boundary; they do not upgrade it.

This round made no native recapture, GUI/window, installation, save, Git, network or shared build changes. The new helpers assume ordinary core dust defaults (fadeIn0, fullBright=false, shader/customData null); other dust types and arbitrary special states remain outside their proven dispatch.

## Root integration remaining

See `INTERFACE.md`. The important caller obligation is to persist draw survivors at actual DrawDust times, after the last emitted black sprite, and to preserve shared physical-slot sprite ordering with mana/special cohorts. Update and draw cameras are separate inputs. All-cohort occupancy must be reconstructed before subsequent allocation. These are Root-owned steps, not completed by this module-only task. Application build, full integrated timeline replay and GUI acceptance still belong to Root.
