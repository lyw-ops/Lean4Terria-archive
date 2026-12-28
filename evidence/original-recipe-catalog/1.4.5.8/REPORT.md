# Terraria 1.4.5.8 Classic 配方目录与可用配方查询

**结论**

- 机器可读目录 `out/catalog.json` 覆盖运行时全部 3,603 条配方和 34 个替代组，所有字段都从运行时读出。
- 新增独立模块 `Lean4Terria/OriginalRecipeCatalog.lean`（数据在 `OriginalRecipeCatalog/Data.lean`），解析结果与目录逐字段一致；它自己算出的 3,603 条 quick lookup 与原版 `requiredItemQuickLookup` 完全相同。
- 直接调用原版可用配方入口做了 16 个场景，Lean 全部一致（`out/compare.log`，16/16）。比较内容包括：
  - 可用下标及其顺序；
  - `_ownedItems` 的每个键，含组的假 id；
  - `adjTile`、液体标志和扫描区域。
- 完整重跑一遍，目录与原始导出逐字节相同，13 个未改动的场景输出相同。另外 3 个场景是有意改到地牢房间的，原因见第 4 节。

## 1. 入口：1.4.5.8 没有 `FindRecipes`

运行时 `Terraria.Recipe` 的方法表里没有 `FindRecipes`（`probe/tools/cil_probe.py … find "Terraria.Recipe::"`）。制作界面的唯一入口是 `Recipe.UpdateRecipeList()`，各场景直接调用它，然后读出 `Main.availableRecipe[0 .. numAvailableRecipes)`。上一轮制作报告（`.lake/original-crafting/1.4.5.8/native-report.md`）已经指出这一点。

调用链（IL 在 `probe/il/`）如下：

- `ClearAvailableRecipes`
- 有指南物品时走 `CollectGuideRecipes`
- 否则：
  - `CollectItemsToCraftWithFrom`：
    - `CollectItems(inventory, 58)`；
    - `CollectItemsFromChests`；
    - `AddFakeCountsForItemGroups`；
    - `CraftingRequests.SubtractPendingRequests`。
  - 按下标升序检查每条配方：
    - `RecipeFilterHack?.Accepts`；
    - `PlayerMeetsEnvironmentConditions`；
    - `CollectedEnoughItemsToCraft`，即 `HowManyTimesCanRecipeBeCrafted(requiredItemQuickLookup) > 0`；
    - 通过的调用 `AddToAvailableRecipes`。

## 2. 目录导出（`probe/catalog_raw.py`、`probe/catalog.py` → `out/catalog.json`）

在私有宿主里完成 `Main.Initialize`（其中调用 `Recipe.SetupRecipes`）并切换到 en-US 之后，用本轮新增的反射转储读出以下内容：

- `Main.recipe[0 .. 3700)`：每个 `Recipe` 的全部实例字段；
- `RecipeGroup.recipeGroups`：每个组的全部字段，`GetText` 委托也调用取值；
- `Recipe.TileCountsAs`、`Recipe.TileUsedInRecipes`、`TileID.Sets.CountsAsWaterForCrafting`；
- 静态量 `numRecipes` 3603、`maxRecipes` 3700、`maxRequirements` 15、`FakeItemIdOffset` 1000000。

新增的转储是宿主 op 88 `DUMPREG`：带类型标签的递归反射转储。Item 记作 (type, stack, prefix)，可枚举对象逐个元素，委托取调用结果，其他对象写出全部实例字段。

第二次运行补上 en-US 物品名（`Lang.GetItemNameValue`）、站点名（`Recipe.GetRequiredTileName`）和组的占位物品（`GetPlaceholderItemType`）。站点名需要 `MapHelper.Initialize` 和 `Lang.BuildMapAtlas`；后者只为取名临时关闭 `dedServ`。

**每条配方导出的字段**

| 字段 | 运行时来源 | 说明 |
|---|---|---|
| `index` | `Main.recipe` 下标 | 原版的可用下标 |
| `create` | `createItem.type`、`.stack` | 前缀全为 0（已断言） |
| `ingredients` | `requiredItem[]` 中非空气的前缀，保持顺序 | 前缀之后全是空气（已断言）；最多 12 种 |
| `groups` | `acceptedGroups[]` 中非负的前缀 | 294 条配方用 1 个组，31 条用 2 个 |
| `quickLookup` | 原版 `requiredItemQuickLookup` | 物品 id 或组的假 id，加数量 |
| `requiredTile` | `requiredTile`，单个 int，−1 表示无 | 421 条不需要站点；共用到 35 种站点 |
| `conditions` | `needWater` 12、`needHoney` 7、`needLava` 5、`needSnowBiome` 1、`needGraveyardBiome` 131、`needMechdusa` 1、`needTorchGodsFavor` 2 | |
| `decraft` | `alchemy` 62、`notDecraftable` 451、`crimson` 15、`corruption` 15、`customShimmerResults` 5 | 只导出，查询不使用 |

**组**：`id`、`registeredId`、`text`（en-US）、`validItems`（`HashSet` 的枚举顺序）、`items`（`List` 的顺序）、`decraftItemId`、`placeholderItem`、`fakeItemId`。34 个组共 134 个成员，没有物品同属两个组。

**其他**

- `tileCountsAs`：9 条站点继承，例如熔炉 → 篝火、地狱熔炉 → 熔炉、精金熔炉 → 地狱熔炉、秘银砧 → 砧、炼药桌 → 瓶子。
- `countsAsWaterForCrafting`：[172, 207]。
- `itemNames`：3,773 个物品；`tileNames`：37 个站点。

## 3. Lean 核心：`OriginalRecipeCatalog`

| 原版 | Lean |
|---|---|
| `Main.recipe`、`recipeGroups`、`TileCountsAs`、`CountsAsWaterForCrafting` | `catalog`（解析 `Data.packed`） |
| `CreateRequiredItemQuickLookups`：配料若在某个接受组里，换成该组的假 id，多个组时取最后一个 | `Catalog.quickLookup`、`Catalog.lookups` |
| `CollectItems`（`stack > 0`）、`CollectItemsFromChests`（来源顺序复用 `OriginalCrafting.Storage`）、`AddFakeCountsForItemGroups`（数量为 0 也写入）、`SubtractOwnedItem` | `Catalog.owned` |
| `HowManyTimesCanRecipeBeCrafted` | `timesCraftable` |
| `PlayerMeetsEnvironmentConditions` | `meets`、`Env` |
| `Player.AdjTiles`、`SetAdjTile`（递归继承；355、699 设置 `alchemyTable`）；液体超过 200 | `Catalog.envOfRegion`、`regionCell` |
| `TileReachCheckSettings.Simple.GetTileRegion`（`tileRangeX` 5、`tileRangeY` 3，加 `extra`） | `reachRegion`、`Catalog.envAt` |
| `UpdateRecipeList` 的扫描与 `RecipeFilterHack` | `Catalog.available`（`filter` 参数） |
| `CollectGuideRecipes`、`RequiredItemEntry.Matches` | `Catalog.guideRecipes`、`entryMatches` |
| 入口 | `Catalog.query env carried storage guideItem pending filter` |

数据以紧凑的整数文本内嵌，约 140 KB，运行时解析一次，编译很快。在 `replay/` 包里，模块与回放一起构建；`massive` 场景单次进程总耗时约 0.26 s，其中包括解析整个目录。

## 4. 原版对照场景（`probe/findrecipes.py`、`probe/scenarios.py`）

**每个场景的流程**

1. 读取私有 seed42 副本（与液体轮相同的读档复现）。
2. 加载客户端桩、`MapHelper`，新建本地 Classic 玩家 1 并出生。
3. 设置夹具：位置、`SETTILE` 放站点方块、`SETLIQ` 放液体、写入背包和箱子/银行物品、设置各标志。
4. 调用 `player.AdjTiles()`（相当于背包打开时 `Player.Update` 里的 `UpdateNearbyCraftingTiles`），设 `Main.playerInventory = true`。
5. 调用 `Recipe.UpdateRecipeList()`，然后读取：
   - `numAvailableRecipes` 和 `availableRecipe`；
   - `_ownedItems`；
   - `_recipeChests`：每个容器的下标、坐标、是否银行、全部格子；
   - `player.inventory`（59 格）和 `adjTile`；
   - `adjWaterSource`、`adjHoney`、`adjLava`、`alchemyTable`、`ZoneSnow`、`ZoneGraveyard`、`unlockedBiomeTorches`、`Mechdusa`；
   - `RecipeFilterHack`、`CraftFromNearbyChests`、`guideItem`；
   - `GetTileRegion` 返回的区域，以及区域内每格的 tile 和液体。

箱子、银行格用本轮新增的宿主 op 89 `REGSETF` 写入数量。

**两个夹具**

- 出生点：(33630, 4870)。范围内没有箱子，但有天然的水（2108, 307）。
- 地牢房间：(51408, 9622)，取自箱子轮。梳妆台 21 与玩家同屋，梳妆台 24 隔着墙；箱子 5、6、8 上锁。房间内没有液体。

**结果**

| 场景 | 可用数 | 这个场景说明了什么（原版结果，Lean 逐项一致） |
|---|---|---|
| `empty` | 0 | 新角色。`_ownedItems` 里仍有 34 个组假 id，值都是 0 |
| `hand_wood` | 2 | 徒手：299 木平台、1014 工作台 |
| `shared_stack` | 3 | 同一堆 10 个木材同时满足 0 火把（经由 Any Wood 组）、299、1014（直接木材需求），配方之间不互相扣减 |
| `early_stations` | 94 | 工作台、熔炉、铁砧加早期材料。熔炉同时让 `adjTile` 包含篝火 215 |
| `inherited_stations` | 68 | 地狱熔炉 → 熔炉 → 篝火；秘银砧 → 砧；炼药桌 → 瓶子，且 `alchemyTable` 为真 |
| `dressers` | 38 | 材料只放在两个梳妆台（含隔墙的 24）；上锁箱子 8 里的 999 木材不计入 |
| `dressers_nearby_off` | 0 | 关闭 `CraftFromNearbyChests` 后没有任何来源 |
| `banks_open_chest` | 21 | 来源顺序 `[24, −5, −2, −3, 21]`：打开的梳妆台、虚空袋、存钱罐、保险箱、梳妆台 21 |
| `multi_ingredient` | 1 | 12 种音乐盒齐全的 3561 可用；3562 少一种，不可用 |
| `groups` | 36 | 北境木 5、棕榈木 5、乌木 4，合计 Any Wood 14，但没有普通木材；铅锭计入 Any Iron Bar；黑檀沙和珍珠沙计入 Any Sand |
| `conditions_missing` | 28 | 地牢里所有条件都不满足 |
| `conditions_met` | 51 | 多出 23 条：水 7、蜂蜜 5、岩浆 5、墓地 3、雪原 1、Mechdusa 1、火把神 1 |
| `water_tile_low_liquid` | 40 | 水槽 172 算作水源；蜂蜜正好 200 不算（要求 > 200）；岩浆 201 算 |
| `massive` | 2059 | 背包 58 格 × 9999 加两个梳妆台各 40 格，覆盖最常用的 138 种原料；37 种站点、全部条件。`_ownedItems` 共 172 个键 |
| `guide_wood` | 135 | 指南格放木材：只看配方是否用到木材，不看站点和持有物品 |
| `guide_lead_bar` | 184 | 指南格放铅锭：经由 Any Iron Bar 组匹配 |

`region`（`reachRegion`）在 16 个场景中全部一致。对未改动地形的 5 个场景，Lean 还直接解码世界副本，用 `envAt` 重算 `adjTile` 和三种液体标志，结果与原版一致。

**第一轮的条件场景为什么不够**

第一轮的三个条件场景放在出生点，那里范围内有天然的水，因此「缺水」和「水槽当水」没有真正测到。这三个场景已移到地牢重采。第一轮的数据保留在 `evidence/vanilla-pass1/`。

## 5. 导出字段与实际回放条件的区分

**A. 只导出、未参与查询**

- 分解字段：`alchemy`、`notDecraftable`、`crimson`、`corruption`、`customShimmerResults`。数据已进入 Lean 并与目录逐项核对，但查询不使用。
- 组的 `text`、`registeredId`、`decraftItemId`、`placeholderItem`，以及物品名和站点名。
- `TileUsedInRecipes`：只在 `out/raw/` 里。

**B. Lean 根据地图或区域格子计算，并与原版逐项核对**

- `adjTile`，含站点继承链；
- `adjWaterSource`：液体超过 200 的水，或 172、207 号方块；
- `adjHoney`、`adjLava`（超过 200）；
- `alchemyTable`；
- 扫描区域。

**C. 以原版捕获值作为输入，只核对条件到配方的映射**

- `ZoneSnow`、`ZoneGraveyard`：在原版里用属性 setter 设置。Lean 没有移植生物群系判定。
- `unlockedBiomeTorches`：角色字段。
- `Mechdusa`：原版设 `remixWorld` 和 `getGoodWorld` 后，读取 `SpecialSeedFeatures.Mechdusa`。

这四个标志的「满足」和「不满足」两种取值都实测了：`conditions_missing` 与 `conditions_met` 的差集正好是对应配方。

**D. 原版有、这次没有回放的条件**

- `RecipeFilterHack` 非空，即合成网格里打开了筛选器：本机 `CraftingGridControl` 为 0，`_lastFilter` 为 null，所以所有场景都是 null。Lean 提供 `filter` 参数，但没有实测。
- `CraftingRequests` 的待处理请求：单人时为空。Lean 的 `pending` 按 `SubtractOwnedItem` 移植，没有实测。
- 工匠面包让扫描范围多 4 格：`reachRegion` 有 `extra` 参数，没有实测。
- 地图边缘的 `ClampToWorld` 没有实测。
- 多人模式不在范围内。

## 6. 复跑与存档

```
.lake/original-recipe-catalog/1.4.5.8/run.sh                     # 导出 → 采集 → Lean 构建 → 对照 → Session 调用编译检查
.lake/original-recipe-catalog/1.4.5.8/run.sh --no-vanilla        # 只用已存的原版数据
.lake/original-recipe-catalog/1.4.5.8/run.sh --regen-lean-data   # 由 out/catalog.json 重新生成 Data.lean（显式一步）
```

**目录说明**

- `probe/`：宿主、世界副本（chmod 444）、脚本。`il/` 里有 38 份本轮读过的 IL。
- `out/`：
  - `catalog.json`：交付的机器可读目录；
  - `raw/`：原始反射转储；
  - `vanilla/`、`lean/`：每个场景两边的输出；
  - `compare.log`、`SHA256SUMS`。
- `evidence/`：
  - `catalog/`：目录通过时的快照，校验和在 `catalog.SHA256SUMS`；
  - `vanilla-pass1/`：第一轮的原版采集；
  - `final/`：最终的原版和 Lean 输出、脚本、两个 Lean 文件的快照、`SHA256SUMS`。
- `replay/`：独立的 Lake 包，构建产物在自己的 `.lake/`。`SessionCheck.lean` 是 Session 调用建议的编译检查。

**宿主**

宿主改动在本目录的私有副本里：`tools/build_host.py` 新增 op 88、op 89，`tools/ilasm_mini.py` 新增 `isinst`。宿主从只读的 Steam 安装重建，HOME 和 TMPDIR 隔离在 `probe/work/home`。

**没有改动的东西**

- Steam 安装；
- 真实世界和角色存档：角色是内存里新建的；
- 以下共享文件：`OriginalCrafting`、`OriginalSession`、`OriginalDesktop`、`README`、`HANDOFF`、`lakefile`；
- 仓库的 `.lake/build`。

## 7. 剩余

- **真正的制作**：多原料和替代组的扣料（`GetIngredientsForOneCraft`、`ConsumeItemsFrom` 的组成员选择）还没有移植。见 `INTEGRATION.md` 第 3 节。
- **Session 尚无的标志**：生物群系（雪原、墓地）、`remixWorld`/`getGoodWorld`、`unlockedBiomeTorches`。接入时需要由 `base` 传入。
