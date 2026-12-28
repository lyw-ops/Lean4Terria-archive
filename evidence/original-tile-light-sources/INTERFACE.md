# OriginalTileLightSources — interface for Main (leaf, NOT integrated)

Modules (namespace `Lean4Terria.OriginalTileLightSources`):

* `Lean4Terria/OriginalTileLightSources.lean` — the scanner methods.
* `Lean4Terria/OriginalTileLightSources/Basic.lean` — native value types and every static callee.
* `Lean4Terria/OriginalTileLightSources/Arms.lean` — GENERATED (`claude/gen_arms.py`) data: the 327 arms of the
  five large frame switches of `ApplyTileLight`, exact `ldc.r4` bits, IL label per element.

Imports only the released `OriginalLightMap` (17aeaf5a…, `Vector3`, `FastRandom`) and the released
`OriginalTileLightMask` (862a2a84…, `LightIsBlocked` reused, not duplicated). No shared module imports it yet.

Native identity: desktop 1.4.5.8 `Terraria.exe` d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0.
Methods: `GetTileLight` 100672130, `ApplyLiquidLight` 100672131, `ApplyWallLight` 100672133, `ApplyTileLight`
100672134 (IL_0000‥IL_4623), `ApplySurfaceLight` 100672135, `ApplyHellLight` 100672136, `Update` 100672127;
callees `TorchID.TorchColor` 100671654 + `TorchID.Initialize` 100671653 providers, `Main.hslToRgb` 100667016,
`Main.hue2rgb` 100667017, `WorldGen.paintColor` 100667979, `WorldGen.SolidTile3` 100668280/100668281,
`WorldGen.InWorld` 100667738, `Utils.MultiplyRGBA` 100667512, `PortalHelper.GetPortalColor` 100673142,
`LiquidRenderer.GetShimmerBaseColor` 100673172 / `GetShimmerWave` 100673167, `Main.get_UnderworldLayer` 100666501,
`Tile` getters; FNA `Color` ctors/`ToVector3`/`op_Multiply(Color,float)`, `Vector4.Lerp`/`op_Multiply`,
`MathHelper.Clamp/Lerp`.

## Inputs (all required; nothing defaults)

* `Tile` — the nine real instance fields (`type wall liquid sTileHeader bTileHeader bTileHeader2 bTileHeader3
  frameX frameY`); getters (`active`, `color`, `wallColor`, `lava`, `honey`, `shimmer`, `slope`, `halfBrick`,
  `invisibleBlock`, `invisibleWall`, `inActive`, `nactive`) are the native bit tests.
* `Grid := Int32 → Int32 → Except Fault (Option Tile)` — `Main.tile[x, y]`: a tile, a native null (`none`, NOT
  air) or `indexOutOfRange`. Back it with the real grid.
* `Context` — real arrays `tileLighted tileNoSunLight wallLight allowLightInWater tileSolid tileSolidTop
  liquidAlpha`, `jellyfishCageMode` (row-major rows×cols), `mask : OriginalTileLightMask.Context`
  (`tileBlockLight`, `CrackedBricks`, scanner `_drawInvisibleWalls`), and scalars `cageFrames worldSurface
  maxTilesX maxTilesY tileColor mouseTextColor discoR/G/B demonTorch globalTimeWrappedHourly
  timeForVisualEffects dayTime time raining sundialCooldown moondialCooldown shimmerDarken netMode myPlayer`.
  Lookups fault exactly at the native bounds. `TorchID._lights` is the fixed table `TorchID.Initialize` builds
  (the game calls it at startup; the probe had to call it explicitly — `_lights` was null after
  `Initialize_TileAndNPCData1/2`).
* `MainRand σ` — `Main.rand` provider: `state : Option σ` (null = `none`) and the real
  `UnifiedRandom.NextDouble`. `Utils.NextFloat` = `(float)NextDouble()`.
* `Scanner` — `_random : FastRandom`.

## Operations (exact native order)

* `getTileLight c grid scanner rand x y : CellLight σ` — `Main.tile[x,y]`; `local = _random.WithModifier(x,y)`;
  `(int)worldSurface`; null tile ⇒ `nullReference`; `y <= surface` ⇒ surface, else `y > maxTilesY-200` ⇒ hell;
  wall; tile if `active()`; liquid. `result : Except Fault (Vector3 × FastRandom)` (colour, final local random);
  `rand` is `Main.rand` after the call **also on a fault** (a surface draw before a later fault persists).
  `_random` is never advanced here.
* `Scanner.update` — `_random.NextSeed()`; Main must call it where `TileLightScanner.Update` runs (per scan).
* `applySurfaceLight c grid rand tile x y light : M (Vector3 × MainRand σ)` — at most one `Main.rand` draw
  (cell liquid ≥ 200, `liquidAlpha[13] > 0`); `Main.rand == null` ⇒ `Fault.mainRandNullTimeSeeded` (natively a
  `TickCount`-seeded generator is created — Main must keep `Main.rand` non-null on the scanning thread or accept
  non-determinism explicitly).
* `applyHellLight`, `applyWallLight c tile rnd light : M (FastRandom × Vector3)`,
  `applyTileLight c grid tile x y rnd light : M (FastRandom × Vector3)`, `applyLiquidLight c tile light`.
  Local `FastRandom` draws: wall 137; tiles 37, 125, 149, 215, 327, 405, 519, 592, 717, 718, 26/31/695/696,
  70/71/72/190/348/349/528/578 — in native call order. Tiles 125, 235, 238 write `lightColor` directly.
* Faults: `nullReference`, `indexOutOfRange`, `divideByZero` (cage `% cageFrames`), `arithmeticOverflow`,
  `runtimeDependentConversion` (`conv.i4`/`conv.u1` of NaN/out-of-range float: JIT-defined), `mainRandNullTimeSeeded`.

## Runtime scope

All `Single` arithmetic is `Float32` with one rounding per IL op, verified bit-exact on the **shipped macOS Mono
6.13** (arm64 and x86_64/Rosetta). `Math.Sin/Cos` are libm via Lean `Float.sin/cos`; `Math.Round` is half-even.
NaN payloads are not observable through Lean's `Float32.ofBits/toBits` (canonicalized); results that are NaN on
both sides are counted separately in the report.

## Not in this leaf (pending, Main/other leaves)

`ExportTo` / `IsTileNullOrTouchingNull` / scan area & per-cell loop (`GetMaskMode` is the mask leaf), when
`Update` is called, the `LightingEngine` phases, `AddLight` gameplay sources, minimap export, renderer/GPU,
the `TickCount` seeding of a null `Main.rand`, `TorchID.Initialize` call site.
