# 普通方块放置的原生轨迹（原版 1.4.5.8）

**测试条件**

- 本机 1.4.5.8 专服程序集完整加载 seed42 的 `.wld` 副本。
- 本地 Classic 玩家：出生点 (33630, 4870)，生命 100/100，无装备。背包 0 号格放一叠土块（物品 2）或石块（物品 3），并选中这一格。
- 每帧走真实的 `Player.Update(1)`，路径为 `ItemCheckWrapped` → `ItemCheck` → `ItemCheck_OwnerOnlyCode` → `PlaceThing` → `PlaceThing_Tiles` → `WorldGen.PlaceTile`。

**结果概况**

- 共 21 个场景、821 帧。
- 在另一个进程里重跑，结果逐字节一致。
- 世界副本的哈希前后不变。
- Steam 安装、真实存档和仓库源码都是只读。

## 1. 每帧做法

宿主每帧按顺序执行：

1. `Main.SwapRandom("UpdatePlayers")`
2. 设置 `controlUseItem`，以及鼠标坐标：`Main.screenPosition = (0,0)`，`mouseX/Y` 指向目标格中心。
3. `Main.player[1].Update(1)`
4. 读取快照：玩家、背包、目标周围的格子（含 frameNumber 和墙）、Players 随机数流的 `SeedArray`、世界物品。
5. `Main.SwapRandom("UpdateItems")`
6. `Main.instance.UpdateWorld_Items()`

`Player.tileTargetX/Y` 由 `Update` 根据鼠标位置重新计算，快照里的值与目标格一致。

客户端初始化沿用拾取那一轮的做法：

- 补建成就管理器和视图矩阵。
- 打开 `isControlledByFilm`，让宿主注入的按键不被输入系统覆盖。
- 关闭 `showItemText`。

本轮另外补了一步：开始前先按客户端 `GetScreenDrawArea` 的流程，用 `Reframe` 把分区 (10,1) 和 (10,2) 框架化一遍。这一步用的是主 `Main.rand`（种子 1），不是任何 SwapRandom 流。不做这一步的对照组（`*_unframed`）结果完全相同。

## 2. 一次放置的先后顺序（读自 IL，与实测一致）

1. `ItemCheck` 先把 `itemAnimation` 和 `itemTime` 各递减 1。按下键时如果没有正在进行的挥动，就开始新挥动：`itemAnimation = itemAnimationMax = 15`，这一帧内又减到 14。
2. `ItemCheck_OwnerOnlyCode` → `PlaceThing`。`noBuilding` 为真时直接返回。
3. `PlaceThing_Tiles` 的条件：
   - 持有物的 `createTile ≥ 0`；
   - 目标在触达范围内：`IsInTileInteractionRange(目标, Simple, tileBoost + blockRange)`；
   - `SmartCursorHelper.TileTargetDesired()`；
   - 目标格没有活动方块，或者属于可替换、可转化的情况；
   - `ItemTimeIsZero`、`itemAnimation > 0`、`controlUseItem` 同时成立。

   方块互换（`TileReplacementEnabled`）在这一步之前处理。目标是草方块、背包里又没有镐时，没有任何效果（`occupied_solid` 场景）。
4. `PlaceThing_Tiles_TryPlacing`：
   - 先依次检查 `TileObject.CanPlace`、`BlockPlacementIfOverPlayers` 和若干重复物件的过滤；最后一项只针对 138、235、387、476、484、664、711–716 这些大型物件，土和石不受影响。
   - 然后进入 `BlockPlacementForAssortedThings`，按下面的支撑和碎草规则判定。
5. `PlaceIt` → `WorldGen.PlaceTile`。实心方块要求 `Collision.EmptyTile(x, y, true)`：任何活着的玩家或 NPC 的碰撞框与这一格的 16×16 区域严格相交，放置就失败。
6. `PlaceTile` 成功后：
   - `ApplyItemTime(item, tileSpeed)`，`itemTime = useTime × tileSpeed = 10`；
   - 依次执行 `UnslopeForSolids`（相邻斜坡或半砖可能被还原）、`KillGrassForSolids`、`AutoPaintAndActuate`；
   - `PlaceTile` 内部调用 `SquareTileFrame` 重新框架化。
7. 回到 `ItemCheck` 的 `OwnerOnlyCode` 之后：
   - 若 `itemTimeMax ≠ 0`、`itemTime == itemTimeMax`、物品可消耗、且 `SkipItemConsumption` 为假，堆叠 −1。实际上就是 `ApplyItemTime` 刚把 itemTime 设成 10 的同一帧。
   - 堆叠降到 0 时，令 `itemTime = itemAnimation`。
   - 之后某帧 `itemAnimation == 0` 且物品已空，调用 `TurnToAir`，格子变为物品 0。

## 3. 支撑规则（`BlockPlacementForAssortedThings` 的通用分支）

按右、左、下、上四个相邻格依次检查。任一格满足“活动方块且属于 `tileSolid`、`IsBeam`、`tileRope` 或类型 314（矿车轨道）”，**或者该相邻格有墙（wall > 0）**，就可以放置。四个都不满足时，看目标格自身：有墙也可以放置。矮草这类非实心植物本身不算支撑。

**背景墙可以提供支撑**，目标格自身的墙和相邻格的墙都算，已实测。

## 4. 场景结果

物品数据：土块（物品 2）和石块（物品 3）都是 `createTile` 0/1，`tileBoost` 0，`useTime` 10，`useAnimation` 15，`autoReuse` 为真，可消耗，`useStyle` 1。玩家的 `tileSpeed` 为 1，`blockRange` 为 0。触达范围是 x 2096–2108、y 301–309 的矩形。

| 场景 | 目标 | 结果 | 物品格 | 第 1 帧 anim/time |
|---|---|---|---|---|
| `supported_dirt` | (2100,308)，空格，右侧是半砖草 | t1 放下土（type 0，坡面 0） | 20 → 19 | 14 / 10 |
| `supported_stone` | 同一格 | t1 放下石（type 1） | 20 → 19 | 14 / 10 |
| `unsupported_air` | (2098,303)，四邻无实心块、无墙 | 不放置 | 20 | 14 / 0 |
| `out_of_range_x` | (2095,309)，左侧有支撑 | 不放置（x 越界） | 20 | 14 / 0 |
| `edge_in_bottom` | (2099,309)，最下一行，下方是斜坡 2/2 | t1 放下；**下方 (2099,310) 的斜坡被还原为 0** | 20 → 19 | 14 / 10 |
| `edge_out_bottom` | (2096,310)，比范围低一行 | 不放置 | 20 | 14 / 0 |
| `edge_in_top_wall` | (2105,301)，最上一行，靠自身的天然墙支撑 | t1 放下 | 20 → 19 | 14 / 10 |
| `edge_out_top_wall` | (2105,300)，比范围高一行 | 不放置 | 20 | 14 / 0 |
| `body_blocks_2102_306` | 玩家身体内，下方有支撑 | 不放置（`EmptyTile` 失败） | 20 | 14 / 0 |
| `body_blocks_2101_306` | 与玩家碰撞框重叠 2 像素 | 不放置 | 20 | 14 / 0 |
| `short_grass_free` | (2104,306) 有矮草 3，不在身体内 | 同一帧内先 `KillTile` 掉矮草，再放下土 | 20 → 19 | 14 / 10 |
| `short_grass_under_body` | (2103,306) 有矮草，与身体重叠 | **矮草被清掉，但土没放下、没有消耗** | 20 | 14 / 0 |
| `occupied_solid` | (2104,307) 是草方块 | 不放置 | 20 | 14 / 0 |
| `hold_chain_left` | 按住，鼠标每 12 帧左移一格 | t1、13、25、37、49 各放一块 | 20 → 15 | 放置帧 itemTime 都是 10 |
| `hold_drag_every_tick_wall_backed` | 有墙的区域，按住，鼠标每帧换一格 | t1、11、22、32、43、53 | 30 → 24 | 见下文 |
| `hold_same_cell` | 按住同一格 | 只在 t1 放一次；第 15 帧自动重新挥动，格子已被占，不放置也不消耗 | 20 → 19 | 挥动周期 15 |
| `stack_to_zero_then_repress` | 堆叠只有 2，按住链式放置 | t1、t13 放下。t13 堆叠变 0，同时 `itemTime = itemAnimation = 2`；t15 animation 归零，格子变为物品 0。松开 10 帧后再按 20 帧：没有挥动，不放置 | 2 → 0 → 空 | — |
| `tap_release_tap` | 只按 1 帧的点击 | t1 放下。t5 的点击时 itemTime 还剩 6，没有效果，也没有开始新挥动。t26 和 t47 的点击各开始一次新挥动，并在按下的那一帧放下 | 5 → 2 | 每次放置都是 14 / 10 |
| `idle_then_place` | 先空闲 5 帧再按 | t6 放下 | 20 → 19 | 14 / 10 |
| `wall_on_target` | 在不受支撑的格子里放一面土墙 2 | t1 放下 | 20 → 19 | 14 / 10 |
| `wall_on_neighbour` | 只在右邻格放土墙 | t1 放下 | 20 → 19 | 14 / 10 |

**按住连续放置的间隔是 10 帧**。放置那一帧 itemTime 设为 10，第 10 帧后又回到 0，就能再放。`hold_drag` 里有两处出现 11 帧间隔（t11→t22 和 t32→t43），原因是鼠标在 t21、t41、t42 正好扫到已经放过的格子，不是放置节奏本身。挥动动画按 15 帧自动重复，与放置节奏相互独立。

**坡面与形状**：新放的方块都是 slope 0、非半砖。唯一一次形状变化来自 `PlaceIt_UnslopeForSolids`：在 (2099,309) 放置时，把下方的 (2099,310) 从斜坡 2 还原成了 0。

## 5. 随机数调用（"UpdatePlayers" 流，逐帧精确计数）

**计数方法**：每帧读出流的 56 项 `SeedArray`，在 Python 里按 `UnifiedRandom.InternalSample` 的公式逐步推进，数出抽取次数。这条流在第一次调用 `SwapRandom` 时新建，`inext` 从 0 开始，由程序跟踪。

| 情况 | 本帧玩家更新的抽取次数 |
|---|---|
| 普通一帧（空闲、按住但没放、挥动中） | 3 |
| 出生后第一次 `Player.Update`，与是否按键无关（`idle_then_place` 第 1 帧也是 5） | 3 + 2 = 5 |
| 普通放置（`SquareTileFrame` 重新抽取被放格子的 frameNumber） | 3 + 1 = 4 |
| 放置石块（相邻半砖也被重新框架化，但没有抽取） | 3 + 1 |
| 矮草被 `KillTile` 后再放置 | +1 放置，另 +3 来自矮草清除 |
| 矮草被清除但放置失败 | +3 |
| 放置时把相邻斜坡还原 | 本帧 +5（第 1 帧共 10），相邻格也被重新框架化 |

随机变体：放下的方块会从这条流中抽取 `frameNumber`，所以它的帧变体取决于流的当前状态。每一帧的 frameNumber 和 frameX/Y 都记录在 `place_traces.json` 里。

## 6. 文件

全部在 `/tmp/scratchpad/place/`：

- `place_traces.json`（与 `place_traces_final.json` 相同）：每个场景的逐帧完整记录。每帧包括：
  - 玩家：位置和速度（含原始位）、`tileTargetX/Y`、`controlUseItem`、`releaseUseItem`、`itemAnimation`、`itemAnimationMax`、`itemTime`、`itemTimeMax`、`toolTime`、方向。
  - 0 号格和非空背包格。
  - 目标周围所有格子：类型、激活、坡面、半砖、frameX/Y、frameNumber、墙、wallFrame。
  - 本帧的随机数抽取次数和世界物品。
- `csv/<场景>.csv`：逐帧扁平表。列包括：
  - 目标格的占用类型、坡面、半砖、帧和墙；
  - 0 号格的类型和数量，以及 `consumed`；
  - `itemAnimation` 和 `itemTime`；
  - 本帧随机数抽取次数；
  - 本帧发生变化的格子。
- `summary.json`：每个场景的放置帧、结束时的 0 号格和格子变化。
- `place_traces_unframed.json` 和 `placerun_unframed.log`：未做分区框架化的对照组，结论相同。
- 脚本：
  - `placerun.py`（场景定义）
  - `placelib.py`（随机数读取和 `InternalSample` 回放）
  - `reach.py`（触达范围扫描）
  - `framerun.py`、`droplib.py`、`minelib.py`、`framelib.py`
- 宿主：`tools/build_host.py` 新增两个读写口：
  - `SETWALL`（63），写入墙；
  - 目标 9（`Main.rand` 对象），用于读取 `SeedArray`。
- `il/`：本轮读过的 `PlaceThing*`、`WorldGen.PlaceTile` 等 IL。

## 7. 没覆盖的部分

- 背包 0 号格直接给的是一叠方块，没有先用铜镐挖出来再切换选中格。物品类型和数量语义与挖来的相同。
- 智能光标、手柄、方块互换（持镐替换已有方块）、平台、绳子、火把等特殊放置分支没有覆盖。
- 墙的放置（`PlaceThing_Walls`）没有覆盖。本轮只验证了墙作为支撑的作用。
- 放置时的音效和尘埃，以及多人联机同步，也没有覆盖。
