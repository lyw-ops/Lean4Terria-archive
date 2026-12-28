# Production catalogue for the Guide crafting grid — interface

Module: `Lean4Terria/OriginalForestGuideCraftGridCatalog.lean` (+ `…/Data.lean`, generated static item metadata).
Builds the complete `OriginalForestGuideCraftGridLayout.Catalog` for all 3,603 recipes of
`OriginalRecipeCatalog.catalog`, from data the desktop already loads. It does not touch `GridLayout`,
`OriginalDesktop`, `OriginalSession`, `OriginalDesktopGuideGrid`, `native/desktop.c` or `HANDOFF.md`.

## What the caller supplies (all already loaded by the desktop)

| Input | Where the desktop has it |
|---|---|
| `OriginalRecipeCatalog.Catalog` | `OriginalRecipeCatalog.catalog` |
| `OriginalResidentText.Dict` (en-US, from the installed `Terraria.exe`) | `ResidentResources.dictionary` |
| `Mouse_Text` / `Item_Stack` fonts | `ResidentResources.fonts` (`OriginalDesktopDialogue.Renderer`) |
| texture sizes from the installed XNB headers | `OriginalDesktopGuideGrid.textureSize : String → IO (Nat × Nat)` |
| player / world values the tooltip lines and the requirement line read | `Env` below (defaults = a fresh Classic player in a fresh corruption world) |

Nothing visible is bundled: item names, tooltip text, `LegacyInterface.*`, `LegacyTooltip.*`, `MapObject.*` and the
other strings come from the dictionary by key; textures and fonts stay runtime XNB. `Data.lean` holds only
item defaults (numbers, flags, language **keys**) and set memberships captured from the vanilla runtime, with source
and verification scope in its header.

## Signatures (compiled: `catalog-production/build.sh`)

```lean
namespace Lean4Terria.OriginalForestGuideCraftGridCatalog
open OriginalForestGuideCraftGridLayout (Catalog ItemVisual Recipe)
open OriginalForestChatLayout (Font)
abbrev Dict := OriginalResidentText.Dict

structure Env where            -- what GetLinesInfo / GetRecipeRequirementsText read besides the item
  meleeDamage rangedDamage bowDamage gunDamage specialistDamage magicDamage minionDamage : Float32 := 1
  meleeCrit rangedCrit magicCrit : Int := 4
  selectedItemType : Nat := 0
  selectedItemCrit revolverCritChanceBonus : Int := 0
  rapidAttackBonus minionKB : Float32 := 0
  stealth manaCost : Float32 := 1
  magicQuiver spaceGun hasCoinGun downedDD2EventAnyDifficulty journey : Bool := false
  crimson downedPlantBoss tenthAnniversaryWorld getGoodWorld mechdusa expertMode npcShopOpen : Bool := false

structure Built where
  catalog : Catalog            -- pass this to OriginalDesktopGuideGrid.advance / GridLayout.frame
  clock : AnimClock            -- Main.itemAnimations state
  defs : Defs                  -- parsed Data.packed
  rc : OriginalRecipeCatalog.Catalog
  textures : Std.HashMap String (Nat × Nat)
  env : Env

def textureNames (rc : OriginalRecipeCatalog.Catalog) : Except String (Array String)
  -- 21 UI assets (incl. Craft_Toggle_2 … _5) + the texture each reachable item really uses, once each (3,729)
def build (rc : OriginalRecipeCatalog.Catalog) (dict : Dict) (te : TextEnv) (mouseText itemStack : Font)
    (textures : Std.HashMap String (Nat × Nat)) (env : Env := {}) : Except String Built
def load (rc : OriginalRecipeCatalog.Catalog) (dict : Dict) (te : TextEnv) (mouseText itemStack : Font)
    (textureSize : String → IO (Nat × Nat)) (env : Env := {}) : IO Built
def Built.tick (b : Built) : Built                     -- Main.DoUpdate_AnimateItemIcons, once per DoUpdate tick
def Built.withEnv (b : Built) (dict : Dict) (te : TextEnv) (env : Env) : Except String Built

-- transcribed rules, public for tests
def metadata : Except String Defs
def itemNameValue (defs : Defs) (dict : Dict) (te : TextEnv) (t : Int) : Except String String
def fits (defs : Defs) (t : Nat) : Except String (Array Bool)
def requirementsText (defs : Defs) (dict : Dict) (te : TextEnv) (env : Env) (r : OriginalRecipeCatalog.Recipe) :
    Except String String
def searchLines (defs : Defs) (dict : Dict) (te : TextEnv) (env : Env) (t : Nat) : Except String (Array String)
```

### Wiring (main session)

```lean
let built ← OriginalForestGuideCraftGridCatalog.load OriginalRecipeCatalog.catalog res.dictionary te
              res.fonts.mouseText res.fonts.itemStack OriginalDesktopGuideGrid.textureSize
              { crimson := header.crimson, … }
-- every Main.DoUpdate tick (60 Hz, paused or not; vanilla skips it only on the unfocused-window early return)
built := built.tick
-- each frame
OriginalDesktopGuideGrid.advance built.catalog grid crafting input mouse material
-- when an Env field or a substitution changes (equipment, buffs, Coin Gun picked up, Plantera, key bindings)
built ← IO.ofExcept ((built.withEnv res.dictionary te' env').mapError IO.userError)
```

`load` reads `textureNames rc` (3,729 names, all present in the 1.4.5.8 install) once through `textureSize`.

### Item textures (`ItemID.Sets.TextureCopyLoad`) — GridLayout change

`AssetInitializer.LoadTextures` gives `TextureAssets.Item[t] = TextureAssets.Item[TextureCopyLoad[t]]` for 67 ids
(3665 Trapped Chest → `Images/Item_48`; 3705 / 3706 → 3665 → 48), so `Images/Item_<t>` is not always a file.
`Defs.itemTexture t` resolves that per the IL; `ItemVisual` got one field, used by `itemIcon` only:

```lean
-- Lean4Terria/OriginalForestGuideCraftGridLayout.lean (ItemVisual)
  texture : String := ""          -- empty: Images/Item_<type> (old fixtures unchanged)
-- itemIcon
  let tex := if it.texture.isEmpty then s!"Images/Item_{it.type}" else it.texture
```

`texW` / `texH` are that asset's size. Nothing else in GridLayout changed (holding, GetNumRecipes, keyboard /
`textQueued` / clipboard / `copied` untouched). Rebuild the shared olean with `lake build`.

### `Item.SetDefaults` redirects

34 ids leave another `type` (226 → 227, 1803 … 1807 → 1533 … 1537, 27 removed ids → air). `Defs.item` follows
them, so names, lines, tabs and textures are those of the resulting type, as vanilla shows them;
`Main.itemAnimations` stays indexed by slot (4010). `build` fails, naming the item or
recipe, only on a boundary; for the default `Env` it succeeds over the whole vanilla catalogue.

## Rules transcribed (IL read), data captured

* Tabs: `Weapon` (`damage > 0`), `Armor` / `Vanity` (`AArmor.IsAnArmorThatMatchesSocialState`: a slot ≠ −1 and
  `vanity` = social flag), `BuildingBlock` / `Furniture` (`createWall`, `tileWand`, `createTile`,
  `Main.tileFrameImportant`), `Accessories` / `MiscAccessories` (`AAccessories.IsMiscEquipment`: mount,
  light / vanity pet buff, `Main.projHook[shoot]`), `Consumables` (267, 1307; consumable and not placeable),
  `Tools` (pick / axe / hammer / fishingPole / tileWand / the 59 ids of `Tools._itemIdsThatAreAccepted`),
  `Materials` (`material`), `MiscFallback` (none of the ten).
* `GetRecipeRequirementsText(r, false)`: `LegacyInterface.22` + `" "` + the tile's map-legend name
  (`GetRequiredTileStyle`: 26 → crimson style) and `LegacyInterface.53/58/56/123/124/125` joined by `", "`.
* `Item.Name`: `Lang._itemNameCache[t]` (key from `Data`, value from the dictionary; a missing key shows the key).
* Search lines: `MouseText_DrawItemTooltip_GetLinesInfo` for the create item with stack 1 (as `BySearch` calls it):
  hover name, social, damage / class / crit / speed / knockback, fishing, bait, equipable, tile wand, quest,
  vanity, defense, pick / axe / hammer, range, heal / mana, buff / mount kind, mana cost, placeable / ammo /
  consumable, material, wireable / container / trigger, `ItemTooltip` lines (a key missing from the language gives
  no line: `Program.RunGame` sets English before `Lang.InitializeLegacyLocalization`, so the LocalizedText created
  for it has `EnglishValue == Key` and `HasValue` is false), seed / world lines, the yoyo spacer, expert / master,
  armor-set single-piece line. Boundaries: `prefix > 0`, `favorited`, loadout-share contexts, Journey research.
* `Main.itemAnimations`: kind, `FrameCount`, `TicksPerFrame`, `PingPong`, `NotActuallyAnimating`, start frame.
