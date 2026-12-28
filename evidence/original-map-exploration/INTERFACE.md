# OriginalMapExploration — interface for Main (leaf, NOT integrated)

Module `Lean4Terria/OriginalMapExploration.lean`, namespace `Lean4Terria.OriginalMapExploration`.
Lean core only, with no `Lean4Terria.*` import. No caller, renderer or save code uses it yet; wiring it in is Main's job.
Light bytes are plain `UInt8` arguments, so the module does not depend on the lighting leaves.

Native identity: desktop 1.4.5.8 `Terraria.exe` `d52c7ea7…03e0`, verified inside the shipped Mono
6.13.0 (`Terraria.bin.osx` `3160dcd6…`, arm64 and x86_64 slices). Method tokens (desktop):
`WorldMap.UpdateLighting` 100671484, `Update` 100671481, `IsRevealed` 100671483,
`QueueUpdate` 100671487/100671488, `UpdateType` 100671485/100671486, `ConsumeUpdate` 100671480,
`.ctor` 100671479, `Clear` 100671494, `MapHelper.CreateMapTile` 100671453, `GetTileType` 100671454,
`GetWallType` 100671455, `GetBackgroundType` 100671456, `GetMapTileXnaColor` 100671451,
`MapColor` 100671450, `WorldGen.paintColor` 100667979.

## Types

| Lean | native |
|---|---|
| `MapTile` (`type : UInt16`, `light extraData : UInt8`) | `Terraria.Map.MapTile`: colour in bits 0‥4, `UpdateQueued` in bit 6, `IsChanged` in bit 7 |
| `WorldMap` (`maxWidth maxHeight : Int32`, `tiles`) | `WorldMap`: `_tiles[x, y]` stored at `x * MaxHeight + y`, with a bounds check per dimension |
| `Tile` (`type wall liquid sTileHeader bTileHeader bTileHeader3 frameX frameY`) | the `Terraria.Tile` fields the map reads, with the native bit accessors |
| `Lookups` | `MapHelper.Initialize()` output (`tileLookup`, `wallLookup`, `colorLookup` packed, `snowTypes`, positions, `wallRangeStart/End`) plus `WallID.Count` |
| `Env` | `Main.worldSurface/rockLayer/maxTilesY/remixWorld`, `WorldGen.generatingWorld`, `DebugOptions.ShowUnbreakableWall`, `MapHelper.sceneArea/sceneSnowiness` |
| `Sections` | `Main.sectionManager`: width, height and bit 0 of each `BitsByte` |
| `Callees m` | `tileAt` (`Main.tile[x,y]`, where `none` means null), `isMushroomTree` (tile 5 only), `tileBaseOption` (only for `specialBaseOptionTypes`) |
| `Fault` | `indexOutOfRange`, `runtimeDependentConversion`, `negativeDimension`, `callee` |

`m` is any monad with `MonadExceptOf Fault m`.

## Operations (native order)

* `WorldMap.create w h`, `get`, `set` (= `SetTile`), `clear`.
* `updateLighting c env lk map x y light → (changed?, map)`. It returns false when both the new
  and the stored light are 0. Otherwise it builds `CreateMapTile(x, y, max(old, light), 0)` and
  stores it only when it is not `Equals` the old tile. `Equals` compares light, type and colour,
  not the queued or changed bits. A stored tile is always marked changed (`Create` sets bit 7),
  and the queued bit is dropped.
* `update c env lk map x y light`: `_tiles[x, y] = CreateMapTile(x, y, light, 0)`, unconditionally.
* `isRevealed map x y`: `Light > 0`.
* `queueUpdate map x y → (queued?, map)`: false when the tile is unrevealed or already queued.
  Otherwise it sets bit 6 and returns true.
* `updateType c env lk sec map x y → (changed?, map)`: the queue consumer. It returns false if
  the tile is not queued. Otherwise it clears bit 6, and that store persists even when the result
  is false. It returns false if the tile is unrevealed or the section is not loaded
  (`x/200`, `y/150`). Otherwise it calls `CreateMapTile(x, y, Light, IsBackground ? Type : 0)` and
  stores the result when it is not `Equals` the current tile.
* `consumeUpdate map x y`: clears bit 7 (`IsChanged`).
* `createMapTile c env lk map x y light baseType`: a null tile gives `MapTile.empty`. Otherwise it
  runs `GetTileType`, then `GetWallType` if no type was found yet. If there is still none, it uses
  colour 0 and the original light, and takes `baseType` (if nonzero) or `GetBackgroundType`. The
  final type is `Create((ushort)(baseType + baseOption), (byte)newLight, (byte)color)`.
  `GetBackgroundType` reads **the map passed in** (`Main.Map`) for the snow scan. Natively that
  scan throws `IndexOutOfRange` near the left or top edge whenever `sceneArea` does not contain
  `(x, y)`.
* `getMapTileXnaColor lk tile → packed RGBA`: `colorLookup[Type]`, then paint (`mapColor`) if
  the colour is nonzero, then scaling by `Light/255` unless the light is 255.
* Also exported: `getTileType`, `getWallType`, `getBackgroundType`, `calcSkyGradient`,
  `isBackground`, `mapColor`, `paintColor`, `tileLoaded`, `clampSingle`, `convU1`,
  `specialBaseOptionTypes`.

## Main must provide (typed inputs / providers; never default them)

Root review (`root-review/REVIEW.md`, notes) requires all three of the following to be supplied by
the main session. The module has no built-in substitute for any of them.

1. **`Callees.tileBaseOption`**: `MapHelper.GetTileBaseOption(x, y, type, tile, ref option)` for
   the 62 types in `specialBaseOptionTypes` (1,915 IL lines; frame-based options for platforms,
   chests, ores, plants and so on). For tile 4 (torch) the native result is always 0, because the
   case stores 1 and then 0 (see REPORT).
2. **`Callees.isMushroomTree`**: `WorldGen.IsThisAMushroomTree(x, y)`, which is
   `WorldGen.GetTreeType(x, y) == 3`. It is called only for tile type 5.
3. **`Lookups`**: the `MapHelper.Initialize()` tables (`tileLookup`, `wallLookup`, `colorLookup`,
   `snowTypes`, `liquidPosition`, `skyPosition`, `dirtPosition`, `rockPosition`, `hellPosition`,
   `wallRangeStart`, `wallRangeEnd`) and `WallID.Count`. The verified native values are in the
   harness corpus (`TL`/`WL`/`CL`/`SN`/`POS`/`WC` lines of `harness/mono-arm64-b60skg2u/corpus.txt`).
   Some behaviour depends on these values; for example, `wallLookup[21] = 0` makes glass walls
   invisible on the map.

`Callees.tileAt` (`Main.tile[x, y]`), `Env` and `Sections` are Main's world state as well.

## Not provided

Map rendering, `WorldMap.Load`/save, `UnlockMapSection`, `ClearEdges`, `MapHelper.SaveMap`, the
`UpdateMap` drivers (`Main.updateMap` from the lighting engine, `Main.refreshMap`, the per-frame
queue walk), and multiplayer section loading. Partial native state after a fault (for example,
`UpdateType` clearing the queued bit before a later fault) is not representable in `Except`.
