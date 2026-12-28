# Guide crafting grid (default `CraftingGridControl = 0`) — Terraria 1.4.5.8 vs `Lean4Terria.OriginalForestGuideCraftGridLayout`

## Result

`TOTAL 1123 / 1123 frames identical`, `701270 / 701270` sprites identical (all 16 `SpriteInfo` fields, in draw order),
0 boundary frames (`results.txt`). 23 / 23 negative controls report differences (`negative-control.txt`).
`Item.GetAlpha` / `GetColor` generic path: 1680 / 1680 identical (every drawable item × White / `DisabledSlotColor`).

| Viewport | Backbuffer | UI scale | UI screen | Window (state) | Grid list | Scissor (backbuffer px) |
|---|---|---|---|---|---|---|
| v1 | 1120 × 704 | 1.0 | 1120 × 704 | 20, 312, 490 × 354 | 32, 499, 450 × 155 | 32, 499, 450 × 155 |
| v2 | 1920 × 1080 | 1.0 | 1920 × 1080 | 20, 312, 490 × 730 | 32, 499, 450 × 531 | 32, 499, 450 × 531 |
| v3 | 1920 × 1080 | 1.25 | 1536 × 864 | 20, 312, 490 × 514 | 32, 499, 450 × 315 | 40, 623, 562 × 393 |

(`geometry.txt`: every element rectangle. Window = `Left 20, Top 312, Width 490, Height −350 + 100 %` of the UI screen;
panel 38 below it; title 31,360; search box 107,358 395 × 24; filter tabs 45,316, 11 × 40 × 40; grid container the
panel's bottom −130; recipe cells 44 × 44, 10 per row from x 37, scrolled by the list.)

Per frame kind, every one identical: empty window and hovers (guide slot inside / edges / just outside, search box,
cancel, filter tabs, grid toggle, empty grid, panel), a tab clicked inside the 200 ms lockout (ignored), Wood put in the
guide slot by a real click (mouse item → `ItemSlot.Handle`), the full hover sweep over every visible cell and its
edges, recipe clicks (press / release) and the selected recipe's create slot, Craft arrow, scaled material slots and
"Required objects: …" line, the wheel down to the end and back (clamped at 461 / 85 / 301), clicks while scrolled,
two filter tabs on and off (83 and 28 of 135 Wood recipes), Iron Bar (185 recipes, Anvil / Mythril Anvil …), Gel (a
coloured, translucent item: the `Item.color` overlay draw), the guide slot emptied — in each of the three viewports.

Keyboard and mouse interactions (real input: `Main.keyInt` / `keyString` / `keyCount` as FNA's text-input handler fills
them, FNA's `Keyboard` key list for held keys, `Main.mouseLeft` / `mouseLeftRelease`), each in all three viewports,
every frame identical and the state checked after it (`IsWritingText`, `_searchString`, `_isDragging`, `Visible`,
`_selectedRecipeIndex`, `focusRecipe`, `craftingHide`, `_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe`):

| Interaction | Frames | What vanilla does (and the module reproduces) |
|---|---|---|
| Search box: click (search panel / search button) | 24 | `Click_SearchArea` on release toggles writing; border `OurFavoriteColor`; the `|` ticker 21 of every 40 frames after the text |
| Typing | 30 + 174 writing | `GetInputText` appends the frame's events; `SetContents` → `ResetRecipes` mid-draw: that frame the list is empty and the grid still draws its old entries, the next frame filters (`wO` 44, `wOo` 41, `w` 106, `wd` 0, `wo` + tab 30 of 135 Wood recipes; `OrdinalIgnoreCase` over the tooltip lines) |
| Back held | 81 | deletes on the press, again after 15 frames, then every `Math.Round(rate)` frames (rate 7 − 0.05 a frame) |
| Enter / Escape / press elsewhere | 3 / 3 / 6 | end the writing (`UIWrappedSearchBar.Update` for the press outside the search button and panel, which also ends it before a tab click) |
| Long text | 9 + 12 | `TrimDisplayIfOverElementDimensions` drops characters until the box fits (36 of 52 shown), `UITextBox` keeps at most 50 (60 dots typed); the search uses the whole typed text |
| Cancel (idle / while writing) | 24 + 12 | `SetContents(null, true)`: the hint again, no search; while writing the next frame turns null into "" and resets once more |
| Scrollbar | 30 + 9 | press on the handle drags (`_dragYOffset`; the view follows in `UIScrollbar.DrawSelf`, after the list drew — one frame behind; handle drawn opaque while dragging), release ends it; a press on the track jumps (v1: to 461) |
| Re-click the selected recipe | 12 | grid cell and create slot: `HoverOverCraftingItemButton(focusRecipe)` — `craftingHide`, the hovered create item, with Wood in the guide slot a click only sets `stackSplit = 15` and the suppression flag (cleared again on the next frame with no button down) |
| Grid toggle | 3 + 6 + 9 | the click closes the window (`Close`: selection dropped, writing ended, `mouseLeftRelease = false`); closed frames draw nothing; reopening the kept window (`ToggleInInventory`) keeps scroll, search box and grid, re-runs `OnActivate` |

## Module: `Lean4Terria/OriginalForestGuideCraftGridLayout.lean` (pure)

`State.openWindow cat input` (what `NewCraftingUI.Open` / `SetState` / `OnActivate` leave) and
`frame cat state input → (state, Output)`: `NewCraftingUI.UpdateUI` then `DrawUI`, as the client runs one frame.

* Layout: the element tree of `BuildInfinitesMenuContents` with each element's `StyleDimension`s, padding and
  alignment, recalculated exactly when vanilla recalculates (`SetState`; `UpdateCraftAreaSize`'s −130; `UpdateText`
  → title and search width; `UIList.DrawSelf` every draw with the inner list at `−scroll`; the item grid's
  `MinHeight` lagging one recalculation via `UpdateSize`), Float32 as the IL computes.
* Input: `UserInterface.Update` — `GetElementAt` (last child first; `UIInnerList` contains every point; ignored
  icons), hover bubbling, the 200 ms click lockout from `ResetState`, `HandleClick` (down / release, the click on the
  element pressed), the wheel bubbling to `UIList` (`ViewPosition −= delta`, clamped by `SetView`); filter tabs
  (`singleFilterButtonClick`: one tab at a time, then `ResetRecipes`), recipe cells and the create slot
  (`HandleCraftSlot`: a click on a not-selected recipe selects it, `focusRecipe`), the guide slot (reports that
  `ItemSlot.Handle` runs: the swap is the existing crafting logic's); the search box (`Click_SearchArea`, the cancel
  button, the click-away in `UIWrappedSearchBar.Update`, `Main.GetInputText` with Back's repeat, Enter / Escape,
  `SetContents` with `TrimDisplayIfOverElementDimensions` and the 50-character cap, `SetSearchFilter` + `ResetRecipes`,
  the search filter `ItemFilters.BySearch`); the scrollbar (`LeftMouseDown` drag / jump, `LeftMouseUp`, the drag in
  `DrawSelf`); the selected recipe clicked again (`HoverOverCraftingItemButton`); the grid toggle (`Close`) and
  reopening the kept window.
* Recipe list: `UpdateContents` / `ResetRecipes` — entries kept in first-seen order while the guide item object stays
  the same (unavailable ones stay, greyed with `DisabledSlotColor`), the filter applied when an entry is added, the
  selection dropped when its entry is gone.
* Draw: every sprite of the window in vanilla order — 9-slice panels, the title and the "Name:" hint (shadowed text),
  search button / cancel (hover alpha), the separator, the visible cells only (`GetGridParameters` culling), each cell's
  back, selection highlight, icon (fit to 32 px, `GetAlpha`, `Item.color` overlay, `DrawAnimationVertical` frame) and
  stack number, the scrollbar (hidden when it cannot scroll; handle hover), the 11 tabs (active × hover frames, icon
  alpha), the guide slot (empty hint icon), the guide line, the shown recipe's slots and requirement text, the grid
  toggle and its gradient bar.
* Output: `sprites` (the `OriginalForestChatLayout.Sprite` record, UI space — the desktop's XNB draw layer already takes
  it, multiplied by the UI scale), `clip` + `clipRange` (the grid's scissor and which sprites it covers), `cells` and
  `areas` (click areas), `mouseInterface`, `hoverItem`, `guideSlotHandle`, `recipeClicked`, `preventCrafting`,
  `craftingHide`, `gridClosed`; the `State` carries the search box (`writing`, `searchString`, the shown text), the
  scrollbar (`dragging`, `viewPosition`) and `visible`.

Root-thread wiring: keep one `State` for the whole session — vanilla creates `NewCraftingUI` once and every later
`Open` reuses it (`openWindow … (prev := some st)` after the first; the replay does the same across its three
viewports, and the input ticker's phase carries over between opens);
each frame pass the backbuffer size, `Main.UIScale`, the UI mouse, left button and its release flag, the UI wheel delta,
`Main.guideItem` before and after the slot's exchange plus an id that changes whenever the guide item object is
replaced, `Main.availableRecipe` from the existing recipe logic, the frame's text events (character code and text
from the window's text input; 13 Enter, 27 Escape) and the held keys (Back = 8); when `Output.gridClosed`, show the
classic crafting list and keep the `State` (its own toggle reopens with `openWindow … (prev := some st)`); when
`recipeClicked`, set `Main.stackSplit = 15` and the craft suppression (`preventCrafting`); the catalogue comes from the existing recipe and
item tables, the XNB texture sizes, `OriginalResidentText` (`LegacyInterface.25 / .24 / .21`, `UI.PlayerNameSlot`,
`GetRecipeRequirementsText`'s strings) and the runtime `Mouse_Text` / `Item_Stack` fonts. Draw `Output.sprites` in order
with the scissor `clip` around `clipRange`.

## Boundaries (`Except String`, explicit)

Item icons outside the generic path (`Item.GetAlpha` special types incl. 520–522, 547–549 and boss bags, `GetItemLight`
specials 662 / 663 / 5128 / 5444 / 5450 / 5643, glow masks, 5644's frame override, animations other than
`DrawAnimationVertical`); the left button on the selected recipe while the guide slot is empty (it crafts:
`CraftingRequests.CraftItem`); Escape / Shift / Ctrl / Alt held while writing (paste, copy, cut, undo; the non-Windows
Escape key path); Back on a text containing `[` (chat tags deleted whole); IME composition; text outside the BMP; a
non-ASCII search text and tooltip lines with U+0131 / U+017F (`OrdinalIgnoreCase` beyond ASCII); the search box's
right-click and the virtual keyboard; the grid toggle's right-click (`CraftingGridControl`); a toggle in the update
pass and text typed in the same frame are not covered by the capture (the module drops the frame's events, as
`Main.clrInput` does); a non-air mouse item over recipe slots; gamepad; Journey mode's
shifted toggle; a `RecipeFilter` (not used by the Guide); right-click; unloaded item textures (vanilla stops drawing
the grid at the first one and loads it — here everything counts as loaded); `Main.inventoryBack` other than its default.
Theme colours (`Utils.ShiftBlueToCyanTheme` of constant inputs) are vanilla's computed values, verified on every frame,
not a transcription of the HSL code. Filter verdicts (`ItemFilters.*.FitsFilter`), requirement texts and the create
items' tooltip lines (`Recipe.searchLines`, from `Main.MouseText_DrawItemTooltip_GetLinesInfo`, what `BySearch`
searches) are catalogue inputs, not transcribed. Sounds are not outputs.

## How it was run

* `capture.sh`: guards (`probe/tools/private_binary.py`; Steam `Terraria.exe` d52c7ea7…03e0, `TerrariaServer.exe`
  513d8295…1eaa and `FNA.dll` 46d201f5…3171 unchanged before and after; every written binary a regular, singly linked
  file inside `probe/`, no shared inode with Steam), private copies: `TerrariaServer.exe` (`Main.LoadNPC` stub),
  `FNA.dll` (`tools/patch_fna.py`: `SpriteBatch.End` keeps the queued sprites, `PushSprite` queues Deferred sprites as
  `SpriteInfo`, the scissor setter stays managed — three call sites, nothing else), `Probe.exe`. Real save directory: 0
  files newer than the capture (`probe/work/real-saves-check.txt`). No window, no GPU.
* Host state (`probe/gglib.py`): `Main.Assets` holds a loaded stand-in for all 15123 Texture2D XNBs (sizes from the
  headers, `gg_sizes.py`) and the five fonts; then the real `AssetInitializer.LoadFonts` / `LoadTextures`
  (`Main._achievementAdvisor` created as the client does), `MapHelper.Initialize` (→ `Lang.BuildMapAtlas`, the station
  names), client mode (`Main.dedServ = false`), a stand-in GraphicsDevice, `Main.UIScale` via its real setter, a
  1/60 s `GameTime` per frame, `Main.inventoryScale = 0.85` when `DrawUI` runs (what `DrawInventory` leaves).
* `probe/gg_script.py` (the 1123-frame script), `gg_capture.py` (frames), `gg_data.py` (recipes, items, language,
  animations, vanilla `GetAlpha` / `GetColor`), `gg_tolean.py` → `cases/grid.txt`, `cases/fonts/*.txt`.
* `replay.sh` builds the module privately (`build.sh`, shared oleans only read) and runs `replay/GridLayout.lean`;
  `replay.sh --mutant` builds 23 mutated module copies (`mutant/*/mutation.diff`): cell pitch 45, no row culling,
  wheel sign, highlight after the click, guide slot ignoring the grid's scale, no click lockout, craft area 77, white
  hint, stack offset 27, tabs not clamped to 40 px; ticker period 30, Back repeat after 14, trimming 20 px late, a
  60-character cap, a case-sensitive search, no mid-draw reset, the border not highlighted, no click-away, dragging
  without the grab offset, the handle dimmed while dragging, no `craftingHide`, the selection kept on close, a fresh
  window on reopen.
* `disasm.sh` re-dumps the 178 methods read (`probe/il-desktop`, `il-fna`, `il-relogic`; `il.SHA256SUMS`).
* `cases/grid.txt` holds vanilla strings and draw data captured from the local install, for the replay only; the module
  carries none.
