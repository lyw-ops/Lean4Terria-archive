# OriginalCandlePlacement — caller contract

Module: `Lean4Terria/OriginalCandlePlacement.lean`, namespace `Lean4Terria.OriginalCandlePlacement`.
It imports only `Lean4Terria.OriginalPlacement` (and through it the tile rules, mining reach, item-use timing and
platform framing). Nothing else in the tree was edited. Evidence and limits are in the worker's report (returned to the root
session as text; the harness refused to write a `REPORT.md` file here).

## What the module provides

| Name | Original | Meaning |
|---|---|---|
| `tileForItem : UInt16 → Option UInt16` | `Item.createTile` | 148 → 49, 3117 → 372, 5322 → 646 |
| `isCandleItem`, `isCandleTile` | | membership tests |
| `advance terrain body timing stack held target : Result` | one `Player.ItemCheck` with the candle stack selected | see below |
| `canPlace grid cell` | `TileObject.CanPlace(x, y, candle, 0, dir, …)` | object cell + bottom anchor + world border |
| `cellAccepts tile`, `tableAnchor below`, `liquidAllows tile` | the two cell tests of `CanPlace`, `TileObjectData.LiquidPlace` | |
| `replaceableTarget id` | `Player.PlaceThing_IsReplaceableBlock` | which occupied targets `PlaceThing_Tiles` lets through |
| `inReach body cell` | `IsInTileInteractionRange(…, Simple, tileBoost + blockRange)` | `inToolRange body cell 5 3 0` |
| `staysOnSupport grid cell` | `WorldGen.CheckOnTable1x1` | `false` ⇒ the original calls `KillTile` on the candle |
| `dropForTile` | `WorldGen.KillTile_GetItemDrops` | 49 → 148, 372 → 3117, 646 → 5322 |
| `useAnimation = 15`, `useTime = 10` | item defaults × `tileSpeed 1` | |

```lean
structure Result where
  terrain : Terrain            -- with the candle written (type, frame (0, 0)) and platforms of the 3×3 reframed
  timing : Timing              -- itemAnimation / itemAnimationMax / itemTime / itemTimeMax after this ItemCheck
  stack : Option Stack         -- some {count := n - 1} after a placement; some {count := 0} while the last
                               -- animation still runs; none once that animation has ended
  placed : Option Cell         -- the cell that received the candle in this update
  blockMouse : Bool := false   -- always false (see "Main.blockMouse")
  sound : Option Sound         -- SoundEngine.PlaySound(0, x*16, y*16, 1, 1f, 0f) on every placement
  boundary : Option String     -- a branch of the original that is not reproduced (see "Boundaries")
```

`advance` draws no random number and takes none.

## The branch in `OriginalSession.State.useSelected`

Insert before `let placementTile := match stack.item with` (after the chest/dresser branch). This exact text is
what the evidence build compiles into a private copy of the session (`build.py`, `SESSION_EDITS[1]`):

```lean
  if OriginalCandlePlacement.isCandleItem stack.item then
    let placed := OriginalCandlePlacement.advance state.trackTerrain state.player.body state.itemUse stack held target
    let state := { state with itemUse := placed.timing }
    let state := match placed.boundary with
      | some why => { state with combat := { state.combat with
          npcBoundary := state.combat.npcBoundary.or (some (0, s!"candle placement: {why}")) } }
      | none => state
    return (state.replaceUsedStack selected placed.stack).adoptTerrain placed.terrain
```

plus `import Lean4Terria.OriginalCandlePlacement` at the top.

Argument mapping:

| `advance` argument | Session value | Original |
|---|---|---|
| `terrain` | `state.trackTerrain` | `Main.tile` |
| `body` | `state.player.body` | `position`, `width`, `height` (reach) |
| `timing` | `state.itemUse` | `itemAnimation`, `itemAnimationMax`, `itemTime`, `itemTimeMax` |
| `stack` | the `stack` `useSelected` already took from `state.equipped selected` | `inventory[selectedItem]`, including the emptied stack (`count = 0`) |
| `held` | the `held` argument of `useSelected`, i.e. what `updateSelectedItem` passes: `mayUse && target.isSome && canContinue` | `controlUseItem` as `ItemCheck` sees it |
| `target` | the `target` argument | `Player.tileTargetX/Y` |

Write back:

- `itemUse := placed.timing`.
- The slot through `replaceUsedStack selected placed.stack`. The emptied stack must stay in the slot as
  `some {count := 0}` until `advance` returns `none`: the original keeps `(type, 0)` in `inventory[selectedItem]`
  until the animation ends (`ItemCheck` IL_0783..07a3) and `itemTime` was set to `itemAnimation` for that reason.
  For hotbar slots `replaceUsedStack` already does this. For the cursor slot see "Reported differences" 1.
- The terrain through `adoptTerrain placed.terrain` (frame cache and liquid runtime as for the other placements).
  The original's `SquareTileFrame` also calls `Liquid.AddWater` for every cell of the 3×3 that holds liquid.
- `placed.sound`: the same request every other placement in `PlaceThing_Tiles_PlaceIt` makes. The session has no
  placement sound channel today; the evidence build drops it. On a desktop client this request draws from
  `Main.rand` when audible (`LegacySoundPlayer.PlaySound` IL_018e..0200: `Next(3)` and `Next(-10, 11)`).
- `lastItemUseAttemptSuccess`: nothing to do; the existing rule in `updatePlayer`
  (`before ≤ 1 && used.itemUse.itemAnimation > before`) covers the candle start.
- `wallUseHeld`, `releaseUseItem`: unchanged, written by `updateSelectedItem` as for every non-weapon item
  (`releaseUseItem := !mayUse`).

### `Main.blockMouse`

Do not write `state.blockMouse` from this branch. In 1.4.5.8 `PlaceThing_Tiles_PlaceIt` only writes
`Main.blockMouse = true` inside `if (PlayerInput.UsingGamepad && ItemID.Sets.SingleUseInGamepad[type] && … )`
(IL_01b0..01e6), and the consumable branch of `ItemCheck` (IL_197e..198e) only sets `itemTime = itemAnimation`
when the stack reaches zero; it no longer sets `blockMouse`. Natively `Main.blockMouse` stayed `false` in every
update of every run, including the last candle of a stack with the button held.

### Start gate, buffered hotbar change, Cursed

`advance` uses `Timing.advance held 15 (stack.count != 0)` exactly like `OriginalPlacement.advance`, so the
existing `noStart` / `canContinue` logic of `updateSelectedItem` applies unchanged: the candle items are
`autoReuse`, `ItemCheck_AutoReuseLogic` forces `releaseUseItem = true` every update, so a button held over from
another item starts the candle at once, and the animation renews at `itemAnimation == 1` while held. A candle is
placed whenever `controlUseItem && itemAnimation > 0 && itemTime == 0` after the decrements, also while a hotbar
change is buffered (scenario `switch_while_held`).

### How a placed candle reaches the scene scan

No extra call. The tile is in `state.terrain` with id 49 / 372 / 646 and frame `(0, 0)`; the next
`State.drawLighting` scan counts it (`frameX < 18`), the zone flag follows, and the Buff follows one update later.
Scenario `peace_last_scan`: two Peace Candles placed, the stack emptied, the hotbar moved to the pickaxe;
`PeaceCandleCount` 1 then 2, `ZonePeaceCandle` and Buff 157 stay through the remaining 63 updates, all compared.

## Boundaries (`Result.boundary`)

The fields other than `boundary` then hold the state *before* the unreproduced branch (timing advanced, nothing
placed, nothing consumed).

1. `"candle placement over a tile that TileObject.Place cuts first"`: the target holds a tile that both
   `PlaceThing_IsReplaceableBlock` and `CanPlace` accept (cut tiles such as 3, 24, 28, 32, 51, 52, 61, 62, 69, 71,
   73, 74, 81–84, 110, 113, 115, 165, 184–187, 201, 205, 227, 231, 233, 236, 254, 324, 352, 382, 444, 454, 485,
   518, 519, 528–530, 549, 624, 636–638, 655). The original calls `WorldGen.KillTile` on it (drops, sound, 0–10
   draws of `Main.rand` depending on the tile) and then places. Not ported.
2. `"placed candle removed at once by WorldGen.CheckOnTable1x1"`: the support is a platform hammered to slope 1
   or 2 without a flat platform on its low side. `CanPlace` accepts it, `SquareTileFrame` then kills the new
   candle and drops the item (random draws). Not ported.

## Interaction with the held candle light

`Player.ItemCheck_EmitHeldItemLight` (Water / Peace Candle random draws) is the production session's own
`OriginalHeldItemLight` call in `updatePlayer`, after `updateSelectedItem`. The candle branch needs nothing from it
and does not touch `itemRandom`. The final evidence build is the production session of that state plus only the
branch above; with it the complete UpdatePlayers stream matches while Water and Peace Candles are held, started,
placed and emptied (`water_hold`, `peace_last_scan`, `switch_while_held`, `tap_then_move`).
The held light reads `inventory[selectedItem].type`; the emptied stack kept in the slot (`count = 0`) still has to
count as that item until it turns to air — the existing `state.equipped selected` does that for hotbar slots.

## Reported differences in existing code (not patched; evidence in the worker's report)

1. Cursor stack (slot 58): `State.replaceUsedStack` clears `mouseItem` as soon as the count reaches zero
   (`stack.filter (·.count > 0)`); the original keeps `(type, 0)` in `inventory[58]` / `Main.mouseItem`.
   First difference: `cursor_candle` tick 30. Keeping the emptied stack instead moves the difference to tick 40,
   where the original drops it for a reason not established here.
2. `OriginalMining.CopperPick.advance` writes `itemTimeMax` on a hit (`setTime 15`); the original's pick branch
   stores `itemTime` only. First difference: `y_pick_candle` tick 33, `(15, 15)` vs `(15, 0)`.
3. Hovering a placed candle sets `noThrow = 2` and the cursor item icon; right click toggles `frameX` 0 ↔ 18.
   The session has neither. First difference: `y_right_click` tick 8.
4. The mining path has no rule for tiles 49 / 372 / 646 (`OriginalMining.itemForGround` has no entry): the
   original breaks a candle with the third Copper Pickaxe hit and drops its item; removing the support drops it
   as well (`staysOnSupport`, `dropForTile` describe both rules).
