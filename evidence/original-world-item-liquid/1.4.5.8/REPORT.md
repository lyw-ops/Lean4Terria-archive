# 掉落物在液体中的运动与销毁（原版 1.4.5.8）

> 正式会话接入记录。液体标志现在与 `OriginalItems.Drop` 一起存储，槽位被回收时不继承旧标志。`./run.sh replay` 从原版生成矩形和种子起步，经过 `OriginalSession.State.step`，结果写到 `session-replay.log`。`integrated/replay.sh` 重跑蜂蜜内拾取和倒入岩浆当帧销毁，参数 `--native` 同时重新采集。下文为独立实现时的交付记录。

## 交付

* **实现。** 新增源码 `Lean4Terria/OriginalWorldItemLiquid.lean`，依赖：
  * `OriginalItems`：沿用 `Drop` / `WorldItems`，不改动；
  * `OriginalPlayerWet`：复用其中的 `wetCollision`，即 `Collision.WetCollision`，所以接入时需要先合入上一项交付。
* **其余文件都在 `.lake/original-world-item-liquid/1.4.5.8`：**

  | 路径 | 内容 |
  |---|---|
  | `probe/` | 私有 Mono 宿主（含 `SETLIQUID` 液体夹具操作）、独立 HOME `probe/home`、seed42 只读副本（sha256 `910d73d8…d75652`） |
  | `probe/capture_items.py` | 原版采集脚本 |
  | `probe/dump_item_lava.py` | 物品表导出脚本 |
  | `traces/` | 13 个场景的逐帧结果；`item_lava_table.json` 为 6195 种物品的稀有度、尺寸和集合表 |
  | `replay/` | `gen_replay.py`、`ItemCore.lean`、`ItemLiquidReplay.out`、阴性对照 `NegControl.out` |
  | `build.sh` / `run.sh` | 构建与重跑，见下文 |
  | `shimmer_boundary.txt` | 微光边界摘要 |
  | `evidence/` | `m1-water`、`final`，各带 `SHA256SUMS` |

* **专属构建（`build.sh`）。** 输出放 `build/lib/lean`。共享 `.lake/build` 只读，私有根目录用符号链接引用其中的 olean；`OriginalPlayerWet` 由源码一并编进私有根目录。
* **重跑。** `run.sh` 重跑原版采集和回放；`./run.sh replay` 只跑回放，约 15 秒。
* **只读与未改动。** 共享的 Session/Desktop、HANDOFF、README、lakefile 和 `.lake/build` 都没有改动；本机原版安装和个人存档只读。

## 结果

```
水 7 场景 770 帧，蜂蜜 2 场景 350 帧，岩浆 3 场景 310 帧
TOTAL 1430/1430 frames
```

* **比较字段。** 每帧比较每个槽位：
  * `active`、`type`、`stack`；
  * `position`、`velocity`（Float32 位模式）；
  * `wet`、`wetCount`、`lavaWet`、`honeyWet`、`shimmerWet`；
  * `timeSinceItemSpawned`（对应 Lean 的 `Drop.age`）。

  被销毁的槽位只比较 `active`。
* **回放输入。** 起点是原版 `Item.NewItem` 之后的状态（第 0 帧），之后每帧按槽位顺序执行 `Main.UpdateWorld_Items`。地形为 seed42 加上同一组夹具。
* **原版采集方式。** 在宿主里先用 SEEDRAND 把 `Main.rand` 固定为 4242，再调用 `Item.NewItem`，然后每帧执行 `Main.SwapRandom("UpdateItems")` 和 `UpdateWorld_Items()`。玩家不更新，所以不会拾取；液体也不流动。
* **阴性对照。** 去掉液体后只剩 443/1430 帧一致（`replay/NegControl.out`）。
* **与 `updateDry` 一致。** 回放同时检查：在前后两帧都干燥的 456 帧上，新的 `update` 与现有 `OriginalItems.updateDry` 逐位相同。
* **确定性。** 抽取 `l_lava_burn`、`i_water_combine`、`h_honey_fall` 重跑原版采集，输出逐字节相同。

### 场景

水池与上一项任务相同：池壁 x 2056/2065，池底第 301 行，液体在第 296–300 行。浅水和薄层是第 295 行地面上的一层液体。

| 场景 | 覆盖 |
|---|---|
| `i_water_fall` | 从池上 11 格落入：入水 `wetCount` 20 后减 1；减速，下落上限 5；沉底贴地 |
| `i_water_spawn_inside` | 水下生成（含贴近池底），下沉、落地 |
| `i_water_surface_pop` | 顶层液量 60，在水面生成：初速度带出水面，出水后落回再入水；途中两堆合并 |
| `i_water_wall` | 贴左右池壁的水下生成：湿时与墙、地面碰撞，碰撞改过的轴回写湿速度 |
| `i_puddle_65` / `i_puddle_64` | 贴地浅水边界：16×16 掉落物静置时探测框底边为 y+12，液量 65 判湿，64 不湿 |
| `i_water_combine` | 三堆泥土，两堆在水下相邻、一堆从上方落入：湿时合并，并验证槽位顺序 |
| `h_honey_fall` / `h_honey_surface` | 蜂蜜：重力 0.05、下落上限 3、位移按速度的 0.25；出蜂蜜后再入 |
| `l_lava_burn` | 岩浆池，见下文 |
| `l_film_65` / `l_film_64` | 岩浆薄层的烧毁门槛，见下文 |
| `s_shimmer_boundary` | 微光边界，只采集，不回放，见下文 |

`l_lava_burn` 的结果：

| 物品 | 稀有度 | 结果 |
|---|---|---|
| 泥土 2 | 0 | 首个 `lavaWet` 帧销毁 |
| 2337 | −1 | 首个 `lavaWet` 帧销毁 |
| 石块 3 | 0 | 首个 `lavaWet` 帧销毁 |
| 17 | 1 | 存活，沉底 |
| 黑曜石 173 | 0，但在 `IsLavaImmuneRegardlessOfRarity` 中 | 存活，沉底 |
| 狱石锭 175 | 2，且在集合中 | 存活，沉底 |

`l_film_65` / `l_film_64` 的结果：

* 液量 65 时，静置泥土的 `WetCollision` 能碰到液面，`lavaWet` 保留，泥土被烧毁。
* 液量 64 时，不湿，`lavaWet` 在同一次 `MoveInWorld` 内就被清掉，泥土存活。

## 原版逻辑（`WorldItem.UpdateItem`）

1. **本帧常量。** 按上一帧的标志在合并之前确定；湿速度用的是加重力之前的速度：

   | 标志 | 重力 | 下落上限 | 湿速度 |
   |---|---|---|---|
   | `shimmerWet` | 0.065 | 4 | velocity×0.375 |
   | `honeyWet` | 0.05 | 3 | velocity×0.25 |
   | `wet` | 0.08 | 5 | velocity×0.5 |
   | 干燥 | 0.1 | 7 | velocity×0.5（不使用） |

2. **其余前置步骤。**
   * `TryFillBucket`：只有 205 号空桶会执行。
   * `UpdateShimmer`：未被微光处理的物品不改状态。
   * `TryCombiningIntoNearbyItems`：与 `updateDry` 相同。
3. **`MoveInWorld`。**
   1. `ItemNoGravity` 的 16 种物品两轴都乘 0.95；其他物品加重力，按下落上限截断，`vx×0.95`，死区 0.1。
   2. `Collision.LavaCollision`：完整碰撞箱，只看岩浆格，命中则 `lavaWet = true`。
   3. `Collision.WetCollision`：居中 10×8 探测框，任何液体都算；同时置 `honeyWet`、`shimmerWet`。
   4. 入液：`wetCount` 为 0 时置 20，溅水，`wet = true`。出液：`wet = false`，`wetCount` 为 0 时置 20。
   5. 不湿时清掉三种液体标志。`wetCount` 减 1，所以快照里刚入液时显示 19。
   6. `TileCollision(…, aether = true, hoik = true)`。湿时，被碰撞改过的轴写回湿速度。
   7. `ApplyMovement`：湿时位移取湿速度，干燥时取速度。
   8. `SlopeCollision`。
4. **`CheckLavaDeath`**（`lavaWet` 时）。稀有度为 0 或 −1 且不在 `IsLavaImmuneRegardlessOfRarity` 的物品立即变为空气。按原版物品表，这样的物品共 3260 种，Lean 中以 365 个区间存为 `burnRanges`。
5. **`CheckInWorld`。** 出界超过 20 格的物品消失。
6. **年龄与计时器递增。**
7. **被拾取中的物品。** 清空液体标志和 `wetCount`，按速度移动。
8. **生成时。** `Item.NewItem` 只设置 `wet`，对应 Lean 的 `spawnLiquid`。

## 接线（供 Session/Desktop 扩展 `updateDry`）

* **接口。**

  | 定义 | 作用 |
  |---|---|
  | `ItemLiquid` | 单个掉落物的 `wet` / `lavaWet` / `honeyWet` / `shimmerWet` / `wetCount` |
  | `Liquids` | 与 `WorldItems` 按下标平行的数组 |
  | `update grid items liquids` | 替代 `updateDry grid items`，返回 `(WorldItems, Liquids)`；纯干燥时与 `updateDry` 结果相同 |
  | `spawnLiquid grid drop` | 生成后的初始液体状态 |
  | `align items liquids` | 对齐数组长度，并清空空槽 |

* **生成后。** 调用 `OriginalItems.spawn*` 之后，对新槽位写入 `spawnLiquid`，或者直接调用 `align`。拾取时把对应槽位的液体状态清空。
* **地形与液体。** `grid` 用 `Grid.ofTerrain terrain OriginalTileRules.collision`，读当帧的 `Tile.liquid`。液体流动由另一会话负责，掉落物更新只读取液体。
* **顺序。** `UpdateWorld_Items` 按槽位 0→N 执行；合并只吸收序号更大的槽位。

## 覆盖范围与未实现

* **已验收。**
  * 普通水：入水、出水再入水、浮动上升（初速度带出水面）与下沉、湿时与地形和墙的碰撞、贴地、不同水量（顶层 60、浅水边界 65/64）、湿时合并。
  * 蜂蜜。
  * 岩浆：烧毁门槛（稀有度 0/−1）、耐岩浆（稀有度更高或在免疫集合内）、岩浆薄层边界。
* **随机数未建模。** 入液和出液的溅水尘粒会消耗 `Main.rand`、播放音效 19，但不改变掉落物状态。Lean 不消耗这些随机数；若与原版共用随机流，需要另行接上。
* **微光（只采集边界，未实现）。** `s_shimmer_boundary` 的观察，摘要见 `shimmer_boundary.txt`：
  * `shimmerWet` 时常量为 0.065 / 4 / 0.375。
  * 木材 9 在微光中 `shimmerTime` 每帧加 0.01，到 0.9 时执行 `GetShimmered`：类型变为 2，`shimmered = true`，`shimmerTime = 1`。之后 `shimmerTime` 逐帧下降，物品向上漂出。
  * 泥土 2 在微光中 `shimmerTime` 不增长，`CanShimmerAtPosition` / 嬗变表不允许。
  * 嬗变表、`shimmered` 物品之间的相互排斥，以及 `UpdateShimmer` 的尘粒随机，都需要另一条路径实现。
* **其他未实现。**
  * 空桶 205 自动装液；向导巫毒娃娃 267 掉进岩浆（召唤肉山分支）。
  * 传送带；`RecoverableImportantItem` 出界后传回出生点。
  * 定时消失规则（坠落之星 75 白天消失、4143、3822 等）；敌怪拾取钱币。
  * 多人归属：`CheckLavaDeath` 只处理归属本地玩家的物品，单人时成立。
