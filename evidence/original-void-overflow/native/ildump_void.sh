#!/bin/bash
# Disassemble the methods this round reads (read-only game assembly) into il/.
cd "$(dirname "$0")"
A=host/Probe.app/Contents/Resources/TerrariaServer.exe
d(){ python3 tools/cil_probe.py "$A" il "$1" "$2" > "il/$3.il"; }
for m in GetItem GetItem_VoidVault GetItem_FillIntoOccupiedSlot GetItem_FillIntoOccupiedSlot_VoidBag GetItem_FillEmptyInventorySlot \
         GetItem_FillEmptyInventorySlot_VoidBag CanVoidVaultAccept useVoidBag get_IsVoidVaultEnabled set_IsVoidVaultEnabled \
         ItemSpace ItemSpaceForCofveve CanItemSlotAcceptPickup CanGoIntoAmmoOnPickup CanPullItem CanAcceptItemIntoInventory \
         GrabItems PickupItem PullItem_ToVoidVault PullItem_Pickup PullItem_Common GetItemGrabRange FillAmmo DoCoins HasItem \
         HasItemInInventoryOrOpenVoidBag Update; do d Terraria.Player $m P.$m; done
for m in OnlyNeedOneInInventory FitsAmmoSlot CanFillEmptyAmmoSlot get_IsACoin CanStack; do d Terraria.Item $m I.$m; done
d ItemSpaceStatus .ctor ISS.ctor; d ItemSpaceStatus get_CanTakeItemToPersonalInventory ISS.get_CanTakeItemToPersonalInventory
d Terraria.GetItemSettings .cctor GIS.cctor; d Terraria.GetItemSettings .ctor GIS.ctor
python3 tools/callers.py tools "$A" "Player::useVoidBag" "IsVoidVaultEnabled" "CanVoidVaultAccept" "GetItem_VoidVault" \
        "ItemSpaceForCofveve" "Player::GetItem(" > il/void-callers.txt
