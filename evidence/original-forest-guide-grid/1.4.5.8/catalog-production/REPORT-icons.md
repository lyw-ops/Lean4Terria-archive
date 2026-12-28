# Item icons outside the generic path — Terraria 1.4.5.8 vs `OriginalItemIcon` + `GridLayout.itemIcon`

Interface for the desktop: [INTERFACE-icons.md](INTERFACE-icons.md). Catalogue round: [REPORT.md](REPORT.md).

## Result (`replay-icons.sh` → `results-icons.txt`)

```
DrawItemIcon draws: 12526 / 12526 identical (4806 under non-start globals), sprites 15610 / 15610
icon clocks (Disco, DiscoStyle, gFade, gFader, gFadeDir, miscCounter): 4001 / 4001 ticks identical
special-material grid frames: 350 / 792 identical, sprites 367680 / 367680
  frames whose only difference is Main.focusRecipe: 442
```

* **Every reachable item** (3,773: recipe create items, ingredients, group members) drawn by vanilla
  `ItemSlot.DrawItemIcon` in the start state, White and `DisabledSlotColor` — the generic path regressed in full.
* **Every non-generic item** — 180 reachable plus 87 no recipe reaches (267) — under four sets of the globals
  (`Main.DiscoR/G/B`, `gFade`, `essScale`, `LocalPlayer.miscCounter`, `GlobalTimeWrappedHourly`), contexts 41 / 7 / 43
  at the grid's scales, both slot colours. Among recipe items: 160 create items (162 recipes) and all 43 special
  ingredients — souls (`ItemIconPulse`: colour **and** icon scale follow `essScale`), fragments, Ectoplasm, pixie dust,
  crystal shards, Ichor / Cursed Flame, gFade items, Disco items (662, 663, 5444, 5450), 36 glow masks incl. the
  phase sabers (`GetPhaseColor`, two passes) and Trusty Pal glows (`hslToRgb` of `GlobalTimeWrappedHourly`), the
  Scrying Orb (5644 frame override), and two overlays the old generic path silently omitted: the `TrapSigned` wire
  (trapped chests …) and the `DrawUnsafeIndicator` mark (unsafe walls).
* **Clocks**: vanilla `Main.DoUpdate_AnimateDiscoRGB`, `DoUpdate_AnimateVisualPlayerAura` and
  `Player.UpdateMiscCounter` run 4,000 ticks in the host; `IconRuntime.updateTick` / `playerTick` match every value.
* **Grid frames** (`cases/specials/`): 18 blocks through the real `NewCraftingUI` — a special material put in the
  guide slot by a real click (souls ×6, fragments ×4, Ectoplasm, Pixie Dust, Crystal Shard, Cursed Flame, Ichor,
  Wire → trapped chests, two generic controls), three viewports, non-start globals: every sprite identical in the
  guide slot, the grid cells, the selected recipe's create and material slots.
  The 442 frame mismatches of this stand-alone replay are all `Main.focusRecipe` only: a gap of the replay, not of
  the production desktop (see below).

Regression of the drawing change (`work/gridlayout-regression.log`, the old `replay/GridLayout.lean` on the new
layout): grid round 1,123 / 1,123 frames (701,270 sprites, and its 1,680 generic `GetAlpha` / `GetColor` checks),
`holding-cases` 90 / 90, `shift-cases` 78 / 78, client-order re-capture 1,123 / 1,123. Catalogue replay
(`results.txt`): all identical. `OriginalDesktopGuideGrid` compiles against the changed layout (private build).

Negative controls (`mutants-icons.sh` → `negative-control-icons.txt`), each detected: no pulse scale, soul alpha 60,
gFade ignored, Disco channels swapped, Trusty Pal remap 0.25, phase lerp /299, Disco step 6, gFade turn at 151,
phase second pass dropped, wire offset downwards, unsafe inset 3, no 5644 override, 46's glow not excluded.

## Correction: the `focusRecipe` frames were a replay gap, not a desktop bug

Original record (kept, `results-icons.txt`): `special-material grid frames: 350 / 792 identical, sprites 367680 /
367680`, the other 442 frames differing only in `Main.focusRecipe` (from f44: vanilla 0, replay 1, after the guide
slot was emptied between two opens).

The earlier inference — that `OriginalDesktopGuideGrid.advance` would carry a stale focus into the Classic list —
was **wrong**. `replay/Specials.lean` calls `OriginalForestGuideCraftGridLayout.frame` alone and omits what the
window's caller does before every draw: vanilla `Recipe.UpdateRecipeList` (which refocuses `Main.focusRecipe` on the
new list). The production path does it: `Desktop.controlGuideGrid` runs `Craft.updateRecipeList` first, and
`advance` (`Lean4Terria/OriginalDesktopGuideGrid.lean` line 50) syncs `crafting.focusRecipe` into the grid before
the layout runs; the main session did not change the layout's `frame`.

Evidence (main session): `.lake/forest-desktop-integration/guide-grid/SpecialsCaller.lean` replays the same capture
keeping the caller's available table and focus across frames, calling the production `tryRefocusingRecipe`, then the
unchanged `Layout.frame` — no expected output is read as input. Result
(`.lake/forest-desktop-integration/guide-grid/specials-caller.log`): **792 / 792 frames identical, 367,680 / 367,680
sprites, 0 focus-only frames.** `replay/Specials.lean` stays as the drawing check (every sprite identical); its
`focusRecipe` comparisons are known to need the caller.

## What is where

* `Lean4Terria/OriginalItemIcon.lean` (new): `IconRuntime` and its clocks, `getAlpha` (all special types),
  `getColor`, `itemLight`, `phaseColor` / `multiLerp`, `trustyPalGlow` / `hslToRgb` / `hue2rgb`, FNA colour helpers.
* `OriginalForestGuideCraftGridLayout.lean`, drawing region only: `ItemVisual` fields (`glow`, `iconPulse`,
  `bossBag`, `trapSigned`, `unsafeIndicator`, `shoot`, `scryingOrb`), `Catalog.icons`, `itemIcon` (the
  `DrawItemIcon` sequence), its one call in `itemSlot`. The old generic `getAlpha` / `getColor` / `ItemVisual.check`
  stay for the old replay.
* `OriginalForestGuideCraftGridCatalog.lean`: `visualOf` (glow asset sizes, sets), `textureNames` (+ glow masks,
  `Images/Wires`, `Images/Extra_258`), `Built.tick` (+ icon clocks), `Built.drawTick`, `Built.withIcons`; Data:
  `ItemIconPulse`, `TrapSigned`, `DrawUnsafeIndicator` sets and the Scrying Orb's frame count.
* IL read: `il/Item.GetAlpha`, `ItemSlot.GetItemLight`, `ItemSlot.DrawItemIcon`, `DrawItem_GetColorAndScale`,
  `Item.GetPhaseColor(Direct)`, `ItemSlot.GetTrustyPalGlowColor`, `Main.hslToRgb` / `hue2rgb`, `Utils.MultiLerp` /
  `WrappedLerp` / `Remap` / `GetLerpValue` / `Frame`, `DrawAnimationVertical.GetFrame`,
  `DrawAnimationScryingOrb.GetFrame` / `Update`, `Main.DoUpdate_AnimateDiscoRGB` / `DoUpdate_AnimateVisualPlayerAura`,
  `Main.DoDraw` (essScale), `Player.UpdateMiscCounter`, FNA `Color` ctors / `Lerp`, `MathHelper.Lerp`.
* Probes: `probe/cp_icons.py` (+ `extra`), `probe/cp_specials.py`, `probe/cp_clocks.py`, converters
  `probe/cp_icons_tolean.py`, `probe/cp_grid_tolean.py` (the grid round's converter, tolerant of aliased textures);
  runners `capture-icons.sh`, `capture-specials.sh`; replays `replay/Icons.lean`, `replay/Specials.lean`.

## Boundaries

* 5644 while `anyoneToSpectate` (its frame follows `Main.rand`): `itemIcon` throws.
* `Main.DoDraw`'s `essScale` step: IL transcription; the host cannot run `DoDraw`, so only the icons' response to
  set `essScale` values is checked against vanilla.
* Contexts 13 / 31 / 37 (inventory notification, spectating, overdraw glow) are not grid contexts.

## Guards

Steam `Terraria.exe` / `TerrariaServer.exe` / `FNA.dll` hashes equal before and after every capture
(`work/icons-steam-sha-*`, `work/specials-steam-sha-*`, final check against `work/steam-sha-before.txt`); no file
under `~/Library/Application Support/Terraria` newer than the runs; private host binaries checked with
`private_binary.py`; transient worlds, saves and command files removed; the grid round's `gg_lang.json` intact.
