# Guide "Crafting", vanilla 1.4.5.8 (desktop, single player)

This covers what happens after the Guide's chat panel button **Crafting**:
* entering the crafting menu;
* placing a material into the Guide's slot and taking it back (left, right, Shift);
* the recipe list built from that material;
* recipe selection and the mouse wheel;
* leaving, with the material returned.

The real methods run through the private Mono host, on the guide-dialogue fixture: the complete seed-42 small world,
the Guide in slot 1, player 1, en-US. The Lean transcription is `Lean4Terria/OriginalForestGuideCrafting.lean`. It
reuses:
* `OriginalRecipeCatalog`: the 1.4.5.8 recipe table and `guideRecipes`;
* `OriginalCrafting.clickSlot`: `ItemSlot.LeftClick`'s swap and merge;
* `OriginalStorage.splitOne`: one right press;
* `OriginalItems.store`: `GetItem`;
* `OriginalForestGuideDialogue`: talk state and `updateClose`.

It holds the pure input, switching and slot state only; widgets and wiring are left to the root thread.
`OriginalForestGuideDialogue.lean` is unchanged (sha256 `ec973943…5cd2`, as delivered).

## Results

| check | result |
| --- | --- |
| `Item.material` of every item type 1 … 6195 (real `SetDefaults`) vs `materialTable` (`UpdateWhichItemsAreMaterials` from the catalog, plus the `SetDefaults` overrides) | **6195 / 6195** (1350 materials) |
| `ItemSlot.retainFavoriteOnMoveAt` (contexts 0, 1, 2, 5, 32) | identical |
| Crafting button (`NPCChatText_GuideReverseCrafting`), 3 times | **3 / 3** |
| material slot `ItemSlot.Handle(ref guideItem, 7)`: left / held / right / cooldown / Shift / non-material / full inventory | **17 / 17** |
| inventory slots with the menu open (Shift swap, non-material, favorited) | **6 / 6** |
| `Recipe.UpdateRecipeList`: every material in turn (chained, focus set to an arbitrary value before each), the refocus probes, the ordinary list without a guide item | **1379 / 1379** (whole `availableRecipe` table, `numAvailableRecipes`, `focusRecipe`) |
| recipe button clicks (`HoverOverCraftingItemButton`) | **5 / 5** |
| mouse wheel (`DoScrollingInInventory`), 8 deltas incl. ±clamp and a sub-notch 60 | **8 / 8** |
| leaving: `Player.Update` (inventory key, out of reach), draw (`stackSplit--`, `DrawInterface_26`), the `DrawInventory` guide-exit block, overflow | **24 / 24** |
| continuity between the three talks (Lean state never reloaded) | **2 / 2** |
| **total** | **1444 / 1444 snapshots** |
| negative controls | **12 / 12 detected** |
| full re-capture (`./capture.sh`) | `cases/crafting.txt` reproduced byte for byte |

Every snapshot compares:
* guide item, cursor item and all 58 inventory slots (type, stack, prefix; favorites for slots 10 … 14);
* `focusRecipe`, `numAvailableRecipes`, and `availableRecipe` (the listed entries, and that the rest of the
  3700-entry table is zero);
* `stackSplit`, the click lock (`_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe`);
* `InGuideCraftMenu`, `playerInventory`;
* `talkNPC`, the chat text's key;
* the world items, where they matter.

Rerun:
* `./replay.sh` builds privately and writes `results.txt`.
* `./replay.sh --mutant` writes `negative-control.txt`.
* `./capture.sh` re-captures and checks Steam and the saves.
* `./capture.sh --replay` regenerates the case file only.
* `./disasm.sh` writes `il.SHA256SUMS`.

## What vanilla does (and the Lean reproduces)

* **Button.**
  * `NPCChatPanel.DrawButtons` → `NPCInteraction.Interact` of `GuideReverseCrafting`. `Condition` is talk NPC type 22;
    the label is `Lang.inter[25]`.
  * That runs `Main.NPCChatText_GuideReverseCrafting`: `playerInventory = true`, `npcChatText = ""`, sound 12,
    `InGuideCraftMenu = true`.
  * Then, if `Player.Settings.CraftingGridControl == 0`, it calls `NewCraftingUI.Open(true, null)`.
  * Then `TryChangePipsPage(0)`.
  * The talk itself stays open (`talkNPC` 1).
* **Which window.** `CraftingGridControl` defaults to 0 (`Settings..cctor`), and your `config.json` has
  `"CraftingControlMode": 0`. So the desktop opens the **grid window** (`NewCraftingUI`); 1 is the Classic list.
* **Material slot (context 7).**
  * **Left click.** `PickItemMovementAction` accepts only a cursor item with `Item.material` (or an empty cursor).
    Then `MouseItemSwap` swaps the stacks and clears both favorites (context 7 does not retain them), and equal items
    merge up to the stack limit (gel 30 + 9990 → 9999, 21 stay on the cursor).
    * The Copper Pickaxe (3509) is refused. The Copper Shortsword (3507) **is** a material and goes in.
  * **Held button.** Without a fresh press (`mouseLeftRelease` false) nothing happens.
  * **Right click.** One item goes onto the cursor, `stackSplit = 30` from 0, sound 12. While `stackSplit > 1`
    nothing happens. A cursor that cannot stack takes nothing.
  * **Shift.** If `Player.ItemSpace` reports room, the material goes back by `GetItem(QuickTransferFromSlot)` (cursor
    override 7). With a full inventory there is no override, and the Shift-click is an ordinary click, which picks the
    stack up onto the cursor.
* **Inventory slots while the menu is open.** Shift on an unfavorited material swaps the whole stack with
  `guideItem` (`TransferToChest`, cursor override 9, sound 7). A non-material or a favorited item gets the ordinary
  left click instead (picked up, favorite kept).
* **`Item.material`.**
  * The base is `ItemID.Sets.IsAMaterial`, filled by `Recipe.UpdateWhichItemsAreMaterials`: every plain ingredient,
    plus every item of an accepted recipe group.
  * `SetDefaults` then forces `false` for the coins 71–74 and the mechanical boss summons 544, 556 and 557.
  * Two more `false` writes in `SetDefaults5` hit types that no recipe uses.
* **Recipe list.**
  * `UpdateRecipeList` remembers `availableRecipe[focusRecipe]`, then clears the whole table
    (`ClearAvailableRecipes`, all 3700 entries).
  * With a guide item it runs `CollectGuideRecipes`: every recipe in index order with an ingredient entry matching
    the item, stations and owned items ignored. Every material has at least one; the longest list, 349, is for the
    torch.
  * Then `TryRefocusingRecipe` puts the focus on the remembered recipe if it is still listed, and clamps it to
    `[0, num − 1]`.
  * Without a guide item it builds the ordinary list. Here that is `OriginalRecipeCatalog.available`, with no
    stations nearby.
* **Selection (Classic list).** `HoverOverCraftingItemButton(i)`:
  * A press on a recipe sets `focusRecipe = i`, `stackSplit = 15`, the click lock, and sound 12.
  * Releasing clears the lock.
  * A press on the focused recipe crafts **only without a guide item**. With one it just refocuses.
* **Wheel (Classic list).** `Player.Update` → `DoScrollingInInventory` → `CraftingUI.ScrollCraftingList`:
  `focusRecipe += ScrollWheelDelta / 120` (integer division; 60 does nothing), clamped. In the grid window
  (`NewCraftingUI.Visible`) the wheel scrolls the grid view and leaves `focusRecipe` alone.
* **Leaving by the inventory key.**
  1. In the update phase, `ToggleInv` sees `talkNPC >= 0`: it closes the chat (`talkNPC -1`, text `""`, sound 11)
     and sets `playerInventory = false`. In the same update, `dropItemCheck` still sees `InGuideCraftMenu` and keeps
     the material.
  2. In that frame's draw, `DrawInterface_26_InterfaceLogic3` clears `InGuideCraftMenu`.
  3. In the next update, `dropItemCheck` returns the material: `GetOrDropItem`, i.e. `GetItem(ReturnItemFromSlot)`
     (wood 20 merged into the wood stack, 50 → 70).
  4. With no room, the rest becomes a world item (gel × 7). `Effects.overflow` hands it to
     `OriginalItemThrow.newItem`.
* **Leaving by walking away.** `Player.Update` closes the talk (`OriginalForestGuideDialogue.updateClose`), but the
  material stays: the menu flag is still set and the inventory is still open. It comes back only through
  `Main.DrawInventory`'s guide block (IL_1d7a … IL_1dd5): with a chest, a shop, `talkNPC == -1` or the reforge menu,
  that block runs `InGuideCraftMenu = false`, `NewCraftingUI.Close(true, true)` and `dropItemCheck()` in the draw
  itself.

## Negative controls (`negative-control.txt`)

| control | result |
| --- | --- |
| no `TryRefocusingRecipe` (focus kept, only clamped) | 1404 / 1444 |
| wheel the other way | 1435 / 1444 |
| context 7 accepts any cursor item | 13 / 1444 |
| the material returned while the menu flag is still set | 1430 / 1444 |
| module: no `SetDefaults` material overrides | material table 6188 / 6195 |
| module: right click ignores the split cooldown | 1426 / 1444 |
| module: Shift swaps favorited stacks too | 25 / 1444 |
| module: `ItemSpace` always has room | 1424 / 1444 |
| module: refocus without the upper clamp | 102 / 1444 |
| module: closing the inventory keeps `InGuideCraftMenu` | 1432 / 1444 |
| module: `DrawInventory` ignores `talkNPC == -1` | 1441 / 1444 |
| module: a click on the focused recipe crafts even with a guide item | 1443 / 1444 |

## What the host ran, and what is IL only

* **Server build.** The host is the dedicated-server build, which **cannot construct `NewCraftingUI`**: its
  `UIPanel`s request textures from `Main.Assets`, which is null there. The earlier storage-rename work hit the same
  limit.
  * The capture therefore sets `CraftingGridControl = 1`, and `NPCChatText_GuideReverseCrafting` runs to its end.
  * Everything compared above is the real `Main` / `Recipe` / `ItemSlot` / `Player` code. Both settings run it; the
    only difference is where `NewCraftingUI.Visible` is read.
* **IL transcription only (not compared with the original):**
  * `Grid` (the grid window's `_recipes`, lookup, selection, reset-on-new-guide-`Item`);
  * `gridOpen`, `gridClose`, `gridUpdateContents`, `gridHandleCraftSlot`;
  * the grid branches of `craftingButton`, `toggleInventory` and `scroll`.
* **`DrawInventory` cannot be drawn on the host.** Its guide-exit block is run as its three statements (the flag
  write, then the real `NewCraftingUI.Close` and `player.dropItemCheck`). The flag write is from the IL.
* **Host start-up additions** (client start-up steps the server build skips): `MapHelper.Initialize` (recipe station
  names), `Lighting.Initialize` (held-item light in `ItemCheck`), and `UILinksInitializer.Load` (only for the failed
  `NewCraftingUI` attempt).
* **Desktop vs server assemblies.** `il-desktop/` and `il-server/` differ only in method headers and generic
  method-spec / typespec tokens.

## Boundaries

* **Not transcribed:**
  * Ctrl (quick trash / sell from the material slot);
  * the favorite and chat-share keys;
  * gamepad;
  * the inventory's right click and other contexts;
  * crafting itself (reported in `Effects.craft`; `OriginalCrafting` owns it);
  * the void vault in `ItemSpace`;
  * search text and station filters in the grid window (`fits` is a parameter);
  * the hold-to-repeat `stackDelay` acceleration (`stackDelay` is state, 7 unless the caller accelerates it).
* **Ordinary list (no guide item).** It comes from `OriginalRecipeCatalog.available`. The fixture has no stations or
  chests nearby, so the empty `Env` / `Storage` match; anywhere else the caller passes its own.
* **Picked up again.** Part b's overflow gel would be picked up again by the next `Player.Update`. Picking up is
  `OriginalItems.grab`'s job; part c clears the world items first (`clearitems`).
* **Item identity.** The grid window resets its list when `Main.guideItem` becomes a different `Item` object.
  `guideToken` models that identity; only the grid code reads it.
* **Sounds.** The values are from the IL; the host has no audio.

## Binaries and saves

The private host binaries carry the following edits:

* `probe/host/…/TerrariaServer.exe` is a private copy, with `Main.LoadNPC` stubbed (sha256 `4a180ed5…0048`).
* `Probe.exe` is rebuilt with **new op 86 `SF2ARR`**: a static field into an array element. This is what
  `ItemSlot.Handle(ref guideItem, …)` does with `singleSlotArray`.

Before any of these files are written, `probe/tools/private_binary.py` checks three things:
1. the target is not a symbolic link and has no linked parent inside the probe;
2. its resolved path lies inside `probe/`;
3. the installed `Terraria.exe` / `TerrariaServer.exe` still hash to vanilla (`d52c7ea7…03e0` / `513d8295…1eaa`, the
   values recorded independently in `original-forest-spawn` and `original-item-throw`).

`patch_loadnpc.py` additionally refuses an unpatched target that is not the vanilla file, and `build_host.py` guards
its output path. A test of the guard on `FNA.dll` (a link into Steam) was refused.

Each run then leaves the following:
* The world and the `*.save` folders the host writes are private copies inside `probe/`, removed after each run.
* `probe/work/real-saves-check.txt`: 0 files changed under `~/Library/Application Support/Terraria`, and the Steam
  hashes unchanged after the capture.

## Files

* `capture.sh`, `replay.sh`, `build.sh` (privately builds the dialogue and crafting modules), `disasm.sh`
  (+ `il.SHA256SUMS`), `SHA256SUMS`.
* `results.txt`, `negative-control.txt` (+ `mutant/<name>/mutation.diff`).
* `cases/crafting.txt` (`probe/gc_tolean.py`), `replay/GuideCrafting.lean`.
* `probe/`:
  * `gc_capture.py` (the step script), `gclib.py`, `gc_summary.py` (a readable digest of a capture);
  * `tools/private_binary.py`, `tools/patch_loadnpc.py`, `tools/build_host.py` (op 86), `tools/extract_lang.py`;
  * `il-desktop/`, `il-server/`;
  * `work/gc.json` (the raw capture), `work/private-binaries.txt`, `work/real-saves-check.txt`.
