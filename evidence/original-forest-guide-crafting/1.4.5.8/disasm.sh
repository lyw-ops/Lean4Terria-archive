#!/usr/bin/env bash
# Re-disassemble the IL read for the Guide crafting menu from the locally installed (read-only) Terraria 1.4.5.8:
# the desktop Terraria.exe into probe/il-desktop/, TerrariaServer.exe (what the capture host runs) into probe/il-server/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
cd "$here/probe"
for side in desktop server; do
  exe="$APP/Contents/Resources/$([ $side = desktop ] && echo Terraria.exe || echo TerrariaServer.exe)"
  mkdir -p il-$side
  il() { python3 -I tools/cil_probe.py "$exe" il "$1" "$2" > "il-$side/$3.il"; }
  for m in Interact Condition GetText; do il GuideReverseCrafting $m GuideReverseCrafting.$m; done
  for m in NPCChatText_GuideReverseCrafting DrawInventory DrawInterface_26_InterfaceLogic3 DrawGuideCraftText \
           HoverOverCraftingItemButton ScrollCraftingList ScrollCraftingGrid DoScrollingInInventory get_InPipCrafting \
           TryChangePipsPage CloseNPCChatOrSign; do il Terraria.Main $m Main.$m; done
  for m in UpdateRecipeList CollectGuideRecipes TryRefocusingRecipe ClearAvailableRecipes AddToAvailableRecipes \
           UpdateWhichItemsAreMaterials; do il Terraria.Recipe $m Recipe.$m; done
  for m in Handle OverrideHover OverrideLeftClick GetAlternateClickAction LeftClick RightClick PickItemMovementAction \
           MouseItemSwap MouseHover get_ShiftInUse get_ControlInUse .cctor; do il Terraria.UI.ItemSlot $m ItemSlot.$m; done
  for m in .ctor Open Close GetNumRecipes ResetRecipes UpdateContents DrawChildren HandleCraftSlot OpenCloseFilter \
           UpdateCraftAreaSize get_SelectedEntry FitsFilter get_Visible SetFilter OnActivate; do
    il Terraria.GameContent.UI.NewCraftingUI $m NewCraftingUI.$m; done
  for m in .ctor get_Available get_Recipe; do il RecipeEntry $m RecipeEntry.$m; done
  for m in dropItemCheck ToggleInv GetOrDropItem ItemSpace CanItemSlotAcceptPickup CanGoIntoAmmoOnPickup \
           ItemSpaceForCofveve InteractWithCraftingStation SaveTemporaryItemSlotContents ClearPlayerTempInfo; do
    il Terraria.Player $m Player.$m; done
  for m in DrawRecipesList ScrollCraftingList ScrollCraftingGrid get_CraftingWindowTextKey get_RecipeFilterHack \
           DrawGridToggle VisuallyRepositionRecipes OpenCloseFilter; do il Terraria.UI.CraftingUI $m CraftingUI.$m; done
  il Terraria.Item SetDefaults Item.SetDefaults
done
shasum -a 256 "$APP/Contents/Resources/Terraria.exe" "$APP/Contents/Resources/TerrariaServer.exe" il-desktop/*.il il-server/*.il | sed "s|$APP/||" > ../il.SHA256SUMS
n=0; for f in il-desktop/*.il; do b=$(basename "$f"); cmp -s <(sed 's/(MethodDef [0-9]*, RVA 0x[0-9a-f]*)//' "$f") <(sed 's/(MethodDef [0-9]*, RVA 0x[0-9a-f]*)//' "il-server/$b") || { echo "desktop and server differ: $b"; n=$((n+1)); }; done
echo "wrote probe/il-desktop, probe/il-server and il.SHA256SUMS ($n files differ between the two assemblies, see above)"
