# OriginalLightMap — interface for Main (leaf, NOT integrated)

Module `Lean4Terria/OriginalLightMap.lean`, namespace `Lean4Terria.OriginalLightMap`.
Imports nothing but Lean core (no `Lean4Terria.*` dependency), so it can be added to any
closure without touching shared modules. It is a standalone, natively verified leaf: the formal
`OriginalDesktop.lightAt` is still the depth-grayscale approximation and **no renderer reads this
module yet**. Wiring it is Main's job (Root assigns).

Native identity: desktop 1.4.5.8 macOS `Terraria.exe`
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, `FNA.dll`
`46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`, `ReLogic` loaded from the
exe's embedded resource. Method tokens (desktop): `LightMap` `.ctor` 100672197, `Blur` 100672202,
`BlurPass` 100672203, `BlurLine` 100672204, `IndexOf` 100672205, `SetSize` 100672206,
`<BlurPass>b__46_0/1` 100672207/8, `Clear` 100672200; `FastRandom` 100669609‥100669622;
`LightingEngine.GetColor` 100672165, `ProcessScan` 100672168, `ProcessBlur` 100672169,
`Present` 100672170, `UpdateLightDecay` 100672171, `ApplyPerFrameLights` 100672172.
`TerrariaServer.exe` has byte-identical bodies for all 64 methods of these types but **different
tokens** (e.g. `get_NonVisiblePadding` 100672179 desktop vs 100671804 server) — use the desktop
identities.

## Types (every field is a real native field)

| Lean | native | notes |
|---|---|---|
| `Vector3` (`x y z : Float32`) | FNA `Vector3` | compare with `bitEq` (bits, so NaN/−0 are exact) |
| `Rectangle` (`x y width height : Int32`) | FNA `Rectangle` | `contains` = `Contains(int,int)`/`Contains(Point)`, `inflate` = `Inflate` (wrapping `Int32`) |
| `FastRandom` (`seed : UInt64`) | `Terraria.Utilities.FastRandom` | value type, pure functions return the advanced copy |
| `LightMaskMode` = `UInt8` | `LightMaskMode : byte` | 0 None, 1 Solid, 2 Water, 3 Honey, 4 CrackedBricks; **bytes ≥ 5 are legal and mean “no decay”** |
| `LightMap` | `Terraria.Graphics.Light.LightMap` | `nonVisiblePadding width height : Int32`, `colors : Array Vector3` (= `_colors`, physical length), `mask : Array UInt8` (= `_mask`), the five decay properties, `random : FastRandom` (= `_random`) |
| `Engine` | `LightingEngine` minus `_tileScanner` | `perFrameLightSwapUpdateCount`, `perFrameLights`, `oldPerFrameLights`, active/working map + processed area, `state` |
| `DecayInputs` | inputs of `UpdateLightDecay` | `Main.waterStyle`, `PerspectivePlayer.nightVision/blind/blackout/headcovered`, `Main.SceneState.airLightDecay/solidLightDecay` |
| `Fault` | native exception / schedule dependence | see below |

Indexing is column-major: `indexOf x y = x * height + y` (wrapping `Int32`), bounded by the
**physical** array length, not by `width * height` (stale cells beyond `width*height` are
reachable exactly as natively).

## Operations and exact order

LightMap (`LightMap.*`):

* `create seed` — `.ctor()`: 203×203, physical arrays 41209, padding 0, air 0.91, solid 0.56,
  cracked 0.8, water `(0.88,0.96,1.015)*0.91`, honey `(0.75,0.7,0.6)*0.91` (Single products).
  Natively `seed = FastRandom.ofGuidHash (Guid.NewGuid().GetHashCode())` — non-deterministic;
  Main must choose/persist a seed policy explicitly (do not pretend it is 0).
* `get`/`set`/`getMask`/`setMaskAt` — `get_Item`/`GetLight`, `set_Item`, `GetMask`, `SetMaskAt`;
  `.indexOutOfRange` exactly when the CLR throws.
* `clear` — zeroes every physical colour and mask slot.
* `setSize w h` — reallocates zeroed arrays of `w*h` only when `w*h` (wrapping) **exceeds** the
  physical length; otherwise keeps old contents (no clear). Always sets `width`, `height`.
  Padding is a separate field (`{ m with nonVisiblePadding := p }` = `set_NonVisiblePadding`).
* `blur` — `Blur()` as the game runs it: `[columns For(0,W); rows For(0,H)] × 2; _random.NextSeed()`.
  Columns: forward `(i,0)→(i,H−1−pad)` stride 1, then backward `(i,H−1)→(i,pad)` stride −1.
  Rows: forward `(0,j)→(W−1−pad,j)` stride H, then backward `(W−1,j)→(pad,j)` stride −H.
  `BlurLine`: per channel, `acc < cell` ⇒ `acc := cell, flag := false`; else if `!flag`:
  `acc < 0.0185` ⇒ `flag := true` else `cell := acc`. Unless all three flags are set, the
  unflagged channels decay by the cell mask: air/solid/cracked scalar, honey per channel, water
  `acc * (water.c * r)` with `r = Next(98,100)/100f` from `_random.WithModifier((ulong)(long)i)`
  (`_random` itself is only advanced once per `Blur`). `.negativeParallelRange` when `W<0`/`H<0`
  reaches its `For` (`CountdownEvent` throws); `.scheduleDependent` when `W>1` and padding is
  outside `[0,H]` (column lines overlap across threads). Index faults in the native
  multi-threaded run are worker-thread exceptions (process crash), see REPORT.
* `blurSingleTask` — `Blur()` under `FastParallel.ForceTasksOnCallingThread = true`; exact for
  every input (negative ranges are empty). Equal to `blur` wherever `blur` succeeds.

Engine (`Engine.*`, `updateLightDecay`):

* `create activeSeed workingSeed`, `rebuild`, `clear`, `addLight`, `incrementState` (`(s+1)%4`).
* `getColor x y` — `LightingEngine.GetColor`: `Vector3.zero` outside `_activeProcessedArea`,
  else active map at `(x − area.X, y − area.Y)`.
* `beginScan area` — map half of `ProcessScan`: `Inflate(28,28)`, `_workingProcessedArea`,
  `SetSize(area.W, area.H)`, `NonVisiblePadding = 18`. **Then the tile scanner must write every
  cell of the inflated area** through `exportCell x y mask color` (`SetMaskAt` then `set_Item`).
  `exportNullCell` is the scanner's null/out-of-world branch (mask None, colour zero) — the only
  scanner branch provided. `TileLightScanner.Update()` (its own `_random.NextSeed()`) is pending.
* `updateLightDecay m inputs` — resets air 0.91 / solid 0.56 / honey, water by style
  (0,1,7,8 default; 2–6, 9, 10, 12, 13 own; **11, ≥14 and negatives keep the previous water
  decay**), then ×1.03 night vision, ×0.95 blind, ×0.85 blackout, ×0.85 headcovered, then
  × SceneState air/solid. Cracked-brick decay is never touched.
* `applyPerFrameLights e gameUpdateCount isCapturing` — list = `old` if
  `gameUpdateCount == swapCount` else current; each light inside `_workingProcessedArea` is
  merged with `MathHelper.Max(map, light)` (`a > b ? a : b`, map first); then unless capturing:
  swap lists if counts differ, clear the current list, `swapCount := gameUpdateCount`.
* `processBlur e decay gameUpdateCount isCapturing` — `UpdateLightDecay; ApplyPerFrameLights;
  working.Blur()`; `present` swaps active/working maps **and** areas.

Native frame order (`ProcessArea`, one phase per call, then `IncrementState`):
state 0 minimap export (pending), 1 `UpdateSceneMetrics` (pending), 2 `ProcessScan`
(= `beginScan` + scanner export), 3 `ProcessBlur` + `Present`. Who calls `ProcessArea` how often
per frame, and with which area, is pending (Lighting/Main frame phase).

Colour conversions (renderer side, from the engine `Vector3`):
`lightingGetColor gameMenu globalBrightness v` = `Lighting.GetColor(int,int)`;
`lightingGetColorTinted gameMenu v oldColor` = `Lighting.GetColor(int,int,Color)` and
`GetColor(Point,Color)`; `lightingGetColorPoint` = `GetColor(Point)`; packed FNA colour
`R | G<<8 | B<<16 | A<<24`. NaN / out-of-range float→int conversions return
`.runtimeDependentConversion` (they differ between x64 and arm64 runtimes); no LightMap value
produced from non-negative finite sources reaches them.

## Ownership / performance contract

Pass maps and engines linearly (do not keep old copies alive) so `Array.set!` stays in place;
the module detaches arrays before updates (`{ m with colors := #[] }` pattern).

## Pending (NOT provided — do not substitute zero/false/default and call it complete)

* `TileLightScanner` lit-tile branch: tile/wall/liquid/surface/hell light sources and
  `GetTileMask` (masks for solid/water/honey/cracked bricks), `_drawInvisibleWalls`, scanner RNG.
* All `Lighting.AddLight` callers (torches, items, projectiles, dust, NPCs, players) and
  `Lighting.Initialize`/mode switching; legacy/retro/`LightMode` White/Trippy engines.
* `ProcessArea` phases 0/1, `ExportToMiniMap`, the frame phase/cadence and area choice,
  `Main.renderCount`, `GameUpdateCount` and `CaptureManager` sources, `GlobalBrightness`.
* Every renderer that consumes the colour; GPU/shader lighting; the cached tile render targets.
* The real game runs Mono 6.13 (arm64/x86_64), the comparison ran RyuJIT .NET 8 (x86_64 under
  Rosetta). One expression is runtime-sensitive (water `acc * (water * r)`); see REPORT.
