#!/usr/bin/env bash
# Re-disassemble the IL read for the crafting grid from the locally installed (read-only) Terraria 1.4.5.8: Terraria.exe
# (desktop) -> probe/il-desktop/, FNA.dll -> probe/il-fna/, ReLogic.dll (the host's extracted copy) -> probe/il-relogic/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
EXE="$APP/Contents/Resources/Terraria.exe"; FNA="$APP/Contents/Resources/FNA.dll"
cd "$here/probe"; RL=host/Probe.app/Contents/Resources/ReLogic.dll
rm -rf il-desktop il-fna il-relogic; mkdir -p il-desktop il-fna il-relogic
d() { python3 -I tools/cil_probe.py "$EXE" il "$1" "$2" > "il-desktop/$3.il"; }
E=Terraria.GameContent.UI.Elements
for m in .ctor .cctor BuildInfinitesMenuContents Draw DrawChildren UpdateCraftAreaSize UpdateText UpdateContents ResetRecipes \
         FitsFilter HandleCraftSlot DrawRecipeSlot get_SelectedEntry get_Visible Open OnActivate DrawUI UpdateUI Update Close \
         OnSearchContentsChanged ToggleInInventory OnDeactivate; do
  d Terraria.GameContent.UI.NewCraftingUI $m NewCraftingUI.$m; done
for m in .ctor DrawSlot GetItem; do d ItemGrid $m ItemGrid.$m; done
for m in .ctor DrawSelf GetItemSlotHitbox GetGridParameters UpdateSize Recalculate Update SetContentsToShow GetItemsPerLine; do
  d "$E.UIDynamicItemCollection\`1" $m UIDynamicItemCollection.$m; done
for m in .ctor Recalculate GetDimensionsBasedOnParentDimensions RecalculateChildren Draw DrawChildren GetElementAt ContainsPoint \
         GetClippingRectangle MouseOver MouseOut LeftMouseDown LeftClick ScrollWheel Update GetViewCullingArea; do
  d Terraria.UI.UIElement $m UIElement.$m; done
for m in Update HandleClick Draw SetState ResetState GetDimensions GetMousePosition; do d Terraria.UI.UserInterface $m UserInterface.$m; done
d Terraria.UI.UIState .ctor UIState..ctor; d Terraria.UI.StyleDimension GetValue StyleDimension.GetValue
for m in .ctor Recalculate RecalculateChildren DrawSelf ScrollWheel UpdateScrollbar Add; do d $E.UIList $m UIList.$m; done
for m in ContainsPoint DrawChildren GetViewCullingArea; do d UIInnerList $m UIInnerList.$m; done
for m in .ctor DrawSelf DrawBar GetHandleRectangle SetView set_ViewPosition GetValue LeftMouseDown LeftMouseUp get_CanScroll; do
  d $E.UIScrollbar $m UIScrollbar.$m; done
for m in .ctor DrawSelf DrawPanel; do d $E.UIPanel $m UIPanel.$m; done
for m in .ctor InternalSetText DrawSelf Recalculate; do d $E.UIText $m UIText.$m; done
for m in .ctor AddSearchBar Update; do d $E.UIWrappedSearchBar $m UIWrappedSearchBar.$m; done
for m in .ctor DrawSelf SetContents TrimDisplayIfOverElementDimensions ToggleTakingText Update MouseOver OnDeactivate \
         get_HasContents set_MaxInputLength; do d $E.UISearchBar $m UISearchBar.$m; done
for m in SetContents ToggleTakingText searchCancelButton_OnClick OnStartTakingInput OnEndTakingInput UpdateSearchContents \
         Click_SearchArea; do d $E.UIWrappedSearchBar $m UIWrappedSearchBar.$m; done
d $E.UITextBox SetText UITextBox.SetText
for m in TrimUserString TrimLastCharacter; do d Terraria.Utils $m Utils.$m; done
for m in SetSearchFilter FitsFilter; do d 'Terraria.DataStructures.EntryFilterer`2' $m EntryFilterer.$m; done
for m in SetSearch FitsFilter; do d BySearch $m BySearch.$m; done
for m in .ctor DrawSelf get_TextDrawPosition; do d $E.UITextBox $m UITextBox.$m; done
for m in SetText DrawText get_TextDrawPosition DrawSelf Recalculate; do d "$E.UITextPanel\`1" $m UITextPanel.$m; done
for m in .ctor DrawSelf MouseOver SetVisibility; do d $E.UIImageButton $m UIImageButton.$m; done
for m in DrawSelf SetFrame; do d $E.UIImageFramed $m UIImageFramed.$m; done
for m in .ctor DrawSelf; do d $E.UIHorizontalSeparator $m UIHorizontalSeparator.$m; done
for m in .ctor UpdateVisuals singleFilterButtonClick AddOnHover; do d $E.UICreativeItemsInfiniteFilteringOptions $m Filtering.$m; done
for c in Weapon Armor Vanity BuildingBlock Furniture Accessories MiscAccessories Consumables Tools Materials MiscFallback; do d $c GetImage ItemFilters.$c.GetImage; done
for m in Draw DrawItemIcon DrawItem_GetColorAndScale GetItemLight MouseHover; do d Terraria.UI.ItemSlot $m ItemSlot.$m; done
for m in GetAlpha GetColor; do d Terraria.Item $m Item.$m; done
d Terraria.DataStructures.DrawAnimationVertical GetFrame DrawAnimationVertical.GetFrame
d Terraria.UI.CraftingUI DrawGridToggle CraftingUI.DrawGridToggle
for m in DrawSelectedCraftingBarIndicator DrawPanel DrawBorderString ShiftBlueToCyanTheme; do d Terraria.Utils $m Utils.$m; done
for m in NPCChatText_GuideReverseCrafting DrawInventory GetRecipeRequirementsText set_UIScale GetInputText \
         HoverOverCraftingItemButton clrInput; do d Terraria.Main $m Main.$m; done
for m in LoadTextures LoadFonts; do d Terraria.Initializers.AssetInitializer $m AssetInitializer.$m; done
d Terraria.Lang BuildMapAtlas Lang.BuildMapAtlas
f() { python3 -I tools/cil_probe.py "$FNA" il "$1" "$2" > "il-fna/$3.il"; }
for m in Draw End Begin PushSprite; do f Microsoft.Xna.Framework.Graphics.SpriteBatch $m SpriteBatch.$m; done
for m in set_ScissorRectangle set_RasterizerState AddResourceReference; do f Microsoft.Xna.Framework.Graphics.GraphicsDevice $m GraphicsDevice.$m; done
f Microsoft.Xna.Framework.Graphics.GraphicsResource set_GraphicsDevice GraphicsResource.set_GraphicsDevice
for m in Request LoadAsset; do python3 -I tools/cil_probe.py "$RL" il ReLogic.Content.AssetRepository $m > "il-relogic/AssetRepository.$m.il"; done
shasum -a 256 il-desktop/*.il il-fna/*.il il-relogic/*.il > "$here/il.SHA256SUMS"
echo "$(cat "$here/il.SHA256SUMS" | wc -l | tr -d ' ') methods dumped"
