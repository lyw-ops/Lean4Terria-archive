# 交接：世界箱与梳妆台的放置、运行时索引、铜镐拆除和支撑保护（原版 1.4.5.8 Classic）

本轮在仓库里只新增了一个文件：[Lean4Terria/OriginalChestMining.lean](../../../Lean4Terria/OriginalChestMining.lean)。其他共享源码都没有改，接入方式写在第 5 节，供合并参考。原版采集只在本目录下的私有副本上进行：每个场景单独的 `Program.SavePath`，`TMPDIR=native/home`，世界文件是 `native/work/` 下的副本。Steam 安装和真实存档只读，两次完整采集后，真实存档目录里都没有新文件（`native/work/real-saves-check.txt`）。

## 1. 验收结果

| 项目 | 结果 |
|---|---|
| Lean 逐帧重放 | 21 条原版 `Player.Update` 轨迹共 **1,194/1,194 帧**一致（`results.txt`）。每帧核对：方块类型和容器帧、`FindChest`（两处位置）、`FindEmptyChest`、`player.chest`、击打缓存（按最近顺序比较格子、伤害和存活时间）、新世界物品的槽位/物品/`Float32` 位置位/速度位，以及抽样次数（模块抽样数加轨迹的固定基线，必须等于原版计数） |
| 反例对照 | 故意把箱子掉落改到左上角，左上格被挖的 2 帧立即报错 |
| 原版存档重开 | 放箱子 174、175，175 放入前缀 1 的铜短剑、前缀 38 的铜斧和 5 木材，再挖掉 174，然后 `SaveWorld`。新进程读回：175 号变成 **174 号**，因为原版读档会压缩空位；内容和前缀都在，下一个空位是 175（`native/work/chest2_save_reopen_reload.json`） |
| Lean 读写 | `SaveCheck.lean` 用 `OriginalWorld.decodeArchive`/`readChests` 读原版存档，结果与原版读回一致。随后用 `place` 新增一个箱子，经 `Archive.encode` 写出；再用 `destroy` 删掉它（留下空位标记）后写出。两份文件都由**原版新进程**读回核对：槽位、空位和前缀物品都一致（`save-results.txt`、`native/work/lean_save_verify.json`） |
| 接入示例 | [lean/Integration.lean](lean/Integration.lean) 对当前 `OriginalSession` 编译通过（`integration-check.txt`），但没有在游戏里运行过 |
| 可重跑 | `native/run.sh` 连跑两遍，23 个输出文件的 sha256 逐个相同（`native/work/determinism.txt`） |

## 2. 原版行为（IL 与原生帧一致）

| 主题 | 原版 |
|---|---|
| 放置 | `PlaceThing` → `TileObject.Place` → `Chest.AfterPlacement_Hook` → `FindEmptyChest(左上)` → `CreateWorldChest`（40 个空格，名字为空）。箱子以鼠标格为左下角；梳妆台以鼠标格为下排中间格 |
| 放置支撑 | 箱子实测：土、底部斜坡、平台可以放；空、半砖、上斜坡、被促动、工作台（桌子）都不行（`native/work/chest_place_on_*.json`）。这和护卫熔炉的实心锚点相同，只是不接受桌子 |
| 运行时索引 | `Main.chest` 共 8000 格。`LoadChests` 按文件顺序占 0…n−1；`FindEmptyChest` 在该左上角已有箱子时返回 −1，否则取最小空格。seed42 首个空格是 174；连放两个得到 174、175；拆掉 174 后再放，**复用 174** |
| 挖空箱 | 每击 35 伤害，3 击。每次有伤害的击打 `AddDamage` 抽 1 次样。第 3 击时 `KillTile` 先调用 `CheckTileBreakability2_ShouldTileSurvive`：它在左上角执行 `DestroyChest`（槽位置空，打开中的本地玩家 `chest = -1`），再清掉这一格；然后 `SquareTileFrame` 依次检查邻格，第一个完好的格子触发 `CheckChest`，由它删除其余格子 |
| 掉落 | 只有一件，`NewItem(i·16, j·16, 32, 32)`，矩形取**触发检查的那一格**（与个人储物家具相同），之后没有重框。物品按 `GetItemDrop_Chests`：`frameX/36` 是样式，tile 21 的 52 项和 tile 467 的 1+37 项已从 switch 跳转表解码；梳妆台用 `GetItemDrop_Dressers`，样式 0 掉落 334 |
| 锁着的金箱 / 467 沙漠锁箱 | 空的都能挖掉，分别掉落 306 和 4712。锁不参与 `CanKillTile` |
| 满箱 | `CanKillTile` → `CanDestroyChest` 为假，伤害为 0：不抽样，不记入击打缓存，箱子不动。锁箱、梳妆台、467 都一样 |
| 保护支撑 | 上方是 21/88/467 的格子，`CanKillTile` 拒绝（伤害为 0），空箱和满箱都一样。`CheckChest` 因支撑缺失而毁坏时，还要求箱子为空；梳妆台（`Check3x2`）使用 `SolidTileAllowBottomSlope` |
| 存档 | `SaveChests` 按索引顺序写出非空槽，四格不是容器的记录会被删掉 |

## 3. 运行时索引接口（与原版稀疏数组等价）

`State.chests : Array Chest` 直接充当 `Main.chest`。空槽用 `OriginalChestMining.vacant` 表示（`x = y = −1`，没有物品），所以已有的 `OpenStorage.chest i`、`OriginalCrafting.Source.chest i` 不用改类型。

| 原版 | Lean |
|---|---|
| `LoadChests` | `ofRecords (← archive.readChests)`：文件第 k 条记录即槽 k |
| `FindChest(x, y)` | `findChest chests x y`（跳过空槽） |
| `FindEmptyChest(x, y)` | `firstFree chests x y`：该左上角已有箱子返回 `none`；否则取最小空槽；数组尾部之后视为空，上限 8000 |
| `CreateWorldChest` | `create chests i x y`（必要时用空槽补长数组） |
| `CanDestroyChest` / `DestroyChest` | `canDestroy` / `destroy`：满箱返回 `none`；空箱返回 `(更新后的数组, 释放的槽)` |
| `SaveChests` | `Archive.encode terrain (some state.chests)`：现有的 `writeChestSection` 已经按顺序丢掉没有容器方块的记录，空槽（−1）自然被丢掉，所以不用改 F5 |

- **删除**：`DestroyChest` 只在本地玩家正打开这个槽时关箱。`World.freed` 给出被释放的槽，Session 对 `openStorage = .chest i` 且 `i ∈ freed` 的情况置为 `none`（`Integration.closeFreed`）。箱盖动画计数也按索引保存（`OriginalChests.updateLids`），删除时应丢掉该索引的计数器，因为原版新放的箱子是关着的。
- **复用**：新箱子总是取最小空槽。旧槽在删除时已经关箱，所以不会出现打开状态指向新箱子的情况。
- **制作取料**：原版 `Recipe.CollectItemsFromChests` 按槽号顺序扫描非空槽，空槽跳过。现在的 `OriginalChests.craftingSources` 会把空槽也算进候选，但距离判断以 (−1,−1) 为中心，实际不会选中；空槽里也没有物品。合并时建议在 `craftingSources` 和 `atTarget` 中显式加一句 `!OriginalChestMining.isVacant chest`。
- **存档重开**：重开后原版会压缩索引（例如 175 变成 174），运行时索引不能跨存档保存。重开后打开状态本来就会清空，Lean 用 `ofRecords` 重建，行为与原版相同。

## 4. 最小调用顺序（接进 Session 和 Placement）

1. `State.step` 照旧：范围过滤 `openStorage`、更新虚空袋锁存、移动、拾取。
2. `useSelected`：
   - 手持容器物品（`OriginalChestMining.placeFor item` 不为 `none`）：调用 `placeContainer` → `OriginalChestMining.place`，更新地形、`State.chests`、物品时序和被用掉的物品。
   - 手持铜镐：调用 `useCopperPick` → `OriginalChestMining.advance`。容器在这里处理，其他格子交给 `OriginalBankMining.advance`。然后调用 `closeFreed`。
3. 世界物品更新照旧。按 F5 时直接把 `state.chests` 交给 `Archive.encode`。

[lean/Integration.lean](lean/Integration.lean) 里有这三段的完整代码。私有的 `trackTerrain` 和 `adoptTerrain` 以参数传入，合并到 `OriginalSession.lean` 后直接调用即可。`OriginalPlacement` 不需要修改：容器放置自带锚点检查（`anchors`），以及 `place` 里的时序和扣物品逻辑。

## 5. 剩余边界

- 梳妆台和 467 的放置只在土地上采集过，锚点规则按箱子推断。梳妆台的衣柜界面（下排）和改名、快速堆叠、宝箱怪、多人同步都没有接。8000 上限只按逻辑实现，没有实测。
- 放置时会切掉可切割植物，但没有像个人储物家具那样处理半个碎石堆（`cutRockPile`），也没有测与玩家重叠时的放置。
- 原版会在 `HitTile` 缓冲槽写入 0 伤害的坐标，但不进 `order`。Lean 没有模拟这一点，对行为没有影响。
- 随机数：桌面客户端每次可闻的挖掘音效多抽 2 次，屏幕内粉尘也会抽样，模块不处理（同 `OriginalBankMining`）。轨迹里每帧固定基线是 5 次（这个夹具的 `Update` 前段），已在重放中核对。
- 物品到样式的映射：多个样式共用一个物品时（如锁/未锁），只从未锁样式映射；锁箱本来就没有可放置的物品。

## 6. 重跑

```bash
.lake/original-chest-placement/1.4.5.8/replay.sh            # 用已保存的采集：逐帧重放 + Lean 读写 + 原版读回核对 + 接入编译
.lake/original-chest-placement/1.4.5.8/replay.sh --native   # 先重跑原版采集（约 3 分钟）
```

`replay.sh` 用仓库现有的 `.lake/build` oleans 编译本模块和 harness，只读使用，不执行仓库的 lake build。

## 7. 文件

| 路径 | 内容 |
|---|---|
| `native/chest_capture.py` | 放置、索引、空箱/满箱/锁箱、挖土、打开中被拆、放置支撑矩阵（16 条） |
| `native/chest_capture2.py` | 梳妆台、467、沙漠锁箱、存档重开（5 条加读回） |
| `native/verify_lean_saves.py` | 原版读回 Lean 写出的两份世界 |
| `native/il/` | `W.CheckChest`、`W.Check3x2`、`Chest.*`、`WF.LoadChests`/`SaveChests`、`W.CheckTileBreakability*`、`W.GetItemDrop_*`、`W.CanKillTile` |
| `native/work/chest_item_tables.json` | 从 switch 跳转表解码的样式→物品表 |
| `fixture/` | 重放夹具 |
| `lean/ChestReplay.lean`、`SaveCheck.lean`、`Integration.lean` | 两个 harness 和接入示例 |
| `results.txt`、`save-results.txt`、`integration-check.txt` | 结果 |
