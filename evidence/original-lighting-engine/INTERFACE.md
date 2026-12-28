# OriginalLightingEngine — interface for Main (leaf, NOT integrated)

Module `Lean4Terria/OriginalLightingEngine.lean`, namespace `Lean4Terria.OriginalLightingEngine`.
Imports only the pinned released `Lean4Terria.OriginalLightMap` (formal sha256
`17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0`). It is a natively verified
extension of that leaf. **No renderer, session or caller uses it yet.** Wiring it in is Main's job.
This is the new-lighting engine's frame state machine. It is **not** integrated game lighting.

Native identity: desktop 1.4.5.8 macOS `Terraria.exe` `d52c7ea7…03e0`, FNA `46d201f5…3171`,
shipped Mono 6.13.0 (main/bac5187f) `Terraria.bin.osx` `3160dcd6…4450` (arm64 + x86_64 slices).

## Types

| Lean | native |
|---|---|
| `State` = `{ engine : OriginalLightMap.Engine, scanner : TileLightScanner }` | the whole `LightingEngine` object (released fields plus `_tileScanner`) |
| `TileLightScanner` = `{ random : FastRandom, drawInvisibleWalls : Bool }` | `TileLightScanner._random`, `_drawInvisibleWalls` |
| `MainStatics` = `{ mapDelay renderCount : Int32, updateMap : Option Rectangle }` | `Main.mapDelay`, `Main.renderCount`, `Main.updateMap` (`Rectangle?`) |
| `Callees m` | every other static read or callee of the engine (table below) |
| `Fault` | `map` (released `OriginalLightMap.Fault`), `lightingPassIndex`, `wrappedParallelRange`, `callee` |

`m` is any monad with `MonadExceptOf Fault m`. State is passed in and returned. Use it linearly,
as with the released module.

## Operations

* `processArea c s main area : m (State × MainStatics)` is `LightingEngine.ProcessArea(area)`.
  One phase runs per call, chosen by the raw `s.engine.state`:
  * **0**: if the **old** `mapDelay > 0`, decrement it and skip the export. Otherwise (`≤ 0`,
    including `Int32.MinValue`) run `exportToMiniMap`. Then `renderCount := 3`.
  * **1**: `c.updateSceneMetrics`, then `renderCount := 0`.
  * **2**: `processScan`, then `renderCount := 1`.
  * **3**: `processBlurPresent`, then `renderCount := 2`.
  * Then the `TimeLogger.LightingByPass[_state]` access (`TimeLogData[4]`). A raw state outside
    `0‥3` runs **no** phase and throws `lightingPassIndex`; natively the state, maps and statics
    are unchanged. Valid states finish with `IncrementState` (`(s+1) % 4`).
* `exportToMiniMap c engine main` is `ExportToMiniMap`. It returns `main` unchanged if
  `!mapEnabled`, `active.Width ≤ 0` or `active.Height ≤ 0`. Otherwise it builds
  `(X+28, Y+28, W−56, H−56)` and intersects it (FNA `Intersect`) with `(0,0,maxX,maxY).Inflate(−40,−40)`
  and then with `MapHelper.sceneArea`. For each cell in `FastParallel.For(Left, Right) × [Top, Bottom)`
  it calls `c.mapUpdateLighting x y ((byte)Min(255, (int)(Max(Max(R,G),B) * 255)))` from the
  **active** map. Finally `updateMap := some area`.
* `processScan c s area`: released `beginScan` (`Inflate(28,28)`, `SetSize`, padding 18), then
  `TileLightScanner.Update()` (`_random.NextSeed()`), then `ShouldShowInvisibleBlocksAndWalls()`
  (`echoMonolith`, then `perspectiveCanSeeInvisibleBlocks`), then `exportTo`. `exportTo` stores
  `_drawInvisibleWalls`, then for each column `x`, row `y` of the inflated area: if not
  `InWorld(x,y,1)` or a null tile at `(x,y)`, `(x+1,y)`, `(x−1,y)`, `(x,y−1)`, `(x,y+1)`, it writes
  mask None and colour zero. Otherwise it writes `c.tileMask x y`, then `c.tileLight scanner x y`.
* `processBlurPresent c s` reads `decayInputs`, `gameUpdateCount` and `isCapturing`, in that
  order. It then runs the released `processBlur` and `present`.
* `parallelFor` is `FastParallel.For` in the game's multi-task mode. A count of 0 returns. A
  negative count throws `map (.negativeParallelRange n)`, the `CountdownEvent` exception, before any
  body runs.
* Lifecycle: `create nextGuidHash` draws the seeds in the order scanner → active map → working map.
  `rebuild nextGuidHash s` draws active → working. Rebuild keeps the scanner and the per-frame lists,
  sets the state to 0 and empties the areas. `clear` keeps the state, areas and scanner. Also provided:
  `addLight`, `getColor`, and `lightingAddLight gamePaused netMode`, which is
  `Lighting.AddLight(int,int,float,float,float)` (dropped while paused or when `netMode == 2`).
  `nextGuidHash` is `Guid.NewGuid().GetHashCode()`. It is non-deterministic natively, and Main owns
  the policy. Do not silently use 0.
* Also exported: `Rect.left/top/right/bottom/intersects/intersect` (FNA), `inWorld`,
  `isTileNullOrTouchingNull`, `shouldShowInvisibleBlocksAndWalls`, `mathMaxSingle` (Mono corlib
  `Math.Max(Single)`), `miniMapLight`.

## Callees (Main adapter map)

| field | native | provider for Main |
|---|---|---|
| `mapEnabled` | `Main.mapEnabled` | Main state |
| `maxTiles` | `(Main.maxTilesX, Main.maxTilesY)` | world |
| `sceneArea` | `MapHelper.sceneArea` | map/camera code (pending in Main) |
| `mapUpdateLighting x y b` | `Main.Map.UpdateLighting` → `MapHelper.CreateMapTile` | **pending** minimap module. It must touch only tile `(x,y)`, because columns run concurrently natively. Sky rows store 255 (`GetBackgroundType(ref light)`), and null tiles store nothing. |
| `updateSceneMetrics` | `Main.UpdateSceneMetrics()` | released `OriginalSceneMetricsClock` / scene-metrics caller (the capture-time early return is inside the callee) |
| `echoMonolith`, `perspectiveCanSeeInvisibleBlocks` | `Main.SceneMetrics.EchoMonolith`, `.PerspectivePlayer.CanSeeInvisibleBlocks` (a null player throws `NullReferenceException`) | scene metrics / player |
| `tileIsNull x y` | `Main.tile[x,y] == null` | world tiles |
| `tileMask x y` | `TileLightScanner.GetTileMask(Main.tile[x,y])` | released `OriginalTileLightMask` (`862a2a84…`) |
| `tileLight sc x y` | `TileLightScanner.GetTileLight(x, y, out c)` with `sc` = scanner after `Update` and after the `_drawInvisibleWalls` store | **pending** `OriginalTileLightSources` (other worker). It must not mutate the scanner (natively verified for 242,868 cells). |
| `decayInputs` | `Main.waterStyle`, `PerspectivePlayer.nightVision/blind/blackout/headcovered`, `Main.SceneState.air/solidLightDecay` | released `DecayInputs` |
| `gameUpdateCount`, `isCapturing` | `Main.GameUpdateCount`, `CaptureManager.Instance.IsCapturing` | Main |

## Caller contract (not in this module)

`Lighting.LightTiles(area)` sets `Main.render = true`, calls `UpdateGlobalBrightness()`, then calls
`_activeEngine.ProcessArea(area)` once. `Main.DoDraw` calls `LightTiles` once per ordinary drawn
frame and twice more on forced redraws (`renderNow`) and lightning. The exact control flow is in
`.lake/original-scene-metrics-clock/` (INTERFACE/REPORT, `Main.DoDraw` IL). The area is
`Main.GetAreaToLight()`. The phase must come from `State.engine.state`. Do not keep a second
phase counter (for example `OriginalSceneMetricsClock.State.phase`) for the same engine. Use one
or the other as the source of truth. `GetColor` readers observe the active map/area, which changes
only at phase 3 (`Present`). Updates without a draw do not advance the engine.

## Pending (NOT provided; do not substitute zero/false/default)

* `GetTileLight` sources (other worker) and `WorldMap.UpdateLighting` / `CreateMapTile` (minimap).
* `SceneMetrics.Scan` contents, `Main.GetAreaToLight`, `UpdateGlobalBrightness`, `Main.render`,
  the DoDraw cadence wiring, and the GUID seed policy.
* Native partial state after a fault: `Except`/`throw` returns only the fault. Natively, a fault
  in a scan or export leaves partial writes (for example, the scanner already advanced). Main must
  treat these faults as fatal, as the game would (worker-thread exceptions crash the process).
* `FastParallel.ForceTasksOnCallingThread = true` mode, legacy/retro/other `LightMode` engines,
  other `Lighting.AddLight` overloads and callers, GPU/renderers, `TimeLogger` timing values, and
  `AddGameplaySnapshotComponents`.
