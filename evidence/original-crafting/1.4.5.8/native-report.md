# 徒手制作、木工作台与木平台的原生轨迹（原版 1.4.5.8 Classic）

**测试条件**

- 本机 1.4.5.8 `TerrariaServer.exe` 在私有 Mono 宿主里完整加载 seed42 的 `.wld` 副本 `work/seed42_tree.wld`（sha256 `910d73d8…75652`，与砍树一轮相同）。
- 新建 Classic 本地玩家（`Main.myPlayer = 1`），无装备、无前缀。
- 每帧走真实的本地 `Player.Update(1)`。按键写进 `PlayerInput.Triggers.Current.KeyStatus`，不使用 `isControlledByFilm`；鼠标通过 `Main.mouseX/Y` 指定，`screenPosition = (0,0)`。
- 制作界面那一侧由宿主按 `Main.DoDraw` 的顺序调用原版方法（见第 1 节）。

**结果概况**

- 26 个场景，共 3,122 帧，另有 1 份 160 点的直接调用扫描。全部输出在 `work/*.json`。
- `run.sh` 连续完整跑两遍，28 个 JSON 的 sha256 逐个一致。
- 世界副本在运行前后哈希不变。
- Steam 安装、真实存档和仓库源码都是只读，只写了这个 scratchpad。

```bash
/tmp/scratchpad/craft/run.sh
```

单独跑一组可以用 `python3 flow.py`、`python3 cases_craft.py [场景…]`、`cases_bench.py`、`station_range.py`、`cases_platform.py`；在 `craft/` 目录下执行。约 80 秒跑完全部。

## 0. 先说结论（给 Lean 接入用）

| 主题 | 原版行为 |
|---|---|
| 配方查找 | 1.4.5.8 没有 `Recipe.FindRecipes`，入口是 `Recipe.UpdateRecipeList()`：按 `Main.recipe` 下标顺序筛，列表 = 下标升序 |
| 真正制作 | `Main.HoverOverCraftingItemButton(i)`：点未聚焦的条目只聚焦；点已聚焦的条目才制作。`focusRecipe` 初值 0，所以列表第 0 项第一次点就直接制作 |
| 产物去向 | 进鼠标（`Main.mouseItem`），同类可叠：每次 +createStack；鼠标里是别的物品或叠满时拒绝制作 |
| 退回背包 | 关背包那一帧，`dropItemCheck` 用 `GetOrDropItem` 把鼠标物品放进背包；放不下就掉到世界里 |
| 材料扣除 | 背包 0→57 依次扣（含钱币行和弹药行），再扣附近箱子 |
| 附近箱子 | `CraftFromNearbyChests` 默认开。seed42 出生点下方 (2054,323) 的箱子离玩家 490 px，里面 79 木材会算进配方 |
| 工作台放置 | 鼠标格 = 左格（原点 0,0），占鼠标格及其右边一格；两格下方都要实心。只检查鼠标格是否在触达范围；能和玩家重叠；会压碎碎石堆 187 |
| 工作台挖除 | 铜镐 3 击（第 1、16、31 帧）后两格同时消失，掉 1 个物品 36 |
| 制造站范围 | 以玩家碰撞盒为基准，横向 ±5 格、纵向 ±3 格（`tileRangeX=5, tileRangeY=3`），两端都包含 |
| 木平台放置 | 周围 3×3（含对角、含植物）有任意活动方块即可 |
| 木平台取帧 | 单块 (90,0)、左端 (36,0)、中间 (0,0)、右端 (18,0)；上下相邻不相连 |
| 木平台穿越 | 跳跃从下方穿过并站上去（y=4614）；站立时按一帧 Down 立即下落；Down+Jump 是起跳 |

## 1. 每帧做法与模拟点

每帧的顺序（`flowlib.py` 的 `Session.tick`）：

**更新阶段**

1. `Main.SwapRandom("UpdatePlayers")`
2. 写入按键状态和 `Main.mouseX/Y`
3. `Main.player[1].Update(1)`。这一步走原生本地路径：`ToggleInv`、快捷栏切换、`dropItemCheck`、`UpdateNearbyCraftingTiles` → `AdjTiles`、`ItemCheck` → 镐/斧/`PlaceThing`、`GrabItems`。
4. 快照：玩家、`selectedItem`、背包、鼠标物品、格子框、Players 流的随机数状态、世界物品、`adjTile[18]`
5. `Main.SwapRandom("UpdateItems")`
6. `Main.instance.UpdateWorld_Items()`

**绘制阶段（模拟 `Main.DoDraw`，按其原有顺序）**

1. **按住加速块**：照抄 `DoDraw` IL_01d0–0298，处理 `stackCounter`、`stackDelay`（7→2）、`superFastStack`、`timesTriedToFastStack`。宿主 op 77 是逐行转写的。
2. `player.mouseInterface = false`，与 `DoDraw` IL_02d1 一致（`lastMouseInterface` 未记录）。
3. 背包打开时：
   - 调用 `Recipe.UpdateRecipeList()`；
   - 鼠标停在制作格 i 上时，按按键设置 `Main.mouseLeft` 和 `mouseLeftRelease`（= 上一帧未按），再调用原版 `Main.HoverOverCraftingItemButton(i)`。
4. 照抄 `DrawInterface` 之后的两行（IL_1b56–1ba5）：
   - 没有按住鼠标键时 `stackSplit = 0`；
   - 然后若 `stackSplit > 0`，减 1。

**客户端补件**

沿用前几轮：成就管理器、`SpriteViewMatrix`、`showItemText=false`、预建 `Players` 目录。

本轮新增一步 `MapHelper.Initialize()`：`UpdateRecipeList` 取站点名时要用，不调会在 `MapHelper.TileToLookup` 抛 NRE。

**宿主新增 op**

- 75 `SETS`：写静态字段。只用来切换 `Terraria.Player+Settings.CraftFromNearbyChests`。
- 76 `REGIDX`：按下标取引用数组元素，用来读箱子格。
- 77 `STACKACCEL`：见上。

**必须注意的模拟细节**

- 原版第一帧按 `Inventory` 不会打开背包：`ToggleInv` 需要上一帧未按键（`releaseInventory`）。所以场景开头都有 10 帧 settle。
- 每个场景会断言：模拟界面那一帧，`Main.playerInventory` 必须为真。
- 点制作格之前要先有至少 1 帧鼠标停在格上。那一帧的绘制把 `mouseInterface` 置真，下一帧的 `Update` 才不会把点击当成挥动手持物品。见 4.2 的反例。

**测试夹具（明确标出）**

- 放置场景开始时把玩家传送到 x 2055（或 2047）、地面 296。
- `mouse_full` 在背包已打开后用 op 72 往鼠标里放 9997 个平台。
- `one_side_unsupported` 在第 1 帧前用原版 `WorldGen.KillTile(2062,296,noItem)` 挖掉一格地面。
- `station_sweep.json` 是直接调用 `Player.AdjTiles()` 的扫描，不走物理。
- 除这些外，其余都是原生帧。

## 2. 最小流程：砍树 → 木材 → 制作工作台 → 放置

文件 `work/flow_minimal.json`，472 帧，用 `python3 flow.py` 重跑。

| 帧 | 阶段 | 原版结果 |
|---|---|---|
| 1–10 | settle | 站在 x 2055、地面 296（`position=(32880,4694)`） |
| 11–275 | chop：按住 MouseLeft，鼠标 (2052,295) | t76 第一次挥斧摇出橡实（27），t263 树倒下，t274–275 拾到木材 |
| 276–415 | collect / 左走 / 右走回 / idle | 共拾到 16 木材（第 2 格）和 3 橡实 |
| 416 | 按 Inventory | 背包打开，`availableRecipe=[58, 299, 1014, 3597]`；58 和 3597 来自附近箱子，见第 5 节 |
| 420–422 | 鼠标停在第 2 项（1014） | 第 421 帧起 `mouseInterface=true` |
| 423 | 单击 | 只聚焦：`focusRecipe=2`，`stackSplit=15`，同帧减到 14 |
| 427 | 再单击 | 制作：鼠标 36×1，`stackSplit=30` 减到 29；第 2 格木材 16→6 |
| 428 | — | `selectedItem=58`（鼠标物品），`inventory[58]` 镜像为 36×1 |
| 431 | 按 Inventory 关背包 | `dropItemCheck` 把工作台放进第一个空格（第 3 格），鼠标清空 |
| 435 | Hotbar4 | `selectedItem=3` |
| 439 | 按住 MouseLeft，鼠标 (2052,295) | 放下工作台：(2052,295)=18@(0,0)，(2053,295)=18@(18,0)；第 3 格同帧变 36×0 |
| 440 | — | 第 3 格变空（TurnToAir） |
| 469–472 | 再开背包 | `adjTile[18]=true`，列表扩展到 17 项，聚焦仍在 1014（第 6 项） |

## 3. 配方与列表排列

**木材相关配方**

| 下标 | 产物 | 材料 | 站点 |
|---|---|---|---|
| 299 | 木平台 94 ×2 | 木材 9 ×1 | 无 |
| 300 | 木材 9 ×1 | 木平台 94 ×2 | 无 |
| 1014 | 工作台 36 ×1 | 木材 9 ×10 | 无 |
| 973、1009、1010、1013、1956、1958、2092–2098 | 见 `work/recipe_names.json` | 木材 | 工作台（tile 18） |

**排列规则**

`UpdateRecipeList` 按配方下标从小到大，依次检查过滤、环境条件和 `CollectedEnoughItemsToCraft`，通过的写进 `availableRecipe`。最后调用 `TryRefocusingRecipe`，按配方 ID 找回原先的聚焦项。

| 情况 | 列表 |
|---|---|
| 无站点、箱子关、≥10 木材 | `[299, 1014]` |
| 无站点、箱子关、<10 木材 | `[299]` |
| 背包里有 ≥2 木平台 | 中间插入 300 |
| 只有鼠标里有木平台 | 300 不出现（第 58 格不计入） |
| 工作台在范围内 | `[58, 299, 973, 1009, 1010, 1013, 1014, 1956, 1958, 2092…2098, 3597]` |

**`HowManyTimesCanRecipeBeCrafted`**

- 材料第一项 ID 为 0 时返回 `int.Max`；
- 缺任一种材料时返回 0；
- 否则取每种材料的 拥有数 ÷ 需要数 的最小值。

## 4. 制作入口与边界（`work/craft_*.json`）

路径为 `HoverOverCraftingItemButton` → `TryAllowingToCraftRecipe` → `CraftingRequests.CraftItem(recipe, superFastStack+1, quick=false)` → `CraftLocally` → `Consume` → `CreateResult` → `Main.CraftItem_GrantItem`。

`CraftItem_GrantItem` 的做法是：

```
result.stack += mouseItem.stack
mouseItem = result
```

### 4.1 `craft_cross_slot`：材料跨格

初始背包：第 3 格 4 木材、第 7 格 11 木材、第 54 格（弹药行）3 木材；箱子关闭。

- t23 制作工作台：第 3 格扣光（变空），第 7 格 11→5，第 54 格不动。`Consume` 按 0→57 的顺序扣。
- 剩 8 木材，工作台从列表消失。`TryRefocusingRecipe` 把 `focusRecipe` 改成 0（木平台）。
- t29 点木平台：已聚焦，所以尝试制作。但鼠标里是工作台，不能叠加，**被拒**。
- 只有手柄（`PlayerInput.UsingGamepad`）才会先把鼠标物品塞回背包再制作，鼠标操作不会。
- t39 关背包：工作台进第 1 格。

### 4.2 `craft_swing_blocks`：点击前没有悬停帧

- 第一次点击时 `mouseInterface` 仍为假，于是 `Update` 让选中的铜斧开始挥动（`itemAnimation=30`）。
- 同一帧的绘制照样完成聚焦。
- 第 19 帧再点：`Player.UsingOrReusingItem` 为真，**不制作**。
- 挥动结束后，第 47 帧点击成功。

### 4.3 `craft_mouse_stack`：鼠标叠加与按住连续制作

背包第 5 格 150 木材，箱子关闭。

- 第 17、23、29 帧各点一次（列表第 0 项一开始就是聚焦项），鼠标堆叠 2→4→6。每次制作后 `stackSplit` 为 29（30 减 1）。
- 第 33 帧起按住 140 帧。制作帧及当时的 `stackDelay` / `superFastStack`：

| 制作帧（相邻间隔） | 每次木材 | stackDelay | superFastStack |
|---|---|---|---|
| 33 → 62（间隔 29） | 1 | 7 | 0 |
| 62、68 | 1 | 7→6 | 0 |
| 68、73、78、83（间隔 5） | 1 | 6 | 0 |
| 88、92、96、100、104（间隔 4） | 1 | 5 | 0 |
| 108–120（间隔 3） | 1 | 4 | 0 |
| 123–131（间隔 2） | 1 | 3 | 0 |
| 133 起每帧 | 1 | 2 | 0 |
| 163 起每帧 | 2 | 2 | 1 |
| 168 起每帧 | 3 | 2 | 2 |

- 加速规则：每次 `stackDelay` 降到 2 以下时 `superFastStack` +1；但 `timesTriedToFastStack` 未满 10 次之前，它会被清回 0。
- 每次制作 `superFastStack+1` 份。
- 第 172 帧松开时，鼠标里有 158 个木平台。
- 第 184 帧：鼠标是木平台，点工作台**被拒**。
- 第 188 帧关背包：158 个进第 1 格。
- 第 208 帧重开背包：列表变为 `[299, 300, 1014]`，工作台在第 2 项（聚焦已按 ID 找回）。鼠标是空的，制作成功。

### 4.4 `craft_mouse_full`：叠满

- 鼠标 94×9997，背包 5 木材。
- 第 17 帧制作后变成 9999。
- 第 23、29 帧：9999+2 超过上限 9999（`CanStack` 加上限检查），**被拒**，木材不扣。

### 4.5 `craft_insufficient` 与 `craft_nearby_chest`

- 9 木材、箱子关：列表 `[299]`，工作台不出现。
- 9 木材、箱子开（原版默认）：列表 `[58, 299, 1014, 3597]`。
  - 第 23 帧制作工作台：背包 9 个先扣光，第 10 个从箱子 126 的第 7 格扣，79→78。
  - 箱子格在 Update 阶段读取，所以在下一帧的快照里才看到变化。

### 4.6 `craft_full_backpack`：退回时背包已满

- 0–49 格各放 1 土块，第 55 格（弹药行）放 10 木材。
- 制作后第 55 格变空。
- 第 27 帧关背包：工作台不是弹药，放不进弹药行，`GetOrDropItem` 把它丢成世界物品 0。

## 5. 附近箱子（`Recipe.CollectItemsFromChests`）

**来源与顺序**

1. 当前打开的箱子；
2. 虚空袋（`useVoidBag` 且未打开 bank4 时）；
3. 若 `Player.Settings.CraftFromNearbyChests` 为真：
   - 范围内的银行（`NearbyChests.GetBanksInRangeOf`）；
   - 范围内的普通箱子（`GetChestsInRangeOf(player.position, 0)`），跳过 `IsLockedOrInUse()` 为真的。

**设置的默认值**

- `Player+Settings` 的类型初始化把这个设置设为 **true**；
- 客户端从 `config.json` 的键 `CraftFromNearbyChests` 读取；
- 制作界面上有一个按钮可以切换。

**范围判定**

```
Distance(player.position, (chest.x*16+16, chest.y*16+16)) <= 600
```

- 用的是 `player.position`（左上角），不是中心。
- 遍历 `Main.chest[0..7999]`。

**seed42 实例**

- 范围内只有箱子 126，位于 (2054,323)，离站位 490 px。
- 内容：吹管 281×1、荧光棒 282×58、铜锭 20×4、绳 965×89、弱治疗药水 28×3、回忆药水 2350×5、银币 72×23、木材 9×79。
- 下一个最近的箱子在 1136 px 外。
- 列表算法：`chests_near.py`（按 1.4.5.8 的 `SaveChests` 格式：每个箱子 x、y、名字、`i32 maxItems`、逐格 `i16 stack [i32 type, u8 prefix]`）。

**对 Lean 的建议**

在 x 2055 站位测制作时，要么实现附近箱子，要么像 `cases_craft.py` 那样把开关关掉，否则列表和扣料会对不上。最小流程按原版默认开着。

## 6. 木工作台放置（`work/bench_*.json`）

**物品与时机**

- 物品 36 → tile 18，2×1，`tileSolidTop`、`tileTable`、`tileNoAttach`；非实心。
- useTime 10，useAnimation 15。
- 按下的第一帧就放置：`itemAnimation=14`，`itemTime=10`，堆叠在同一帧 −1。
- 按住 20 帧也只放一张：两格都已被占用。

**取帧**

- 左格 (0,0)，右格 (18,0)，与朝向无关：`face_left` 在 `direction=-1` 下得到相同的格子和帧。
- 放下时，下方草地邻格从未取帧（-1）被重新取帧为 (18,0)。原因是世界读入后没跑过客户端的 Reframe；与前一轮一样，这不影响判定。

| 场景 | 鼠标格 | 结果 |
|---|---|---|
| `flat_right` | (2060,295) | 占 (2060,295)+(2061,295)；两格上的植物 3 被割掉 |
| `mouse_cell_is_anchor` | (2061,295) | 占 (2061,295)+(2062,295)。鼠标格总是左格 |
| `one_side_unsupported` | (2061,295)，夹具挖掉 (2062,296) | 20 帧都拒绝。换到 (2060,295)，两格都有地面，第 36 帧放下 |
| `reach_right` | 2064→2060 逐列各 12 帧 | 第一个成功的是 2061（右格 2062 在范围外也无所谓） |
| `reach_left` | 2044、2045、2049、2050 | 第一个成功的是 2050 |
| `player_overlap` | (2054,295) | 放下，右格与玩家重叠（非实心，不做 `EmptyTile` 检查） |
| `player_full_overlap` | (2055,295) | 放下，两格都在玩家身上 |
| `over_rubble` | (2056,295) | 放下；右格所在的 3×2 碎石堆 187 被整个打碎，没有掉落；该帧随机数 15 次 |
| `on_tree_trunk` | (2051,295) | 右格是树干，20 帧都拒绝 |

**触达范围**

工作台 tileBoost 为 0。范围是：

```
floor(pos.X/16) − 5 − tileBoost − blockRange  ≤  鼠标 x  ≤  ceil((pos.X+20)/16) − 1 + 5 + …
```

在 x 2055 站位即 2050…2061。只检查鼠标格（锚点）。

## 7. 用铜镐挖除工作台

| 场景 | 工作台位置 | 镐击格 | 结果 |
|---|---|---|---|
| `bench_remove_left_cell` | 2060–2061 | 左格 2060 | 3 击后破坏 |
| `bench_remove_right_cell` | 2054–2055 | 右格 2055 | 3 击后破坏 |
| `bench_remove_out_of_pick_reach` | 2060–2061 | 右格 2061 | 持续挥动，没有命中 |

**挖除细节**

- 铜镐 3509：useTime 15，第一次挥动 `itemAnimation=22`。
- 命中在按下后第 1、16、31 帧（t37、t52、t67）；第 3 击两格同时消失。
- 命中帧随机数 4 次（平时 3），破坏帧 6 次。
- 打哪一格都一样：右格也会移除整张工作台。
- 铜镐 tileBoost 为 −1，所以挖的范围比放置少一格（2051…2060）。2061 在放置范围内，却在挖掘范围外。

**掉落（世界物品 0）**

- 掉落区域按 32×32 计算，物品位置 = (x·16+8, y·16+8)：
  - 2060 那张：`position=(32968,4728)`
  - 2054 那张：`(32872,4728)`
- 速度都是 `(2.7, −2.9)`（位模式 `0x402ccccd, 0xc039999a`），因为两次命中前的随机数状态相同。
- 右格场景里玩家就站在物品上，下一帧就拾起。
- 左格场景里物品滚出 42 px 拾取范围，于是向右走 40 帧拾起；`walk_right_collect` 段记录了 `GrabItems` 的拉取过程。

## 8. 制造站扫描范围（`station_walk.json`、`station_sweep.json`）

**判定区域**

`Player.AdjTiles` 用 `TileReachCheckSettings.Simple.GetTileRegion(player, ateArtisanBread ? 4 : 0)`，两端都包含：

```
x: floor(pos.X/16) − 5   …  ceil((pos.X+20)/16) − 1 + 5
y: floor(pos.Y/16) − 3   …  ceil((pos.Y+42)/16) − 1 + 3
```

- 实测 `Player.tileRangeX=5`，`tileRangeY=3`。
- 只有 `Main.playerInventory` 为真时，`Update` 才调用 `AdjTiles`。

**直接扫描**

工作台在 (2060..2061,295)，`adjTile[18]` 从假变真的边界：

| 方向 | 为真的范围 |
|---|---|
| 向右 | pos.X ≤ 33071 |
| 向左 | pos.X ≥ 32861 |
| 向上 | pos.Y ≥ 4631 |
| 向下 | pos.Y ≤ 4783 |

四条边界都与上式一致。

**原生行走**（背包开着，30 木材，箱子关）

| 帧 | 事件 | `adjTile[18]` | 列表项数 |
|---|---|---|---|
| t33 | 开背包 | 真 | 15 |
| t61 | 左走到 x=32857.9 | 假 | 2 |
| t150 | 走回 x=32864.2 | 真 | 15 |
| t338 | 原地起跳，y=4624.85 | 假 | 2 |
| t365 | 下落到 y=4640.78 | 真 | 15 |

## 9. 木平台（`work/platform_*.json`）

**放置条件**

- 物品 94 → tile 19，`tileSolid` 加 `tileSolidTop`。
- `PlaceThing_Tiles_BlockPlacementForAssortedThings` 的末尾规则：手里是平台，且前面的规则还没允许时，目标周围 3×3（含对角和自身）只要有任意 `active()` 的方块就允许。植物 3、树干 5 都算。墙另有分支。

**`minimal_rule`**

- (2058,291) 周围 3×3 全空、没有墙：20 帧都拒绝。
- (2053,291) 紧贴树干 (2052,291)：放下。
- 按住左键，每 10 帧把鼠标右移一格，(2054…2058,291) 连续放下。useTime 10，每格一次。

**取帧（frameY 恒为 0）**

| 情形 | frameX |
|---|---|
| 单块（包括只贴着树干） | 90 |
| 左端 | 36 |
| 中间 | 0 |
| 右端 | 18 |

- 每放一块，旁边那块同帧重新取帧，例如右端 18 → 中间 0。
- 上下相邻不相连：`ground_row` 里 (2061,294) 在 (2061,295) 上方，仍是 90。

**`single_and_solid_side`**（玩家在 x 2047）

- (2043,294) 只有下方的植物和对角的实心草坡，仍放下。
- 再放 (2042,294)，两块分别取帧为 36 和 18。

**上下穿越**（`platform_pass_through`，平台桥在 (2053..2058,291)，比头顶高两行）

| 帧 | 操作 | 原版轨迹 |
|---|---|---|
| t103 起 | 按住 Jump 20 帧 | `vy=-4.61` 上升，头部穿过平台不受阻 |
| t139 | 落下 | 站上平台，`position.Y=4614 = 291·16 − 42`，`vy` 归零 |
| t163 | 按一帧 Down | 同帧开始下落（4614.4，vy 0.4） |
| t182 | — | 落到地面 4694 |
| t232 起 | 跳起后在下落中按住 Down | 第 240、241 帧仍被平台接住（y=4614），第 242 帧才开始穿过 |
| t261 | — | 落地 |
| t362 | 站在平台上按 Down+Jump | 起跳（vy −4.61），不会下落 |
| t401 | — | 落回平台 |

每帧的 `pos_bits` / `vel` 都在 JSON 里，可以逐位对照。

## 10. 随机数

- `rng_draws_players_stage` 是 UpdatePlayers 流在 `Update` 中的抽取次数。宿主读 `SeedArray`，用 Python 重放 `UnifiedRandom` 计数。
- 常规帧为 3 或 5 次。
- 抽取次数：

| 帧类型 | 次数 |
|---|---|
| 放置工作台 | 9 |
| 打碎碎石堆 | 15 |
| 镐命中 | 4 |
| 破坏工作台 | 6 |
| 放平台 | 5 或 6 |
| 着地 | 8 |

- 制作本身发生在绘制阶段，不消耗 UpdatePlayers 流，也不影响产物和扣料。绘制阶段的粒子和弹出文字所用的随机数未记录。
- 宿主不模拟弹出文字（`showItemText=false`）和粒子。
- 掉落速度取决于命中前的随机数状态，与砍树一轮的结论相同。

## 11. 文件

**JSON 格式**

`work/*.json` 使用 `lean4terria-session-v1`：

- `box_before`：框内活动格，`类型@frameX,frameY`。
- `ticks[]`，每帧字段：
  - `t`、`phase`、`keys`、`mouse_tile`、`craft_hover`、`playerInventory`、`selectedItem`
  - `pos`/`pos_bits`、`vel`、`direction`、`tileTarget`、`itemAnimation`、`itemTime`、`controlUseItem`、`mouseInterface`、`adjTile18`
  - `inventory`（Update 后）/ `inventory_after_draw`、`mouseItem` / `mouseItem_after_draw`
  - `availableRecipe`、`focusRecipe`、`stackSplit`、`stackDelay`、`superFastStack`
  - `tiles_changed`：与上一帧比较，[旧, 新]
  - `world_items_after_players` / `world_items`
  - `rng_draws_players_stage`
  - `extra`：箱子格或世界物品 0 的位置与速度

**`station_sweep.json`** 是 160 个采样点：`(position, adjTile18)`。

**脚本**

| 文件 | 内容 |
|---|---|
| `flow.py` | 最小流程 |
| `cases_craft.py` | 7 个制作场景 |
| `cases_bench.py` | 12 个工作台场景 |
| `station_range.py` | 制造站范围 |
| `cases_platform.py` | 4 个平台场景 |
| `chests_near.py` | 附近箱子 |
| `flowlib.py` / `craftlib.py` | 帧驱动 |
| `tools/build_host.py` | 宿主，op 52–77 |
| `il/*.il` | 本轮读过的 IL：`HoverOverCraftingItemButton`、`TryAllowingToCraftRecipe`、`CraftItem_GrantItem`、`CraftingRequests.*`、`Recipe.*`、`AdjTiles`、`dropItemCheck`、`DoDraw`、`PlaceThing_Tiles_BlockPlacementForAssortedThings` |

辅助探针：`probe_chest.py`、`flags_probe.py`、`terrain_probe.py`、`rng_probe.py`、`bisect_mouse.py`。

## 12. 未覆盖或需要留意

- **多人模式**：未覆盖（`netMode=0`）。`Consume` 和 `ConsumeItemsFrom` 在 `netMode=1` 时会走 `SendData` 分支。
- **前缀**：工作台和平台都没有前缀，未覆盖。
- **手柄路径**：未覆盖。手柄下制作前会先把鼠标物品塞回背包。
- **Shift / `superFastStack` 的 ×10 制作**：未覆盖。
- **工作台的纵向放置范围**：未单独测。规则与平台相同（`tileRangeY=3`）。
- **工作台放在平台上**：未测。平台是 `tileSolidTop`；原版的锚点判定按 `TileObjectData` 的 AnchorBottom 规则执行，这里没有采样。
