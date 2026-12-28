# 原版液体接入真实世界（1.4.5.8 Classic，全尺寸种子 42）

> 第二轮已把 `lava_meadow` 的首次分歧全部追到原版方法并移植（见下节）。第一轮的结论和数字保留在后面作为历史记录，其中“剩余分支”表格的前四行已在第二轮解决。

## 第二轮：把 lava_meadow 的分歧逐个追到原版方法

`lava_meadow` 的首次分歧按刻推进，每一步都是先读原版 IL、在探针里拆分调用证实，再手写 Lean。每通过一步就把证据存入 `evidence/`：

| 步 | 原分歧 | 原版方法与原因 | Lean | 证据 |
|---|---|---|---|---|
| 1 | 第 6 刻随机抽取：原版 3，Lean 0 | 岩浆触发 `KillTile` 移除短草（3）。`KillTile_DropBait` 抽 `genRand.Next(400)`（蠕虫）、`Next(100)`（蚱蜢），`KillTile_GetItemDrops` → `KillTile_ShouldDropSeeds` 抽 `Main.rand.Next(2)`。粒子和音效不抽（专服版）。腐化草（24）等类型的 `KillTile_MakeTileDust` 每颗粒子抽 1 次，共 10 颗。掉落物经 `Item.NewItem` 再抽 2 次 | `Kill.lean`：粒子抽取、诱饵表、掉落表、`PendingDrop` | `evidence/killtile_3*.json`、`dust_draws.json`；原版 138 次 `KillTile` 逐个对照 138/138（`kill-check.log`） |
| 2 | 第 56 刻树根 `(2053,295)` | 岩浆烧掉树格 → `KillTile_GetTreeDrops`：树顶抽 `Next(2)` 决定橡实，`Next(35) ≤ 斧力` 或 `Main.rand.Next(3) == 0` 决定多掉 1 块木材，斧力取最近玩家所选物品。随后 `SquareTileFrame` → `TileFrame` → `CheckTree`，倒树连锁，第 62 刻一次抽取 47 次 | `Tree.lean`（规则照抄 `OriginalTree`）、`Hooks.frameTile` | `evidence/step1_*`、`step2_lava_meadow_t68.log` |
| 3 | 第 68 刻随机抽取：原版 6，Lean 3 | `DropBait` 掷中蚱蜢：`Player.GetClosestRollLuck` → `Luck.RollLuck`（运气为 0 时抽 1 次 `Next(400)`，决定是否为金色）→ `NPC.NewNPC`（不抽）→ 速度抽 2 次 | `Kill.spawn` / `rollLuck`、`PendingSpawn` | `evidence/step3_lava_meadow_t86.log` |
| 4 | 第 86 刻碎石堆 187 → 186，及 `(2066,297)` 等 | `DelWater` 把草烧成土后调用 `SquareTileFrame(i,j,true)`：中心格经 `TileFrameCosmetic` 抽 `genRand.Next(0,3)` 作为帧号。碎石堆经 `TileFrameImportant` → `Check3x2`，草地专用样式（`frameX` 756–900，下方没有草）整块改为 186、`frameX − 378`。挂着的藤蔓经 `CheckVines` 失去支撑，逐格 `KillTile`，各抽 1 次掉落判定。烧土之后，上方植物经 `PlantCheck` 判定 | `Core.tileFrame` 的 `resetFrame`、`Piles.lean`、`Plants.lean`（`PlantCheck`、`CheckVines`） | `evidence/step4_lava_meadow_match.log` |

结果：`lava_meadow` 的 200 刻全部一致，包括格、队列、静态量和 137 次液体流抽取，游戏中没有触及未移植分支。新增三个夹具同样逐刻一致：
- `contact_meadow`：岩浆和水在草地相遇，生成黑曜石，验证“放置 1 次 + 取帧 1 次”的融合抽取；
- `edit_plant_vines`：挖去草块后植物死亡、藤蔓连锁掉落，抽取走玩家流（`adoptEditWithRandom`），并让下方积水入队。

两个池塘在液体模块直接挖掘和 `adoptEdit` 两条路径下都仍然一致。

| 夹具 | 内容 | 结果 | 记录 | 核对格 | 队列与缓冲槽 | 液体流抽取 | Lean 每刻 中位 / p95 / 最大 |
|---|---|---|---:|---:|---:|---:|---|
| `idle` | 无编辑 | 全部一致 | 126 | 286,391 | 155 | 0 | 0.00 / 0.00 / 0.01 ms |
| `pond_a_shaft` | 池塘 A 底部竖井 | 全部一致 | 306 | 290,288 | 4,794 | 84 | 0.00 / 2.78 / 8.93 ms |
| `pond_b_breach` | 池塘 B 隧道 | 全部一致 | 306 | 292,393 | 6,832 | 34 | 0.59 / 1.97 / 3.38 ms |
| `lava_meadow` | 草地倒岩浆（植物、树、藤蔓、碎石堆、小动物） | 全部一致 | 206 | 287,336 | 4,132 | 137 | 0.34 / 0.86 / 1.34 ms |
| `contact_meadow` | 草地倒岩浆和水（黑曜石融合） | 全部一致 | 206 | 286,566 | 453 | 5 | 0.00 / 0.38 / 0.92 ms |
| `edit_plant_vines` | 挖去植物和藤蔓之间的草块（玩家流） | 全部一致 | 106 | 286,406 | 179 | 0 | 0.00 / 0.31 / 0.34 ms |

- 耗时：每个夹具运行 3 次，取 p95 最低的一次（`out/timing.json`），机器同时运行着其他会话。读档的液体初始化为 4.5–5.9 秒，主要花在 `QuickWater`。
- 共享模块未改动。接入 `OriginalItems`、`OriginalTree`、`OriginalMining`、`OriginalFraming` 的精确建议见 `SHARED-CALLS.md`。
- 仍未移植、调用时会记入提示的分支：
  - 钟乳石和石笋（165）、小碎石（185），以及多格家具被破坏时的 `KillTile`（两个被弃用的池塘 B 挖法仍在挖掘阶段分歧，属于挖掘本身的连锁）；
  - 大碎石堆真正被破坏（不只是改型）时的六格移除；
  - 仙人掌 `CheckCactus`、沙等方块下落、`CheckAlch`、`ReplaceTile`；
  - 非森林树的木材种类；
  - 恐慌模式；
  - 依赖样式的死亡判定中，除平台、火把、草药以外的类型。


## 第一轮结论

- 新增受跟踪模块 `Lean4Terria/OriginalLiquid.lean` 及 `Lean4Terria/OriginalLiquid/`（Core、Load、Frame、Objects）。草稿已改用项目的 `OriginalWorld.Terrain`、`LiquidKind`、`TileShape` 和 `UnifiedRandom`。主工程中 `lake build Lean4Terria.OriginalLiquid` 可以独立构建。其他现有源码、`lakefile.lean` 和 `Lean4Terria.lean` 均未改动。
- 存储方式：原版 RLE 地图仍是权威数据。液体写过的格和 `skipLiquid` / `checkingLiquid` 标记存放在稀疏覆盖层里（`.wld` 不存这两个标记）。`takeChanges` 只把这一刻改动过的格写回 RLE，因此每刻既不遍历也不复制 4200×1200 全图。
- 按原版 `WorldFile.LoadWorld` 的实际次序，移植了读档时的液体初始化：`QuickWater` → `WaterCheck` → `quickSettle` 循环 → `WaterCheck`。全尺寸种子 42 的读档结果逐阶段与原版一致：
  - 283,653 个液体格；
  - `QuickWater` 改动 1,304 格；
  - 沉降 86 次 `UpdateLiquid`，读档随机流抽取 787 次；
  - 两次 `WaterCheck` 后的标记和队列。
- 两个池塘夹具在全图逐刻核对：A 在水池底下挖竖井，B 从洞穴挖隧道进入水池。原版和 Lean 都跑 300 刻，世界范围内的改动格、队列、缓冲、静态量和 `UpdateLiquid` 随机流抽取次数逐刻一致。改走“调用方先改地图、再交给 `adoptEdit`”的接入路径，两个夹具同样一致。
- 液体破坏植物和物件：从原版运行时读出全部 754 种方块在 0–31 样式下的遇水、遇岩浆死亡表，并接入单格植物、火把和蛛网的移除。岩浆草地夹具的格和队列一致到第 55 刻。第 6 刻起差在 `KillTile` 掉落物和粒子的随机抽取，第 56 刻起差在岩浆烧掉树干。这两项列为剩余分支。
- 全尺寸每刻耗时（Lean，含写回 RLE）：pond_a_shaft 中位 0 µs、p95 3042 µs、最大 7982 µs；pond_b_breach 中位 581 µs、p95 5343 µs、最大 37704 µs。读档的液体初始化约 4 秒，其中 `QuickWater` 约 3.5 秒。

## 交付与调用点（供主 Codex 接 Session 和 Desktop）

| 用途 | 调用 |
|---|---|
| 读档 | `let (liq, report) := OriginalLiquid.Runtime.load terrain (OriginalWorld.numericSeed header.seed) loaderRng (hooks := OriginalLiquid.objectHooks)`。`loaderRng` 对应原版 `LoadWorld` 中以时钟重新播种的 `Main.rand`，原版本身也不可复现。然后调用 `liq.takeChanges`，把读档沉降写回地图 |
| 每帧 | 玩家更新之后调用 `liq := liq.frame`。这一步照抄 `WorldGen.UpdateWorld` 的 `skipCount`：每 2 帧调用一次 `UpdateLiquid`，`cycles` / `curMaxLiquid` 按 `Main.DoUpdate` 设置 |
| 写回 | `let (changes, liq) := liq.takeChanges`，之后 `state.terrain := liq.terrain`。`changes` 给出发生变化的格，可用于重建碰撞和重绘 |
| 挖掘、放置 | Session 自己改 RLE 时，调用 `liq.adoptEdit (fun t => 编辑) [(x, y), …]`。它先写回待处理的液体改动，再接管编辑后的地图，保留这些格的队列标记，最后依次执行 `SquareTileFrame`。若由液体模块代为改格，可直接调用 `OriginalLiquid.killTile` / `placeTile` |
| 水桶 | `OriginalLiquid.placeLiquid liq x y kind`：先设液体，再 `SquareTileFrame`，最后 `AddWater`，与原版水桶相同 |
| 存档 | F5 导出时使用 `liq.terrain`（先 `takeChanges`）。液体量和类型写进 `.wld`；队列标记原版不存，这里也不存。本模块不写任何文件 |

## 原版次序（IL 证据：`probe/il/`、`../native/il/`）

1. 读档：`playWorldCallBack` / `serverLoadWorldCallBack` 调用 `WorldFile.LoadWorld`，依次执行：
   1. `Main.rand = new UnifiedRandom((int)DateTime.Now.Ticks)`；
   2. `LoadWorld_Version2` 读入各分段；
   3. `CheckSavedOreTiers`、`ConvertOldTileEntities`、`ClearTempTiles`；
   4. `isGeneratingOrLoadingWorld = true`，`GenVars.waterLine = maxTilesY`；
   5. `Liquid.QuickWater(2, -1, -1)`；
   6. `WorldGen.WaterCheck()`；
   7. `quickSettle = true`，在 `numLiquid > 0` 且不超过 100,000 次时循环调用 `UpdateLiquid()`；
   8. `quickSettle = false`，天气和云（不涉及液体）；
   9. `WorldGen.WaterCheck()`；
   10. `isGeneratingOrLoadingWorld = false`。
2. 读档路径不调用 `Liquid.ReInit`，它只在世界生成时调用。所以读档用的 `cycles` / `curMaxLiquid` 是标题菜单的 `Main.DoUpdate` 最后写入的值：画质 1 时为 7 / 25000。专服刚启动时 `curMaxLiquid` 仍是静态初值 0，所有 `AddWater` 都进缓冲，沉降循环一次也不跑。上一轮探针读档后“队列空、缓冲满”就是这个原因。本轮按桌面客户端设为 7 / 25000。
3. 读档期间的差异：
   - `CreateLiquidMergeTile` 只调用 `LiquidOverwriteStrip` 改条带的液体类型，不放置方块。条带起点的液体已先被清零，所以实际不起作用。
   - `AddWater` 不做方块的遇液死亡检查；`WaterCheck` 自己会检查。
   - `TileFrame` 按 `generatingWorld` 判断是否 `AddWater`，读档时照常加入队列。
   - 三格取整到 254 时抽取的随机数来自上面以时钟播种的 `Main.rand`。
4. 游戏中每帧的次序：
   1. `Main.DoUpdate` 改写两个静态量；
   2. 玩家更新：挖掘、放置、水桶经 `SquareTileFrame` → `TileFrame` → `AddWater` 进入队列，不抽液体随机流；
   3. `WorldGen.UpdateWorld` 执行 `skipCount++`，大于 1 时在 `SwapRandom("UpdateLiquid")` 下调用 `UpdateLiquid` 并清零。这条随机流首次使用时按世界数值种子（42）建立，第一刻实测等于新建的 `UnifiedRandom(42)`。

## 对照方法

- 原版侧：独立宿主 `probe/host`，从上一轮复制后新增操作码 84–87：
  - 84 全图快照，85 全图逐格差异：每格打包液体量、类型、skip/checking、active/half/inActive、坡度和方块编号；
  - 86 `LoadWorld_Version2` 重读；
  - 87 照抄 `LoadWorld` 的沉降循环。
- 每个夹具的原版流程：
  1. 正常读档一次，用于初始化；
  2. 按 `LoadWorld` IL_01d3 起的次序重放液体尾段，唯一改动是把时钟种子换成固定种子 `20261117`，放在 `QuickWater` 前；
  3. 每阶段导出差异、队列和缓冲；
  4. 用原版 `WorldGen.KillTile(x, y, false, false, true)` 挖掘，或按水桶次序倒液体；
  5. 每刻写入 `cycles` / `curMaxLiquid`，执行 `SwapRandom("UpdateLiquid")` 和 `UpdateLiquid()`，导出全图差异、完整队列和缓冲、静态量，以及 `SeedArray`（据此换算抽取次数）。
- Lean 侧：`replay/` 是独立 Lake 包，把仓库里的受跟踪模块编译到自己的构建目录，不写主工程的 `.lake/build`。它读同一份 `.wld`，用同一读档种子逐阶段调用 `quickWater`、`waterCheck`、沉降和 `waterCheck`，再做同样的编辑和逐刻 `Runtime.tick`。每阶段经 `takeChanges` 写回 RLE，输出与原版同格式的记录（`probe/rec.py`）。`probe/compare.py` 逐阶段、逐刻比较，报告首次分歧。
- 世界副本是 `probe/work/seed42_full.wld`，只读，每轮前后的 sha256 均为 `910d73d8…75652`。HOME/TMPDIR 指向 `probe/work/home`，不开端口，不写任何真实存档。

## 结果

| 夹具 | 内容 | 记录 | 结果 | 核对格 | 队列与缓冲槽 | 逐刻改动格 | 游戏随机抽取 | Lean 每刻中位 / p95 / 最大 |
|---|---|---:|---|---:|---:|---:|---:|---|
| `idle` | 无编辑，读档后的全图队列 | 126 | 全部一致 | 286,391 | 155 | 0 | 0 | 0 / 0 / 4 µs |
| `pond_a_shaft` | 池塘 A（x 2013–2033, y 308–317）底下挖 3×4 竖井 | 306 | 全部一致 | 290,288 | 4,794 | 3,879 | 84 | 0 / 3042 / 7982 µs |
| `pond_b_breach` | 池塘 B（x 2327–2342, y 321–325）从洞穴挖 7 格隧道进入 | 306 | 全部一致 | 292,393 | 6,832 | 5,991 | 34 | 581 / 5343 / 37704 µs |
| `lava_meadow` | 地表草地（x 2060–2063）倒一桶岩浆 | 206 | 首次分歧：t6 [rng] | 286,392 | 161 | 944 | 137 | 344 / 1300 / 3479 µs |
| `rejected_pond_b_y322` | 被弃用的 B 挖法：y 322（连带钟乳石、土堆） | 306 | 首次分歧：edits [cells] | 286,391 | 155 | 5,010 | 22 | 372 / 2714 / 8882 µs |
| `rejected_pond_b_y324` | 被弃用的 B 挖法：y 324（支撑两格石笋） | 306 | 首次分歧：edits [cells] | 286,391 | 155 | 5,522 | 17 | 338 / 2989 / 8121 µs |

记录 = 6 个读档和编辑阶段（raw、quickwater、watercheck1、settle、watercheck2、edits）+ 每刻 1 条。每条依次核对改动格、完整队列（x、y、kill、delay）、缓冲、7 个静态量和随机抽取次数。

- 挖掘直接走液体模块（`killTile`）：见上表。
- 挖掘先由调用方写 RLE，再交给 `adoptEdit`：`pond_a_shaft`、`pond_b_breach` 均为 300/300 刻一致（`compare.external-edits.log`）。
- 一次调用的 `Runtime.load` 与逐阶段运行得到的地图、队列、缓冲和覆盖层大小相同（时间文件中 `runtime_load_equals_staged: true`）。

## 首次分歧与剩余分支

| 位置 | 首次分歧 | 归属与状态 |
|---|---|---|
| `lava_meadow` 第 6 刻 | 随机抽取：原版 3，Lean 0。格和队列一致（被岩浆烧掉的短草已按原版移除） | `WorldGen.KillTile` 的掉落物和粒子从 `UpdateLiquid` 流抽数（每株短草约 3 次）。未移植 |
| `lava_meadow` 第 56 刻 | 不计随机抽取时，格和队列一致到第 55 刻。第 56 刻 `(2053,295)` 的树干（5）在原版被岩浆烧掉 | 树、藤蔓、仙人掌，以及 2×2、3×2 等多格物件的 `KillTile` 连锁。Lean 记录提示，不做近似 |
| `lava_meadow` 第 86 刻起 | 原版 3×2 碎石堆被岩浆碰到后，底行由 187 变为 186 | 多格物件的取帧和转换。未移植 |
| `rejected_pond_b_y322`、`rejected_pond_b_y324` 的挖掘阶段 | 原版 `KillTile` 连带移除了挂着的钟乳石（165）、立着的两格石笋（165）和土堆（185），并让它们周围的水进入队列 | 属于挖掘本身的 `TileFrame` 连锁，不在液体模块内（交接中“上方物件因重新取帧出现的次生掉落仍待接入”）。正式夹具改用不支撑装饰物的挖掘位置 |
| 读档 `WaterCheck` | 地狱木屋里的椅子（15）、工作台（18）、床（79）、草药（82）等泡在岩浆中 | 是否死亡取决于样式。已移植平台 19、火把 4 和草药 82 的样式规则；其余类型记录提示，不移除。原版中这些黑曜石样式都保留下来，对照一致 |

模块内仍会记录提示的分支：
- `ReplaceTile`（融合方块放在已占用的格上）；
- `tileObsidianKill` 和容器判定；
- `CheckAlch`（草药 82–84）；
- 岩浆把草烧成土以后 `SquareTileFrame` 的随机抽取次数；
- 恐慌模式（`StartPanic` / `QuickWater` 重排）；
- 10,000 次回绕后的 stuck 清空：逻辑已移植，未实测；
- 世界生成专用分支（`waterLine` 以下的水转为岩浆、地牢和混沌世界）；
- 联机同步；
- 微光融合方块 659 与微光转化物品。

## 性能

- 测量环境：本机 Apple Silicon，Lean 编译版 `replay/.lake/build/bin/liquid-int`。每刻计时包含一次 `UpdateLiquid` 和把改动写回 RLE 的 `takeChanges`。一刻相当于 2 个游戏帧（60 帧/秒时为 33.3 ms）。
- pond_a_shaft 中位 0 µs、p95 3042 µs、最大 7982 µs；pond_b_breach 中位 581 µs、p95 5343 µs、最大 37704 µs。`idle` 读档后队列为空，每刻约 0 µs。
- 读档（只计液体初始化）：解码 `.wld` 约 193 ms；`QuickWater` 5461 ms、第一次 `WaterCheck` 286 ms、沉降与第二次 `WaterCheck` 654 ms，共约 6401 ms。`QuickWater` 对 28 万个液体格逐个执行 `SettleWaterAt`，经覆盖层读写，是可以继续优化的部分。
- 运行结束时覆盖层只剩约 108 个格（流动中的液体和队列标记）。其余格都已写回 RLE。
- 计时的机器同时运行着其他会话的构建和宿主，上表是最后一遍（负载较高）的数值。同一程序在较空闲时测得：pond_a_shaft p95 2.3–2.7 ms、最大 6.4–6.9 ms；pond_b_breach 中位 0.46–0.55 ms、p95 1.4–1.7 ms、最大 1.6–2.4 ms（`compare.external-edits.log`、`compare.mining-edits.log`）。即使取最大值，单刻耗时也小于液体更新间隔 33 ms，个别刻会占满一帧的预算（16.7 ms）。
- 原版宿主每个夹具（读档两次 + 300 刻全图差异导出）约 10 秒。

## 文件

- 受跟踪模块：
  - `Lean4Terria/OriginalLiquid.lean`；
  - `Lean4Terria/OriginalLiquid/Core.lean`：覆盖层、队列、`Update`、`DelWater`、`UpdateLiquid`、接触、睡莲；
  - `Load.lean`：读档液体初始化；
  - `Frame.lean`：每帧调度和编辑接入；
  - `Objects.lean`：死亡表和单格 `KillTile`，由 `probe/gen_objects.py` 从 `out/death_tables.json` 生成。
- 原版轨迹：
  - `out/<夹具>.vanilla.liq.gz`：逐阶段、逐刻记录；
  - `out/<夹具>.vanilla.json`：元数据；
  - `out/death_tables.json`：死亡表；
  - `out/SHA256SUMS`。
- Lean 轨迹和耗时：`out/<夹具>.lean.liq`、`out/<夹具>.lean-timing.json`。
- 对照结果：`compare.log`、`compare.json`、`compare.external-edits.log`。
- 宿主与脚本：`probe/intlib.py`、`probe/run_vanilla.py`、`probe/compare.py`、`probe/rec.py`、`probe/death_tables.py`、`probe/tools/build_host.py`（操作码 84–87）、`replay/Replay.lean`。

## 重跑

```bash
.lake/original-liquid/integration/run.sh                    # 原版采集 → 回放构建 → 两种编辑路径的对照
.lake/original-liquid/integration/run.sh --tables           # 另外从运行时重读死亡表
.lake/original-liquid/integration/run.sh pond_a_shaft       # 只跑指定夹具
lake build Lean4Terria.OriginalLiquid                       # 主工程中单独构建模块
```

上一轮的草稿和采集保持可复现：`.lake/original-liquid/draft` 可以 `lake build`；`native/compare.py` 仍为 23/23 一致；`native/out/SHA256SUMS` 的 23 个文件全部校验通过。
