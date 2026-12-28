# 拾取溢出逐帧对照（原版 1.4.5.8，GetItem 前后分栏）

每行一帧（或一次帧间直接调用 `PickupItem`）。**前**＝该帧 `Player.Update` 之前的快照，**后**＝`Update` 之后、`UpdateWorld_Items` 之前。
`latch` 为 `IsVoidVaultEnabled`（后一列是本帧 `GrabItems` 实际使用的值），`uvb` 为 `useVoidBag()`。
背包/虚空保险库只列有变化的格子（`槽:物品×数量`）。`ItemSpace` 为后一列快照对仍在地上的物品重算的结果（物品已被拾取时不列）。

## A01_inv_one_empty

main inventory full except slot 30; dirt (useStyle 1) has no empty hotbar slot -> backward search finds 30

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 2 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | 30:2×7 | — | — | 0:2×7 | — | — | — |

## A02a_hotbar_first_dirt

slots 4 and 30 empty; dirt has a useStyle -> first empty hotbar slot 4

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 2 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | 4:2×7 | — | — | 0:2×7 | — | — | — |

## A02b_backward_gel

slots 4 and 30 empty; gel has no useStyle -> backward search from 49 finds 30

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | 30:23×7 | — | — | 0:23×7 | — | — | — |

## A03_inv_partial_rest_on_ground

slot 12 gel 9990, no bag: 9 fit, 11 stay on the ground

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 23 x20 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | 12:23×9990 | 12:23×9999 | — | — | 0:23×20 | 0:23×11 | F/- | 否 |

## A04_inv_full_no_bag

inventory full, no bag: nothing moves

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## B10_vault_empty

bag open, vault empty -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## B10f_first_frame

same, item present on the very first frame of a new player: IsVoidVaultEnabled is false before that Update, IL_055e latches it before GrabItems (IL_6b2e), so the item still goes to bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## B11_vault_match

vault slot 5 gel 100 -> merged into slot 5

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 5:23×100 | 5:23×107 | 0:23×7 | — | — | — |

## B12_vault_match_split

vault 0-4 dirt, slot 5 gel 9990; drop gel 30 -> slot 5 to 9999, 21 to first empty slot 6

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x30 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 5:23×9990 | 5:23×9999, 6:23×21 | 0:23×30 | — | — | — |

## B13_vault_full

vault full of filler: item stays, ItemSpace false

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## B14_vault_full_match

vault full, slot 17 gel 9000 -> merged

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 17:23×9000 | 17:23×9007 | 0:23×7 | — | — | — |

## B15_inv_partial_then_vault

inventory slot 12 gel 9990; drop 30 -> 9 into slot 12, 21 into bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x30 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | 12:23×9990 | 12:23×9999 | — | 0:23×21 | 0:23×30 | — | — | — |

## B16_inv_empty_slot_wins

bag open but slot 30 empty -> inventory slot 30, vault untouched

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | 30:23×7 | — | — | 0:23×7 | — | — | — |

## B17_vault_two_matching

vault slots 3 and 8 gel 9995; drop 12 -> 4 + 4, remaining 4 to bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x12 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 3:23×9995, 8:23×9995 | 0:23×4, 3:23×9999, 8:23×9999 | 0:23×12 | — | — | — |

## B18_vault_partial_rest_on_ground

vault full, slot 17 gel 9990; drop 30 -> 9 merged, 21 stay on the ground

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x30 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 17:23×9990 | 17:23×9999 | 0:23×30 | 0:23×21 | F/- | 否 |

## B19_vault_favorite_stack

vault slot 5 favorited gel 100 (gel is not OnlyNeedOneInInventory) -> merged

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 5:23×100 fav | 5:23×107 fav | 0:23×7 | — | — | — |

## C20_closed_bag

closed bag 5325 in slot 0: not a vault source

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## C21_both_bags

open bag slot 0 and closed bag slot 1: HasItem(4131) -> vault

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## C22_bag_on_mouse

inventory open, open bag on Main.mouseItem, slots full of filler: no vault

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→F | F | — | 58:4131×1 | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## C23_mouse_gel_bag_in_inv

inventory open, mouse holds gel 10, bag in slot 0: drop goes to the vault, mouse unchanged

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | 58:23×10 | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## C24_mouse_gel_no_bag

inventory open, mouse holds gel 10, no bag: drop stays (GetItem never fills the mouse)

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→F | F | — | 58:23×10 | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## C25_toggle_frames

open bag: gel A to vault at t1; before t4 bag -> closed (ChangeItemType result) and gel B spawns, stays; before t7 bag -> open, B goes to the vault on that frame

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |
| 5 ← inventory[0] <- 5325 x1；spawn 23 x5 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→F | F | — | — | — | — | 0:23×5 | 0:23×5 | F/- | 否 |
| 8 ← inventory[0] <- 4131 x1 | 帧 | F→T | T | — | — | 0:23×7 | 0:23×12 | 0:23×5 | — | — | — |

## C26_stale_latch_true

open bag for 2 frames (latch true), bag -> closed, direct PickupItem without Update -> still vault (IsVoidVaultEnabled stale true, useVoidBag false); next Update clears the latch（可达性：host call between frames）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 4 | 直接 PickupItem | T→T | F | — | — | — | 0:23×7 | 0:23×7 | — | — | — |
| 4 ← inventory[0] <- 5325 x1；spawn 23 x7 at (32882.0, 4720.0) (Main.item[0])；direct Player.PickupItem(Main.item[0]) between frames | 帧 | T→F | F | — | — | — | — | — | — | — | — |

## C27_stale_latch_false

closed bag for 2 frames (latch false), bag -> open, direct PickupItem -> stays (latch false, useVoidBag true); the next Update latches true and the item goes to the vault（可达性：host call between frames）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 直接 PickupItem | F→F | T | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |
| 4 ← inventory[0] <- 4131 x1；spawn 23 x7 at (32882.0, 4720.0) (Main.item[0])；direct Player.PickupItem(Main.item[0]) between frames | 帧 | F→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## D30_coin_to_vault

slots 0-53 full (coin slots platinum 9999), bag: copper coin x5 -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 71 x5 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:71×5 | 0:71×5 | — | — | — |

## D31_coin_docoins_index

fixture inventory[0] copper 100; vault empty; copper x3 -> bank4[0], then GetItem_FillEmptyInventorySlot_VoidBag calls DoCoins(0) on inventory[0] (not bank4[0])（可达性：fixture (a 100-copper inventory stack is normally converted at once)）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 71 x3 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | 0:71×100 | 0:72×1 | — | 0:71×3 | 0:71×3 | — | — | — |

## D32_gel_ammo_then_vault

ammo slot 54 gel 9990, bag: FillAmmo +9, the other 11 -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x20 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | 54:23×9990 | 54:23×9999 | — | 0:23×11 | 0:23×20 | — | — | — |

## D33_arrow_empty_ammo_slot

ammo slots empty, bag: wooden arrows fill empty ammo slot 54 (CanFillEmptyAmmoSlot)

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 40 x10 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | 54:40×10 | — | — | 0:40×10 | — | — | — |

## D34_arrow_ammo_full

ammo slots full of musket balls 9999, bag: arrows -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 40 x10 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:40×10 | 0:40×10 | — | — | — |

## D35_gel_skips_empty_ammo

ammo slots empty, bag: gel never opens an empty ammo slot -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## D36_quest_fish_rejected

Batfish (questItem) with full inventory and open bag: CanVoidVaultAccept false, stays

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 2450 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:2450×1 | 0:2450×1 | F/- | 否 |

## D37_quest_fish_inventory

Batfish with slot 30 empty -> inventory

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 2450 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | 30:2450×1 | — | — | 0:2450×1 | — | — | — |

## D38_defender_crystal_rejected

item 3822 (DD2 energy crystal) rejected by CanVoidVaultAccept

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 3822 x3 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:3822×3 | 0:3822×3 | F/- | 否 |

## D39_unique_stack_fixture

fixture uniqueStack on the dropped gel, inventory already has gel in slot 12, slot 30 empty: GetItem returns at IL_0024, ItemSpace (false,false)（可达性：fixture (no 1.4.5.8 item has uniqueStack)）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0])；fixture: Main.item[0].inner.uniqueStack <- true (no 1.4.5.8 item sets it) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## D41_bucket_fav_inventory

inventory slot 12 favorited Empty Bucket 5: bucket is not OnlyNeedOneInInventory (override set), so it merges

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 205 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | 12:205×5 | 12:205×6 | — | — | 0:205×1 | — | — | — |

## D44_prefix_mismatch

vault slot 3 copper axe prefix 0; dropped copper axe gets prefix via WorldItem.Prefix(1) -> CanStack false, bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 3506 x1 at (32882.0, 4720.0) (Main.item[0])；WorldItem.Prefix(1) on Main.item[0] | 帧 | T→T | T | — | — | — | 0:3506×1 prefix=1 | 0:3506×1 | — | — | — |

## D45_axe_fav_vault

vault full except slot 9 = favorited Copper Axe x5 (OnlyNeedOneInInventory): axe at grab distance -> ItemSpaceForCofveve false (CanItemSlotAcceptPickup), no pull for 4 frames; moved into contact -> GetItem_VoidVault checks CanStack only and merges into the favorited slot

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 3506 x1 at (32922.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:3506×1 | 0:3506×1 | F/- | 否 |
| 6 ← Main.item[0].position <- (32882.0, 4720.0), velocity <- 0 | 帧 | T→T | T | — | — | 9:3506×5 fav | 9:3506×6 fav | 0:3506×1 | — | — | — |

## D46_axe_fav_inventory

inventory slot 12 favorited Copper Axe x5: GetItem_FillIntoOccupiedSlot refuses it (CanItemSlotAcceptPickup), axe -> bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 3506 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:3506×1 | 0:3506×1 | — | — | — |

## D47_axe_fav_inventory_no_bag

same without bag: stays on the ground

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 3506 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:3506×1 | 0:3506×1 | F/- | 否 |

## D48_axe_fav_vault_and_free_slot

vault: slot 9 favorited axe x5, rest empty; axe in contact -> occupied pass first, merges into favorited slot 9 instead of empty slot 0

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 3506 x1 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | 9:3506×5 fav | 9:3506×6 fav | 0:3506×1 | — | — | — |

## E50_pull_to_vault

grab distance, inventory full, bag: PullItem_ToVoidVault every frame until contact

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32922.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 3 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 4 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 5 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 6 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 7 | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## E51_pull_common

grab distance, slot 30 empty, no bag: PullItem_Common

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 ← spawn 23 x7 at (32922.0, 4720.0) (Main.item[0]) | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 3 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 4 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 5 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 6 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 7 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 8 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 9 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 10 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 11 | 帧 | F→F | F | — | — | — | — | 0:23×7 | 0:23×7 | T/- | 是 |
| 12 | 帧 | F→F | F | — | 30:23×7 | — | — | 0:23×7 | — | — | — |

## E52_pull_vault_full

grab distance, vault full: no pull

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32922.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## E53_pull_toggle_midflight

pull to vault, bag closed before t4: pull stops

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32922.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 3 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 4 | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 是 |
| 5 ← inventory[0] <- 5325 x1 | 帧 | T→F | F | — | — | — | — | 0:23×7 | 0:23×7 | F/- | 否 |

## E54_pull_inventory_partial_then_vault

grab distance, inventory slot 12 gel 9990, bag, vault empty: ItemSpace takes the inventory branch (common pull); on contact 9 go to slot 12 and the rest to bank4[0]

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x30 at (32922.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 3 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 4 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 5 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 6 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 7 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 8 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 9 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 10 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 11 | 帧 | T→T | T | — | — | — | — | 0:23×30 | 0:23×30 | T/- | 是 |
| 12 | 帧 | T→T | T | 12:23×9990 | 12:23×9999 | — | 0:23×21 | 0:23×30 | — | — | — |

## E55_far_no_pull

outside the grab box: nothing

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32980.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | — | 0:23×7 | 0:23×7 | T/V | 否 |

## F60_two_items_last_vault_slot

vault full except slot 39; gel (Main.item[0]) and dirt (Main.item[1]) touch the player on the same frame -> gel takes slot 39, dirt stays

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0])；spawn 2 x4 at (32882.0, 4720.0) (Main.item[1]) | 帧 | T→T | T | — | — | — | 39:23×7 | 0:23×7, 1:2×4 | 1:2×4 | F/- | 否 |

## F61_two_gel_stacks_merge

vault empty; two gel stacks 7 and 5 touch on the same frame -> slot 0 = 7, then 5 merge into it

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0])；spawn 23 x5 at (32882.0, 4720.0) (Main.item[1]) | 帧 | T→T | T | — | — | — | 0:23×12 | 0:23×7, 1:23×5 | — | — | — |

## F62_two_pulled_one_slot

vault full except slot 39; gel and dirt both at grab distance -> both ItemSpace true and both pulled to the vault; the first to touch takes slot 39, the other then fails ItemSpace and is released

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32922.0, 4720.0) (Main.item[0])；spawn 2 x4 at (32928.0, 4720.0) (Main.item[1]) | 帧 | T→T | T | — | — | — | — | 0:23×7, 1:2×4 | 0:23×7, 1:2×4 | T/V; T/V | 是,是 |
| 3 | 帧 | T→T | T | — | — | — | — | 0:23×7, 1:2×4 | 0:23×7, 1:2×4 | T/V; T/V | 是,是 |
| 4 | 帧 | T→T | T | — | — | — | — | 0:23×7, 1:2×4 | 0:23×7, 1:2×4 | T/V; T/V | 是,是 |
| 5 | 帧 | T→T | T | — | — | — | — | 0:23×7, 1:2×4 | 0:23×7, 1:2×4 | T/V; T/V | 是,是 |
| 6 | 帧 | T→T | T | — | — | — | — | 0:23×7, 1:2×4 | 0:23×7, 1:2×4 | T/V; T/V | 是,是 |
| 7 | 帧 | T→T | T | — | — | — | 39:23×7 | 0:23×7, 1:2×4 | 1:2×4 | F/- | 否 |

## F63_bag_in_ammo_slot

fixture: open bag in ammo slot 55 (HasItem scans 0-57) -> vault enabled（可达性：fixture (the ammo slot UI only takes ammo)）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## F64_bag_stack_of_two

two open bags stacked in slot 0 (maxStack 9999 in 1.4.5.8) -> vault enabled

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 23 x7 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:23×7 | 0:23×7 | — | — | — |

## F65_bag_in_coin_slot_with_coin

fixture: open bag in coin slot 50 and copper coins dropped with slots 0-49, 51-53 full -> copper to bank4[0]（可达性：fixture (the coin slot UI only takes coins)）

| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 帧 | F→T | T | — | — | — | — | — | — | — | — |
| 2 ← spawn 71 x3 at (32882.0, 4720.0) (Main.item[0]) | 帧 | T→T | T | — | — | — | 0:71×3 | 0:71×3 | — | — | — |

