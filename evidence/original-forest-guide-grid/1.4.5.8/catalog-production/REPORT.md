# Production catalogue of the Guide crafting grid — Terraria 1.4.5.8 vs `Lean4Terria.OriginalForestGuideCraftGridCatalog`

Interface and wiring: [INTERFACE.md](INTERFACE.md).

## Result

`replay.sh` (`results.txt`), vanilla 1.4.5.8 dump in the client start-up order, language from the installed
`Terraria.exe`:

```
language: 20279 texts, vanilla 1.4.5.8 en-US files: true
Item.Name: 6195 / 6195 identical
item tabs (11 FitsFilter): 6195 / 6195 identical
item BySearch lines: 6195 / 6195 identical
  (22041 vanilla lines)
recipe create type / stack: 3603 / 3603 identical
GetRecipeRequirementsText (corruption, crimson): 7206 / 7206 identical
recipe tabs: 3603 / 3603 identical
recipe BySearch lines: 3603 / 3603 identical
textureNames: 3729 (0 absent from the install [])
Defs.itemTexture vs TextureAssets.Item[t] after LoadTextures (aliases and sources): 132 / 132 identical
  items drawn through ItemID.Sets.TextureCopyLoad: 65 [3665, 3666, 3667, 3668, 3669, 3670, 3671, 3672]
build: 3603 recipes, 3773 item visuals, 101 animated, title "Crafting", hint "Name:"
catalogue recipes vs vanilla (requirements, tabs, lines, materials): 3603 / 3603 identical
catalogue item visuals vs grid capture records: 425 / 425 identical
catalogue recipes vs grid capture records: 312 / 312 identical
catalogue UI strings / textures vs grid capture: 448 / 448 identical
Built.tick frames vs DoUpdate_AnimateItemIcons (240 ticks): 24582 / 24582 identical
grid frames with the production catalogue: 1123 / 1123 identical, sprites 701262 / 701262
TOTAL identical
```

* every item type 1 … 6195 (22,041 vanilla search lines) and every recipe 0 … 3602 — no item or recipe skipped,
  no boundary hit with the default `Env` (fresh Classic player, corruption and crimson world for the requirement
  line);
* `Defs.itemTexture` against `TextureAssets.Item[t]`'s content path after the real `LoadTextures` for the 67
  `TextureCopyLoad` ids and their sources; `textureNames` (3,729) all present in the install;
* `Built.tick` against 240 vanilla `Main.DoUpdate_AnimateItemIcons` ticks of the 101 registered
  `DrawAnimationVertical`s (incl. slot 4010 of a removed item); the 102nd, the Scrying Orb's
  `DrawAnimationScryingOrb`, is not transcribed (its icon is a layout boundary) and is only skipped;
* the grid round's 1,123-frame script re-captured in the client order (`cases/grid/`, 701,262 sprites) run with the
  production catalogue instead of the fixture's records: every sprite identical.

The dump cannot see `numLines`: it counts the non-null entries of a fresh `BySearch._toolTipLines`. Only Ocram's
Razor (5334, outside a Mechdusa world) writes past the final count (IL_0e00 … IL_0e2a write `""` at the old last
index, then shorten `numLines`); the replay drops that one entry (`searched`).

GridLayout regression with the new `ItemVisual.texture` field (`work/gridlayout-regression.log`, the old
`replay/GridLayout.lean` against the private build): grid round `cases/grid.txt` 1,123 / 1,123 frames, 701,270
sprites; main session `holding-cases` 90 / 90 (41,158 sprites); `shift-cases` 78 / 78 (29,620); the client-order
re-capture 1,123 / 1,123 (701,262). `BridgeReplay.lean` (imports `OriginalDesktopGuideGrid`) is the main session's.

Negative controls (`mutants.sh` → `negative-control.txt`, `mutant/*/mutation.diff`), each detected:

```
missing-tooltip-key-shown: 22 difference reports, TOTAL DIFFERENCES
no-texture-copy-load: 4 difference reports, replay stopped at build (Images/Item_3665 has no XNB: the production failure)
altar-ignores-crimson: 4 difference reports, TOTAL DIFFERENCES
no-setdefaults-redirect: 12 difference reports, TOTAL DIFFERENCES
animation-no-pingpong: 4 difference reports, TOTAL DIFFERENCES
knockback-tier-shift: 13 difference reports, TOTAL DIFFERENCES
```

## Not covered / boundaries

* Player- and world-dependent lines are inputs (`Env`): only the defaults were compared with vanilla. Damage,
  crit and knockback lines follow the IL for other values (`damageMultiplier`, `visualCrit`, the knockback tiers),
  checked by the negative control on the tiers only.
* `searchLines` throws for `prefix > 0`, `favorited`, `buyOnce`, `wornArmor`, `tooltipContext ≥ 0`, Journey
  (`Env.journey`); none occurs for a recipe's create item (all 3,603 have `prefix 0`, `tooltipContext −1`).
* Item icons outside the layout's generic path stay a boundary of `OriginalForestGuideCraftGridLayout`
  (`ItemVisual.special` / its type lists): among the reachable items 83 create items (85 recipes) and 43 ingredients
  — `Item.GetAlpha` special types (souls, fragments, …), glow masks (36), `GetItemLight` Disco colours (662, 663,
  5444, 5450), the Scrying Orb animation. Those need `Main.DiscoR/G/B`, `mouseTextColor` and glow-mask textures:
  the next piece.

## What is where

* `Lean4Terria/OriginalForestGuideCraftGridCatalog.lean` — the rules (IL read: `il/`), `build` / `load` /
  `Built.tick` / `Built.withEnv`.
* `Lean4Terria/OriginalForestGuideCraftGridCatalog/Data.lean` — generated by `probe/gen_data.py`: for every item type
  1 … 6195 the `SetDefaults` fields the rules read (sparse: only non-default values), the language **keys** of
  `Lang._itemNameCache` / `_itemTooltipCache`, `Main.itemAnimations`, `ArmorSetBonuses.SetsContaining[t][0]`, 18
  bool sets (`Main.projHook`, `lightPet`, `vanityPet`, `tileFrameImportant`, `ProjectileID.Sets.IsAWhip`,
  `BuffID.Sets.IsWellFed`, `MountID.Sets.Cart`, `ItemID.Sets.PlaceTileOnAltUse` / `IsWireableStatue` /
  `UsesCursedByPlanteraTooltip` / `RapidAttackBonusDamage` / `BossBag` / `IsRangedSpecialistWeapon`,
  `AmmoID.Sets.IsArrow` / `IsBullet` / `IsSpecialist`, `TileID.Sets.Wiring.IsATrigger` / `IsAMechanism`) and the 36
  map-legend keys of the crafting stations; `ItemID.Sets.TextureCopyLoad` (`C`, 67 ids), the `SetDefaults`
  redirects (`R`, 34 ids) and the animation of a redirected slot (`A`). No display text: names, tooltips, `Legacy*` and `MapObject.*` strings
  come from the player's `Terraria.exe` (`OriginalResidentText`) at run time; textures and fonts stay XNB.
* `probe/cp_dump.py` (vanilla dump through the grid round's private host, `../probe/host`), `probe/cp_order.py`,
  `probe/cp_grid.py`, `probe/cp_tolean.py`, `probe/gen_data.py`; `capture.sh` (guards + everything);
  `build.sh` (private build); `replay.sh` → `replay/Catalog.lean` → `results.txt`.

## Host start-up order (a finding)

`Program.RunGame` calls `LanguageManager.Instance.SetLanguage(GameCulture.DefaultCulture)` (IL_0005) before
`Lang.InitializeLegacyLocalization` (IL_006d). The grid round's host (`fullworld.base`) built the `Lang` caches first
and set the language afterwards. `Lang._itemTooltipCache` holds `ItemTooltip.FromLanguageKey("ItemTooltip." + name)`
for every `ItemID` field; for a key the language lacks (`ItemTooltip.IceTorch`, `ItemTooltip.MushroomTorch`, …)
`Language.GetText` creates `LocalizedText(key, key)`, whose `SetValue` writes `EnglishValue = key` only while the
active culture is English. In the host's order `EnglishValue` stayed null, `HasValue` (`EnglishValue != Key`) held and
the key itself became a tooltip line — and a search line (`cases/grid.txt` of the grid round has such lines, e.g.
recipe 21). `probe/cp_order.py` restores the client order for every host built here; the dump, the grid re-capture
(`cases/grid/`) and the module follow it: a missing tooltip key gives no line.

## Guards

`capture.sh`: `../probe/tools/private_binary.py check` of the Steam `Terraria.exe` / `TerrariaServer.exe` and of the
private host binaries before; SHA-256 of the Steam `Terraria.exe`, `TerrariaServer.exe`, `FNA.dll` before and after
(`work/steam-sha-*.txt`, compared); files newer than the run under `~/Library/Application Support/Terraria`
(`work/real-saves-check.txt`). Worlds and `*.save` folders are private copies inside `../probe`, removed after each
run; the grid round's `probe/work/gg_lang.json` (rewritten by `gg_data.py`) is restored.
