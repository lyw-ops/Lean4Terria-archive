# Inventory / hotbar / cursor item drawing — Terraria 1.4.5.8 `ItemSlot.Draw` vs `OriginalInventoryItemDrawing`

The gap seen in the app: inventory and hotbar slots fit the whole `Item_N` texture into the slot, so an animated
strip (Soul of Light 520: a column of pink frames), a coin's 8-frame `Coin_N` strip and every special colour
(alpha, glow masks, Disco, pulse) are drawn wrong. This round transcribes what `ItemSlot.Draw` draws for the item
(everything after the slot background) for the contexts the inventory screen uses.

## Result (`replay.sh` → `results.txt`)

```
ammo: 4 / 4 ItemSlot.Draw calls identical
coins: 400 / 400 ItemSlot.Draw calls identical
cursor: 28 / 28 ItemSlot.Draw calls identical
hotbar: 40 / 40 ItemSlot.Draw calls identical
inventory: 96 / 96 ItemSlot.Draw calls identical
slot item sprites: 3926 / 3926 identical (all 16 SpriteInfo fields, in order)
TOTAL identical (568 / 568 calls)
```

Vanilla calls (`probe/inv_capture.py capture`, the grid round's private Mono host with client assets):

* **inventory, context 0** — 24 slots × 2 icon-globals states × scales 0.85 / 0.6: Soul of Light / Fright / Flight,
  fragments, Ectoplasm, Gel (colour overlay), trapped chest (wire mark), unsafe wall, Disco brick, gFade item, glow
  masks incl. 3858 / 5146 / phase blade / Trusty Pal, Scrying Orb, coins in normal slots, favourites, stacks, the
  hotbar numbers 1 … 0 (the selected slot white, an empty slot too);
* **hotbar, context 13** — 10 slots with per-slot `hotbarScale` and its light colour, 2 states × potion delays 0 and
  1200 / 3600: bow (arrow count), fishing pole (bait count), tile wand, wrench (wire count), healing / mana potions
  (cooldown marks), DD2 sentry (medal count), soul, coins, an empty slot;
* **coin slots, context 1** — 100 frames with `CoinSlot.UpdateSlotAnims` per frame and stacks changed / removed /
  replaced on 6 frames: spin frames 0 … 6, 16 jump heights, fading coins, bouncing stack numbers;
* **ammo, context 2** and **cursor item, context 21** (`DrawInterface_38_MouseCarriedObject`: ref overload,
  `inventoryScale = cursorScale` 1.1 / 0.9, `DoGlowingMouseItemDraw`).

Negative controls (`mutants.sh` → `negative-control.txt`), each detected: coin drawn as the whole strip, hotbar light
colour ignored, coin spin frame not halved, jump hold 11, no coin fade-out, stack number 1 px off, ammo counted by
type, cooldown only when delayed, selected number opaque, a number on empty hotbar slots.

Regression (`work/gridlayout-regression.log`, `../results*.txt`): the layout's `itemIcon` now wraps the new
`itemIconScaled` — grid round 1,123 frames, holding 90, shift 78, client-order 1,123, icons 12,526 draws, catalogue and
clocks all identical; `OriginalDesktopGuideGrid` compiles.

## Interface (`Lean4Terria/OriginalInventoryItemDrawing.lean`, pure)

```lean
structure SlotItem where type stack : Nat
structure PlayerView where                     -- what context 13 reads of the local player
  inventory : Array (Option SlotItem)         -- player.inventory[0 … 57]
  selectedItem : Nat
  potionDelay potionDelayTime manaPotionDelay : Int
  paintStack : Option Nat                      -- Player.FindPaintOrCoating()?.stack (paint tools)
  flexibleWandCount : Option Nat               -- TryGetFlexibleWandAvailableUsageCount: some n when true
structure SlotDraw where
  context slot : Nat                           -- 0, 1, 2, 3, 4, 13, 21
  x y scale : Float32                          -- ItemSlot.Draw position (slot top-left, UI space), Main.inventoryScale
  light : Color := transparent                 -- lightColor; transparent = White
  item : Option SlotItem
  player : PlayerView := {}
  mouseGlow : Float32 := 0                     -- CraftingEffects.GetGlow (cursor; > 0 is a boundary)
structure CoinSlots                            -- CoinSlot.InventoryEntries / ChestEntries
def CoinSlots.updateAnims : CoinSlots → CoinSlots                       -- CoinSlot.UpdateSlotAnims
def hotbarLight (hotbarScale : Float32) : Color                         -- GUIHotbarDrawInner's light colour
def slotItemSprites (cat : Catalog) (defs : Defs) (visual : Nat → Except String ItemVisual)
    (coins : CoinSlots) (d : SlotDraw) : Except String (Array Sprite × CoinSlots)
-- helpers for items beyond the recipe catalogue
def inventoryTextures : Array String                                    -- Inventory_Back, CoolDown, Coin_0 … 3
def itemTextures (defs : Defs) (t : Nat) : Except String (Array String) -- item texture (+ glow mask)
def addSizes (sizes) (textureSize : String → IO (Nat × Nat)) (names : Array String) : IO (HashMap …)
def withSizes (b : Built) (sizes) : Catalog
def visualFor (b : Built) (sizes) (t : Nat) : Except String ItemVisual  -- current animation frame from b.clock
```

Layout extension (drawing region only, compatible): `itemIconScaled` (sprites and `DrawItemIcon`'s returned scale);
`itemIcon` is unchanged for callers.

## Minimal wiring (main session)

```lean
-- once: sizes for the inventory art and every item type (or lazily, per newly seen type)
sizes ← addSizes {} textureSize inventoryTextures
sizes ← addSizes sizes textureSize ((all item types).flatMap (itemTextures built.defs · |>.toOption.getD #[]))
-- once per drawn frame, before the slots (Main.DrawInterface → CoinSlot.UpdateSlotAnims):
coins := coins.updateAnims
-- per slot, after drawing the slot background as now, instead of drawItemSprite / drawStack:
let (sprites, coins') ← IO.ofExcept ((slotItemSprites (withSizes built sizes) built.defs (visualFor built sizes) coins
    { context := 0, slot, x, y, scale := slotSize / 52, item, player }).mapError IO.userError)
OriginalDesktopDialogue.drawSprites sprites uiScale
```

* `scale`: the slot's draw size ÷ 52 (the `Inventory_Back` size), i.e. vanilla's `Main.inventoryScale`; `x, y`: the
  slot's top-left. Use context 0 for backpack slots 0 … 49, 1 for 50 … 53, 2 for 54 … 57, 13 with
  `light := hotbarLight hotbarScale[i]` for the closed hotbar, 21 at the mouse for the held item (no background),
  3 / 4 for chest / bank slots (their own coin entries).
* Keep one `CoinSlots` for the session (vanilla's are static).
* The stack number and the hotbar numbers are part of the output: drop the desktop's own `text` labels for those
  slots (context 0 draws "1 … 0" for slots 0 … 9; context 13 draws its number only for a non-empty slot).

## Not covered

The cursor item's crafting glow shader (`GetGlow > 0`), the overlays of 5324 / 5329 / 5330 / 6168 / 6169 / 6193 /
6194, loadout-sharing contexts and other contexts (equipment, dyes, shops, trash), `_nextTickDrawAvailable`
(delayed redraw after a transfer), the Scrying Orb while spectating — each an explicit `Except` error naming it. The
slot background stays the desktop's.

## How it was run, guards

`probe/inv_capture.py data` (per-item `potion`, `DD2Summon`, flexible wands, `CommonCoin`, the coin key tables —
recorded in the module with their source) and `capture` (above), through the grid round's private host (Steam
`Terraria.exe` / `TerrariaServer.exe` / `FNA.dll` hashes unchanged; `private_binary.py check` before each run; no file
under `~/Library/Application Support/Terraria` newer than this round; transient host files removed). IL read: `il/`.
