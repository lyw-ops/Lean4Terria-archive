# TileLightSources — Claude checkpoint (WIP, NOT released) 2026-11-19

Owner now: Claude session (GPT run3 finished/exited before any write; its 294-line WIP preserved at
claude/prior-wip/OriginalTileLightSources.gpt-run3-2a3ac8e6.lean; build-r3/r4/r5 untouched).

## Source (rewritten from complete CIL; hashes in CHECKPOINT-sha256.txt)
- Lean4Terria/OriginalTileLightSources.lean — GetTileLight, ApplySurface/Hell/Wall/Tile/LiquidLight, Update; all
  110 ApplyTileLight dispatch labels (147 types) hand-written with IL labels; LightIsBlocked = released mask leaf.
- OriginalTileLightSources/Basic.lean — Tile raw fields+getters, Color/Vector4/MathHelper, hslToRgb/hue2rgb,
  paintColor, MultiplyRGBA, TorchColor + 24 Initialize providers, GetPortalColor, GetShimmerBaseColor/Wave, SolidTile3.
  Main.rand = required provider (null => explicit Fault.mainRandNullTimeSeeded). No defaults/no-op/pending.
- OriginalTileLightSources/Arms.lean — GENERATED (claude/gen_arms.py) 327 arms of the 5 big frame switches, exact ldc.r4 bits.
- Checks: dispatch type sets == CIL tree (claude/dispatch_map.py); 145 f32 + 16 f64 literals bit-exact (claude/litcheck).

## Builds
- Root private_build.py: claude-b1 compile fail (fixed), claude-b2 compiles all units but LINK FAILS (-lgmp: rsp lacks -L toolchain/lib).
- claude/build.py (released-leaf recipe + -L fix): build-r1..r3 linked; build-r3/ReplaySources current.

## Native evidence (shipped Mono 6.13 arm64, physical private copies, sandbox, integrity before==after)
- mono-arm64-uzixoocd (seed 20261119, tiles): 25694 calls, 0 fail.
- mono-arm64-qfscu513 (seed 4242, all families): 59112 calls, 0 fail; boundaries: 33 runtime-dependent conv.i4,
  21 Main.rand null (time-seeded); 88 equal only up to NaN payload (Lean Float32 ofBits/toBits canonicalize NaN).
  Coverage: replay-r3-arm64-qfscu513.txt (715 keys; G surface/middle/hell, liquids 5 kinds, tint 88-93/241, paint).
- x86_64 Rosetta capture (seed 4242) was started in background -> x86-capture.log; NOT yet replayed.

## Pending before RELEASE
1. Replay the x86_64 corpus.  2. Frame-switch arm coverage is partial (lamp 23/64, candle 12/64, candelabra 36,
   chandelier 29, lantern 9/71 indices): add targeted frame enumeration to SourcesProbe.  3. Add -0.0 inputs.
4. Compiled negative controls (planned ~25 mutants via build.py --override; none built yet).
5. INTERFACE.md / REPORT / RELEASE.json only after 1-4.
- x86_64 Rosetta mono-x86_64-6nxq3gru: TOTAL 59112 calls, 0 failures; 88 passes equal only up to NaN payload (Lean Float32 bit API canonicalizes NaN)
