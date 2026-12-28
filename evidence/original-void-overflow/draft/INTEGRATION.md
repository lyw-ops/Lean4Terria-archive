# 接入说明：虚空袋拾取溢出草稿 → `OriginalSession.grabItems`

草稿 `VoidOverflow/Basic.lean` 只依赖 Lean 核心库。它在本目录的独立 lake 包里编译，用 `Replay.lean` 重放原版 1.4.5.8 的 137 步拾取，全部一致（`../1.4.5.8/results.txt`）。本文件写给接手的人，说明怎样把它搬进仓库。本次没有改动仓库里任何受跟踪的文件，也没有在仓库的 lake 工作区里编译。

## 1. 现状：时序已经对，只差数据通路

`OriginalSession.State.step` 现在的顺序是：

```lean
let banks := state.banks.updateVoidVaultInfo state.carriedItems   -- 对应 Player.Update IL_055e：set_IsVoidVaultEnabled(HasItem(4131))
...
let state := ((state.refreshInventory.beginMove input).grabItems selected).finishMove   -- 对应 IL_6b2e GrabItems
```

所以 `banks.voidVaultInfo` 的 bit 0 在 `grabItems` 执行时，就是原版本帧 `GrabItems` 用到的 `IsVoidVaultEnabled`。这一位在帧首锁存，用不着另外调用 `useVoidBag`。

缺的部分有三处：

1. `State.grabItems` 只把 `state.inventory`（50 格）交给 `OriginalItems.grab`，没有传钱币和弹药的 8 格，也没有传虚空保险库和锁存位。
2. `OriginalItems.grab` 的吸取判定 `canTakeBlock` 只扫描 50 格。原版 `ItemSpace` 对钱币扫描 0–53 格，对弹药扫描 54–57 格。原版还有一个分支：只要弹药栏 54–57 里有能叠的同类物品，任何物品都算可拾取。
3. 吸取只有 `PullItem_Common` 一种速度。物品将进入保险库时，原版改用 `PullItem_Pickup(12, 5)`，也就是 `PullItem_ToVoidVault`。从 22 像素外起步，保险库吸取 5 帧后接触，普通吸取要 10 帧。

## 2. 最小接入位置

**唯一需要改调用方的地方是 `Lean4Terria/OriginalSession.lean` 的 `State.grabItems`**，2026-11-17 的工作树里在第 219 行附近。`State.step` 不用改。

建议做法：

- 把 `VoidOverflow/Basic.lean`、`Tables.lean`、`Defaults.lean` 放进 `Lean4Terria/OriginalVoidOverflow*.lean`，命名空间改成 `Lean4Terria.OriginalVoidOverflow`。
- 删掉草稿里的 `Stack` 和 `Slots`，改用 `OriginalItems.Stack` 和 `OriginalItems.Inventory`。两边字段完全相同：`item`、`count`、`prefixId`、`favorite`。
- 草稿的 `Vec`/`Body`/`Drop` 换成 `OriginalCollision.Vector`、`OriginalPlayerCollision.Body`、`OriginalItems.Drop`。仓库的 `Drop` 没有 `width`/`height` 字段，按 16 处理即可：本次 52 个场景里，原版 `WorldItem` 的碰撞盒一律是 16×16。
- `Traits` 用 `Traits.vanilla OriginalItemStats.maxStack OriginalItemStats.hasUseStyle OriginalItemStats.onlyNeedOneInInventory` 构造。仓库里的 `OriginalItemStats.fitsAmmoSlot` 和 `autoFillAmmoSlot` 已核对，与原版全量扫描逐项相同（`../1.4.5.8/tables-crosscheck.txt`），可以直接替换 `Tables.fitsAmmoSlot` 和 `Tables.fillsEmptyAmmoSlot`。真正新增的表只有 `ammoPickup`、`questItem` 和 `isAPickup`。

调用方改成下面这样。代码未在仓库内编译，仅供参考：

```lean
private def State.grabItems (state : State) (selected : Nat) : State :=
  let slotEmpty := (state.equipped selected).isNone
  let latch := state.banks.voidVaultInfo &&& 1 != 0          -- IsVoidVaultEnabled（本帧已在 step 开头锁存）
  let r := OriginalVoidOverflow.grab traits state.player.body
    (slotEmpty && state.itemUse.itemAnimation > 0) latch
    state.carriedItems (state.banks.items .voidVault) state.worldItems
  { state.setCarriedItems r.carried with
      banks := state.banks.replace .voidVault r.vault
      worldItems := r.items }
```

其中 `traits := Traits.vanilla OriginalItemStats.maxStack OriginalItemStats.hasUseStyle OriginalItemStats.onlyNeedOneInInventory`。

`OriginalItems.grab` 和 `store` 可以保留给不带保险库的旧调用，也可以直接由新 `grab` 取代。没有开袋的场景（A01–A04、C20、C22、C24、D47）里，新 `grab` 在 `latch = false` 下与原版逐帧一致。新旧两个 Lean 实现之间没有直接对比过，替换前建议再跑一遍仓库的拾取回归。

## 3. 需要同步注意的点

- **`useVoidBag` 与 `IsVoidVaultEnabled` 不能混用。** 拾取只看锁存位。制作取料（`Recipe.CollectItemsFromChests`）、快速堆叠、快捷回血和快捷回蓝、团结药水、`HasItemInInventoryOrOpenVoidBag` 等用的是 `useVoidBag()`，即实时扫描 0–57 格。帧内翻转袋子，下一帧的 `Update` 才会更新锁存位（C25）。如果有代码在帧间直接调用拾取逻辑，会读到旧值（C26、C27）。
- **`ItemSpace` 与 `GetItem` 的判定不对称。** 写入保险库时，`ItemSpaceForCofveve` 用 `CanItemSlotAcceptPickup` 检查，收藏的 `OnlyNeedOneInInventory` 格不收；`GetItem_FillIntoOccupiedSlot_VoidBag` 只看 `CanStack`。结果是物品不会被吸过来，可一旦接触玩家就会叠进那个收藏格（D45、D48）。背包这一侧两边都用 `CanItemSlotAcceptPickup`，判定一致（D46、D47）。
- **`DoCoins` 的下标问题。** `GetItem_FillEmptyInventorySlot_VoidBag` 把钱币放进 `bank4[i]` 后，调用 `DoCoins(i)`，处理的却是 `inventory[i]`（D31）。保险库里那摞钱币本身不会合并。草稿照原版实现了这一点。
- **鼠标物品。** 鼠标上的物品不参与拾取，鼠标上的虚空袋也不会开启保险库。`Update` 会把鼠标物品复制到 `inventory[58]`，`HasItem` 只扫描到 57（C22–C24）。仓库的 `carriedItems` 只有 58 格，与原版一致。
- **范围外。** 爱心和星星这类 `IsAPickup` 物品的回血回蓝效果、各种磁铁、星云增益和 `preventAllItemPickups` 都没有接入。草稿的 `itemSpace` 对 `IsAPickup` 物品照原版直接返回可拾取，但接触后的 `getItem` 仍按普通物品处理。原版在这一步走 `PickupItem` 的专门分支：调用 `Heal` 或补充法力，然后让物品消失。D43 场景因为宿主缺少客户端字体，`CombatText` 报错，没有采到原版数据。
