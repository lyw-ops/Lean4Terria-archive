# 箱子存档布局、附近制作取料与箱子交互（原版 1.4.5.8 Classic）

**测试条件**

- 本机 1.4.5.8 `TerrariaServer.exe` 在私有 Mono 宿主里运行，游戏程序集只读。
- 世界用 seed42 的只读副本 `source/seed42_small.wld`（权限 444，sha256 `910d73d8…75652`），每次运行另复制一份工作副本。
- 新建 Classic 本地玩家，背包里的物品都是测试夹具，不涉及任何真实角色。
- 前后核对源文件哈希不变。Steam 安装、真实世界和角色存档、仓库源码都没有改动，只写本目录。

```bash
/tmp/scratchpad/chest/run.sh
```

约 60 秒跑完，输出在 `work/`。连跑两遍：

- 结果数据逐字节一致；
- 只有两类内容不同：
  - 含“保存时间”的 `.wld` 哈希字段（`chest_*.chests.json`、`crosscheck_chest_case_wld.json` 里的 `sha256`）；
  - `ui_through_wall.json` 里夹具石柱的随机帧变体，来自 `WorldGen.genRand`，宿主没有给它播种。不影响任何判定。

上一轮的报告未移动，仍在 `/tmp/scratchpad/craft/REPORT.md`（sha256 `83ed2bcb…0034e`）。

## 0. 结论速览

| 问题 | 原版行为 |
|---|---|
| 箱子分段 | `i16 count`，然后每箱依次为 `i32 x, i32 y, string name, i32 maxItems`，再接 maxItems 个格子，每格 `i16 stack [+ i32 netID + u8 prefix]` |
| 保存时丢弃 | 2×2 格不是活动容器的箱子会被 `Chest.RemoveChest` 删掉，且不写入；属于 `ItemsThatShouldNotBeInInventory` 的物品写成空格；收藏标志不保存 |
| 附近制作范围 | `Vector2.Distance(player.position, (x·16+16, y·16+16)) ≤ 600`，用 float32 计算；= 600 算在内（非严格），> 600 不算 |
| 银行（猪猪等） | 不按距离判断，而是以玩家中心所在格为中心的 ±39 格正方形，扫描 29/97/463/491 的任何一格 |
| 不能取料的箱子 | 上锁的箱子（`Chest.IsLocked`）、别的玩家正打开着的箱子 |
| 能取料的箱子 | 梳妆台（88）没有锁的概念，算普通箱子；隔着实心方块也算，没有视线检查 |
| 收藏 | 箱子和背包里收藏的物品照样计数、照样被扣 |
| 扣料顺序 | 背包 0→57（主包、钱币行、弹药行），然后按 `_recipeChests` 顺序：已打开的容器 → 虚空袋 bank4 → 范围内银行 → 范围内箱子（按 `Main.chest` 下标） |
| 不重复 | 已打开的箱子不会再作为“附近箱子”加入；同一银行只加一次 |
| 开箱触达 | 光标格在 `IsInTileInteractionRange(Simple)` 内即可：横向 ±5、纵向 ±3 格（相对玩家碰撞盒）；梳妆台只认上排格；没有视线检查 |
| 自动关闭 | 每帧取箱子矩形（缩进 1 px）上离玩家中心最近的点，换算成格子后用同一范围判断；判断发生在本帧移动之前 |
| 锁箱 | 金锁箱带金钥匙右键：先解锁（帧 72→36，消耗钥匙），这一下不会打开；再右键才打开。生物群系箱在打败世纪之花前 `Unlock` 返回 false |

## 1. 箱子分段的二进制布局（`WorldFile.SaveChests` / `LoadChests`，文件版本 326）

分段从文件头指针表的第 3 个指针（`pointer[2]`）开始，到 `pointer[3]`（告示牌分段）为止。

```
i16  count                                   // 写入的箱子数
count × {
  i32  x                                     // 2×2 容器左上格
  i32  y
  str  name                                  // BinaryWriter.Write(string)：7 位变长字节数 + UTF-8
  i32  maxItems                              // 普通箱 40；读入后调用 Chest.Resize
  maxItems × {
    i16  stack                               // 0 = 空
    if stack > 0:  i32 netID, u8 prefix
  }
}
```

**`SaveChests` 的两遍循环**（IL 见 `il/WF.SaveChests.il`）

第一遍遍历 `Main.chest[0..7999]`：

- 检查 (x..x+1, y..y+1) 四格是否在世界内、是否 `active()`，类型是否满足 `Main.tileContainer`（21、88、467、470、475）。
- 任一格不满足就调用 `Chest.RemoveChest(i)`。这会直接删掉内存里的箱子，是保存的副作用。
- 通过的箱子计入 count（`conv.i2`）。

第二遍把非空的箱子依次写出。每一格：

- 物品为 null 或属于 `ItemID.Sets.ItemsThatShouldNotBeInInventory`：写 `i16 0`。该集合实测为 58、184、1734、1735、1867、1868、3453–3455、4143、5013、6135、6136。
- 否则若 stack < 0，先把 stack 改成 1。
- 写 `(short)stack`；stack > 0 时再写 type 和 prefix。
- 不写 `favorited`。

**`LoadChests`**

- 版本 < 294 时，count 之后还有一个全局的 `i16 itemsPerChest`，每箱也不带 maxItems。
- 每箱调用 `Chest.CreateWorldChest(i, x, y)`，读名字，读 maxItems 后 `Resize`。
- 每格先读 stack，然后按 stack 分三种情况：

| 情况 | 读入方式 |
|---|---|
| stack > 0 | `netDefaults(读 i32)`、`stack = s`、`Prefix(读 u8)` |
| stack < 0 | 同样读 type 和 prefix，但 stack 置为 1 |
| stack = 0 | 不读后续字节，`new Item()` |

- 文件格数多于 maxItems 时，多出的格子被跳过（仍然消费字节）。
- 读完后，坐标重复（`Point16`）的箱子只保留第一个，后面的 `RemoveChest`；count 之后到 8000 的全部清除。

**独立实现与核对**

`chestcodec.py` 只用标准库，可以解码成 JSON、重新编码、往返校验。

| 校验 | 结果 |
|---|---|
| seed42 原文件：174 个箱子，分段 [2920167, 2941711) 共 21,544 字节 | 重新编码与文件逐字节相同 |
| 修改并保存后的文件（21,559 字节） | 重新编码逐字节相同 |
| `crosscheck.py`：原版 `LoadChests` 后从运行中的 `Main.chest[]` 读回全部 174 个箱子、6,960 格（x、y、名字、maxItems、type、stack、prefix），与解码器比较 | 两份文件都是 0 处不同 |

- 全部箱子：`work/seed42_chests.json`（`lean4terria-wld-chests-v1`）
- 单个箱子逐字节注释的测试向量：`work/chest126_annotated.json`

**seed42 的箱子种类**

| 种类 | 数量 |
|---|---|
| tile 21（箱子） | 157 |
| tile 467 | 15 |
| 88（梳妆台） | 9 |
| 上锁 | 24：金锁箱 9（frameX 72）、生物群系箱 5、暗影箱 10 |

全表在 `work/seed42_chest_tiles.json`。名字都是空串，maxItems 都是 40。

## 2. 最小“修改 → 原版保存 → 重载”案例（`chest_save.py`）

**进程 1：在副本 `work/chest_case.wld` 上修改并保存**

1. 原生制作：玩家在 x 2055、地面 296，带 9 木材。用制作界面做一个工作台，第 10 根木材取自箱子 126（2054,323）的第 7 格，79→78。
2. 用原版 API 修改同一个箱子：
   - 名字改为 `"Lean测试"`（多字节 UTF-8）；
   - 第 8 格：`netDefaults(3509)`，再 `Prefix(15)`（返回 true）；
   - 第 9 格：`netDefaults(58)`（红心，属于不该进背包的物品）；
   - 第 0 格 `favorited = true`。
3. `WorldFile.SaveWorld(false,false,false)`。

**进程 2：新进程读入**

| 检查项 | 结果 |
|---|---|
| `loadFailed` | false |
| `_versionNumber` | 326 |
| `IsValidWorld` | true |
| `FindChest(2054,323)` | 126 |
| 名字 | `Lean测试` |
| 木材（第 7 格） | 78 |
| 第 8 格 | 3509，prefix 15 |
| 第 9 格（红心） | 空（保存时写成 0） |
| 第 0 格的收藏标志 | false（不保存） |

保存后，内存里的红心和收藏标志都还在：`SaveChests` 不改内存，只是不写。

**分段比较**

`work/chest_case_vs_baseline.diff.txt` 把这份文件与同样流程、但不点击也不改 API 的 `chest_baseline.wld` 比较：

- tile 分段逐字节相同；
- 箱子分段不同，按解码器只有箱子 126 变化；
- 其余 9 个分段相同；
- 文件头只有分段偏移、revision、`lastSaveUtcNow`、`cloudBGActive` 不同。

**其他**

- `.bak` 与源文件相同。
- 原版验证：

```bash
cd /tmp/scratchpad/chest && python3 verify_load.py work/chest_case.wld
```

输出 `VANILLA LOAD OK`。

## 3. 附近制作来源的资格与范围（`rules.py` → `work/rules.json`，直接调用）

**取料列表的构造**

收集入口是 `Recipe.CollectItemsToCraftWithFrom`：先 `CollectItems(inventory, 58)`，再调 `CollectItemsFromChests`。后者先清空 `_recipeChests`，再按以下顺序加入：

1. `player.chest != -1`：加入 `GetCurrentContainer()`（箱子或 bank1–4）。
2. 若 `useVoidBag()`（背包 0–57 里有 4131）且 `chest != -5`：加入 `bank4`。
3. 若 `Player.Settings.CraftFromNearbyChests`：
   - `GetBanksInRangeOf(player, 0)`：列表里还没有的才加；
   - `GetChestsInRangeOf(position, 0)`：跳过 `IsLockedOrInUse()` 为真的。

**`IsLockedOrInUse`**

- `bankChest` 为真时返回 false；
- 否则若 `IsPlayerInChest(index)` 为真（任何活动玩家的 `chest == index`），返回真；
- 否则返回 `IsLocked(x,y)`：

| tile | 上锁条件 |
|---|---|
| 21 | frameX 落在 72–106、144–178、828–1006、1296–1330、1368–1402、1440–1474 之一 |
| 467 | frameX/36 == 13 |
| 88（梳妆台）及其他 | 永远不上锁 |

**实测场景**

地牢房间，站位 x 3213、地面 604，`position = (51408, 9622)`。附近有：

- 上锁箱 5、6、8；
- 梳妆台 21（同屋）和 24（另一屋，隔着实心砖）。

| 状态 | `_recipeChests`（按顺序） |
|---|---|
| 初始 | 21, 24（锁箱不在；24 隔墙也在） |
| `Chest.Unlock(8)` | 返回 false（生物群系箱需要打败世纪之花） |
| 夹具 `NPC.downedPlantBoss = true` 后再 `Unlock(8)` | 返回 true，列表变为 8, 21, 24 |
| `player.chest = 21` | 21, 8, 24（21 排第一，不再出现第二次） |
| 玩家 2 处于活动状态且 `chest = 24` | 8, 21（24 视为使用中） |
| 背包放虚空袋 4131 | −5, 21, 24 |
| 再放猪猪存钱罐（原始写格夹具，见第 6 节） | −5, −2, 21, 24 |
| 再打开梳妆台 21 | 21, −5, −2, 24 |
| `chest = −2`（打开猪猪存钱罐）且存钱罐在范围内 | −2, −5, 21, 24（银行只出现一次） |
| `chest = −5`（打开虚空金库） | −5, −2, 21, 24（虚空袋不再追加） |
| 背包里同时有 4131 和 5325 | 仍有 −5（`useVoidBag` 只看 4131；5325 只阻止“范围内的虚空金库”通过 `ContainerIndexToPlayerBank(-5)` 加入） |

**600 px 边界**

- 用梳妆台 24，中心 (51184, 10176)。
- 宿主写 `player.position`，再调 `CollectItemsFromChests`。
- `Vector2.Distance` 用 float32 相减、相乘、相加，再开方后转回 float32。
- 判定是 `distance > 600 → 跳过`。

| position | 精确距离 | float32 距离 | 是否计入 |
|---|---|---|---|
| (50824, 9696) | 600 | 600 | 是 |
| x − 1/256 | 600.00234 | 600.00232 | 否 |
| (51184, 9576) | 600 | 600 | 是 |
| (51184 + 48/256, 9576) | 600.0000293 | 600（float32 舍入） | 是 |
| (51184 + 64/256, 9576) | 600.0000521 | 600.0000610 | 否 |
| (51184, 9576 − 1/512) | 600.00195 | 600.00195 | 否 |

`rules.py` 的 `vdist()` 用 Python 模拟 float32，17 个点的预测全部与原版一致。

**银行范围**

- 半径 `r = (int)(600/16 + 2) = 39`。
- 区域是以 `player.Center` 所在格为中心的 (2r+1)² 正方形。
- 逐格查 tile：29 → bank，97 → bank2，463 → bank3，491 → bank4（背包里有 5325 时不算）。另外还查一遍会移动的容器射弹（`TryGetContainerIndex`）。
- 实测存钱罐占 (3223..3224, 603)：玩家中心格 x 在 3184…3263 时计入，正好是 3223−39 到 3224+39。

## 4. 扣料顺序与同箱不重复（`consume.py` → `work/consume_order.json`，原生 76 帧）

**夹具**（物品都用原版 API 写入）

- 背包：第 20 格（主包）2 木材，标为收藏；第 51 格（钱币行）1；第 56 格（弹药行）1；虚空袋 4131。
- bank4 的第 5 格：1。
- 猪猪存钱罐 bank 第 0 格：1，存钱罐方块在范围内。
- 梳妆台 21：2，标为收藏。用原生右键打开。
- 箱子 8：3，夹具解锁。
- 梳妆台 24：1。
- 锁箱 6：5，保持上锁。

钱币行和弹药行放木材在 UI 里做不到，这里只用来验证扣料的格子顺序。

**结果**

`_recipeChests = [21, −5, −2, 8, 24]`。

| 帧 | 操作 | 各来源木材变化 |
|---|---|---|
| t12 | 右键梳妆台 | `chest=21`，背包自动打开 |
| t23 | 制作工作台（10） | 背包 20 号 2→0 → 51 号 1→0 → 56 号 1→0 → 梳妆台 21 2→0 → bank4 1→0 → 存钱罐 1→0 → 箱子 8 3→1；梳妆台 24 和锁箱 6 不动 |
| t27 / t28 | 关背包 | 工作台回到背包；下一帧绘制层把 `chest` 置为 −1 |
| t35 | 再次右键 | 重新打开梳妆台 |
| t42 | 制作木平台 | 箱子 8：1→0 |
| t46 | 再做木平台 | 梳妆台 24：1→0 |
| 之后 | — | 列表里没有木平台了：只剩锁箱 6 有木材 |

**结论**

- 收藏的物品照样被扣。
- 打开着的梳妆台 21 同时也在范围内，但只被扣一次。
- 扣光的格子变成 `new Item()`，收藏标志随之消失。

**扣料的代码路径**

```
CraftingRequests.CraftItem
  → chests = Recipe._recipeChests（上一次 UpdateRecipeList 时构造）
  → CraftLocally
  → 对每个材料：Consume(entry, chests, null, true)
       → ConsumeItemsFrom(inventory, 58, …)
       → foreach chest in chests: ConsumeItemsFrom(chest.item, chest.maxItems, …, bankChest ? −1 : index)
```

`ConsumeItemsFrom` 按格子顺序处理：

- 匹配用 `RequiredItemEntry.Matches`，支持配方物品组；
- 格内 stack > 剩余需求时，扣掉需求数后结束；
- 否则把剩余需求减去 stack，这一格变空；
- 不检查 `favorited`。

## 5. 开箱、自动关闭、锁箱与障碍（`ui.py` → `work/ui_*.json`，原生）

**开箱**

```
Player.Update → LookForTileInteractions
  → 光标格（tileTarget）在 IsInTileInteractionRange(Simple, 0) 内
  → TileInteractionsCheck → TileInteractionsUse
```

`TileInteractionsUse` 要求 `tileInteractAttempted`，即 `controlUseTile` 为真且上一帧已松开（`releaseUseTile`）。

- **梳妆台**：只有点上排格（frameY = 0）才打开，左上格 = `x − (frameX/18)%3`。
- **箱子**：通过 `FindChest` 找到后 `OpenChest`，同时打开背包（`playerInventory = true`）。

**开箱范围扫描**（`ui_open_sweep.json`：每个采样点先空闲 1 帧，再右键 1 帧）

| 光标格 | 能打开的 position.x |
|---|---|
| 左上格 (3218,602) | 51390 … 51582 |
| 右上格 (3220,602) | 一直到 51614 |

规则就是第 0 节的 ±5 格；点更远的那一格可以多够到 2 格。

**`walk_away`**

- t12 打开。
- 按住 Left 向左走：t39 位置 51387.762 时仍然打开着，t40 才关闭（`chest=-1`），因为判断用的是本帧移动之前的位置。
- 按 `HandleBeingInChestRange` 的规则（直接扫描见 `rules.json` 的 `autoclose`）：
  - 梳妆台 21 在 y=9622 时，保持打开的 position.x 为 51390…51614；
  - 箱子 8 为 51150…51358；
  - 纵向两者都是 9544…9710。
- 关闭条件：箱子矩形先 `Inflate(-1,-1)`，取离玩家中心最近的点，换算成格子（`(int)(v/16)`）后做 `IsInTileInteractionRange(Simple, 0)`。容器格子不再活动时也会关闭。
- 关背包时，原版在绘制层 `DrawInterface_26_InterfaceLogic3` 把 `chest` 置为 −1；宿主已按此模拟，见第 6 节。

**`through_wall`**

- 夹具：在玩家和梳妆台之间放一根石柱，`WorldGen.PlaceTile(3217, 599..603, 1)`。
- 右键照样打开。开箱和附近取料都没有视线检查。

**`locked_gold`**

玩家在 x 3236、地面 630，对着金锁箱 13（3242,629）：

| 帧 | 操作 | 结果 |
|---|---|---|
| — | 无钥匙右键 | 没有反应 |
| t18 | 第 5 格放金钥匙 327 | — |
| t19 | 右键 | 解锁，frameX 72→36，钥匙被消耗；`chest` 仍为 −1 |
| t25 | 再右键 | 打开（`chest=13`） |

**`locked_biome`**

右键生物群系锁箱 8，没有钥匙，一直不打开。

## 6. 模拟点与夹具（明确标出）

**沿用上一轮**

`Session` 的帧顺序和绘制侧模拟，见 craft/REPORT.md 第 1 节。

**本轮新增的客户端补件**

| 补件 | 原因 |
|---|---|
| `Main.BestiaryUI` 设为一个仅供引用比较的未初始化对象（宿主 op 80） | 服务器端不创建它；为 null 时，`LookForTileInteractions` 里的 `InGameUI.CurrentState(null) == BestiaryUI(null)` 会直接返回，右键交互永远不发生 |
| 每帧调用原版 `Main.DrawInterface_26_InterfaceLogic3()` | 关背包时 `chest` 由它置为 −1 |

上一轮 craft/ 的场景没有右键交互，不受这两项影响。

**宿主新增 op**

| op | 用途 |
|---|---|
| 78 `REGSETF` | 写对象字段，用于名字、stack、收藏 |
| 79 `CHESTLIST` | 读 `_recipeChests` |
| 80 `UNINIT` | 创建上面的占位对象 |

**测试夹具**

- 传送 `player.position`。
- 物品写入：`netDefaults` 加字段写入。
- `NPC.downedPlantBoss = true`；`Chest.Unlock`。
- 石柱：`WorldGen.PlaceTile`。
- 猪猪存钱罐用 op 2 直接写入两格 (3223..3224, 603)，原有墙随之丢失。原因：宿主里 `WorldGen.PlaceObject` / `PlaceTile` 都没能放下 tile 29，原因未查。
- 第二个玩家：`player2 chest = 24`。

**直接调用的部分**

`rules.json` 中的资格、600 px、银行范围和自动关闭扫描都是直接调用：

- `Recipe.CollectItemsFromChests`
- `Player.HandleBeingInChestRange`

`consume_order` 和 `ui_*` 是原生帧。

## 7. 文件

| 文件 | 内容 |
|---|---|
| `chestcodec.py` | 独立解码、编码、往返校验 |
| `annotate.py` | 单箱字节注释 |
| `crosscheck.py` | 原版读入与解码器对照 |
| `chest_save.py` | 修改 → 保存 → 重载，`--baseline` 为对照组 |
| `verify_load.py` / `wlddiff.py` | 沿用 save/ 的原版加载验证和分段比较 |
| `rules.py` | 资格、范围、银行、自动关闭 |
| `consume.py` | 原生扣料顺序 |
| `ui.py` | 开箱、走远关闭、隔墙、锁箱、开箱扫描 |
| `dungeon.py` | 地牢场景夹具 |
| `probe_chesttiles.py` | 箱子种类与锁 |
| `terrain.py` | ASCII 地形图 |
| `il/` | 本轮读过的 IL：`SaveChests`、`LoadChests`、`NearbyChests.*`、`Chest.IsLocked*`、`Chest.Unlock`、`CraftingRequests.Consume*`、`Recipe.Collect*`、`Player.HandleBeingInChestRange`、`IsInInteractionRangeToMultiTileHitbox`、`LookForTileInteractions`、`TileInteractionsUse`、`Main.DrawInterface_26_InterfaceLogic3` |
| `work/` | 全部 JSON 和日志 |

## 8. 未覆盖

- **多人模式**：`netMode=1` 时，`ConsumeItemsFrom` 对银行或打开的箱子有断言，并发送 `SendData(32)`；客户端经 `CraftViaRequest` 向服务器请求。
- **会移动的容器射弹**：飞猪、钱币槽，未实测。
- **虚空金库方块（491）在范围内与 5325 的组合**：只读了 IL，没有实测。
- **背包里收藏的物品不能被快速堆叠进箱子**：属于 UI 规则，未覆盖。
- **箱子 UI 的放入、取出、快速堆叠、改名按钮等界面操作**：未做。按要求优先交付了二进制和范围、资格规则，UI 只做了开、关和锁。下一步可以继续这部分。
