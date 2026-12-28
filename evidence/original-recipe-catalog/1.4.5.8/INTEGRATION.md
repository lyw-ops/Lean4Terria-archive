# 整合建议（共享模块均未改动）

新增的 tracked 文件只有两个：

- `Lean4Terria/OriginalRecipeCatalog.lean`
- `Lean4Terria/OriginalRecipeCatalog/Data.lean`（由 `probe/gen_lean_data.py` 生成）

它们只读取 `OriginalCrafting`（复用 `Storage` 和 `Source`）、`OriginalItems`、`OriginalWorld`、`OriginalBanks`。

以下文件都没有改动：`OriginalCrafting`、`OriginalSession`、`OriginalDesktop`、`README`、`HANDOFF`、`lakefile`。
`.lake/build` 也没有写入：所有构建都在 `replay/.lake`。

## 1. Session：一次调用得到原版制作列表

下面这段已经在 `replay/SessionCheck.lean` 里对当前的 `OriginalSession` 编译通过（`run.sh` 每次都会重新编译）：

```lean
import Lean4Terria.OriginalRecipeCatalog

/-- The vanilla crafting list (`Recipe.UpdateRecipeList`) for the current state: recipe indices, ascending.
`base` carries the flags the session does not track yet (zones, Mechdusa seed, Torch God's favor). -/
def State.vanillaRecipeIndices (state : State) (nearbyEnabled : Bool) (guideItem : Option Nat := none)
  let c := OriginalRecipeCatalog.catalog
  let body := state.player.body
  let env := c.envAt state.terrain body.position.x body.position.y body.width body.height base
  c.query env state.carriedItems (state.craftingStorage nearbyEnabled) guideItem
```

各部分对应的原版行为：

- **来源顺序**：`state.craftingStorage` 已经与原版 `_recipeChests` 的顺序对照过。依次是打开的容器、虚空袋、范围内的银行，然后是范围内且未上锁的箱子。本轮的 `banks_open_chest` 场景又核对了一次：`[24, −5, −2, −3, 21]`。
- **计数与顺序**：计数是求和，与来源顺序无关。顺序只影响扣料，扣料仍由 `OriginalCrafting` 负责。
- **携带物品**：`state.carriedItems` 就是原版 `inventory[0..57]`，`Catalog.owned` 只取前 58 格。
- **`envAt` 的来源**：
  - `adjTile` 与站点继承，按 `Player.AdjTiles` 在 `GetTileRegion` 的格子里扫描；
  - 水、蜂蜜、岩浆，以及 `alchemyTable`，都从地图读取。
- **`base` 需要调用方提供的四项**：
  - `zoneSnow`、`zoneGraveyard`：Session 还没有生物群系判定；
  - `mechdusa`：`remixWorld && getGoodWorld`，世界头里还没有这两个标志；
  - `unlockedBiomeTorches`：角色存档字段。

  未提供时都按 `false` 处理：雪原 1 条、墓地 131 条、机械美杜莎 1 条、火把神 2 条配方不会出现。
- **指南物品**：`guideItem` 给出指南格里的物品时，返回 `CollectGuideRecipes` 的结果。

## 2. Desktop

现在 `Scene.availableRecipes` 调用的是 `OriginalCrafting.availableFrom`，只有 6 条配方。

建议改为 `state.vanillaRecipeIndices scene.nearbyCrafting`，再用 `OriginalRecipeCatalog.catalog.recipes[i]!` 取得产物和原料来显示。物品名在 `out/catalog.json` 的 `itemNames` 里（en-US，运行时导出）。

## 3. 尚未接上的部分：真正的制作

- `OriginalCrafting.craftFrom` 现在只处理单一原料。
- 多原料，以及替代组的扣料，原版对应的是 `Recipe.GetIngredientsForOneCraft` 和 `CraftingRequests.ConsumeItemsFrom`，按组成员顺序选择物品。本轮没有移植。
- 一个过渡做法：`Catalog.lookups[i]` 已经给出每条需求的物品或组，`timesCraftable` 给出原版的可制作次数上限。
