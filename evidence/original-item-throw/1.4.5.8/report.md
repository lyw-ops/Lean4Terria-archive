# 手动丢弃物品（Terraria 1.4.5.8 桌面版 Classic 单机）

Lean：[`Lean4Terria/OriginalItemThrow.lean`](../../../Lean4Terria/OriginalItemThrow.lean)，数据模块 [`OriginalItemThrow/Data.lean`](../../../Lean4Terria/OriginalItemThrow/Data.lean) 由 `harness/gen_data.py` 从原版导出生成，勿手改。复用 `OriginalItems` 的 `Stack` / `Inventory` / `Drop` / `WorldItems` / `store` / `spawnWet` 与 `OriginalItemStats.maxStack`；共享文件未改。

## 测试条件

- 原版：Steam 安装中的 `TerrariaServer.exe`（sha256 `513d8295…1eaa`），只读。
- 宿主：私有 Mono 宿主 `harness/host/`，用 original-world-item-liquid 的 `build_host.py` 构建（多了 REGFIELD / SETLIQUID 两个操作码）。
- 隔离：宿主进程的 `HOME` 和 `TMPDIR` 都指向 `harness/home/`。
- 世界：种子 42 只读副本（sha256 `910d73d8…5652`），每次运行另行复制到 `harness/work/`。
- 语言：en-US。
- 玩家：新建本地 Classic 玩家，站在 (2055, 296)，`Center` 为 (32890, 4715)。
- 每帧顺序：
  1. 玩家阶段：`SwapRandom("UpdatePlayers")` → 设置 `PlayerInput.Triggers` 和 `Main.mouseRight` / `mouseRightRelease` / `playerInventory` / `drawingPlayerChat` → `Player.Update`。
  2. 快照。
  3. 物品阶段：`SwapRandom("UpdateItems")` → `UpdateWorld_Items`。
  4. 快照。
  5. 绘制阶段的 `mouseInterface = false`。
- 夹具：
  - 物品、前缀、收藏和光标物品都通过原版调用写入。
  - 初始 `releaseThrow = true`（即上一帧没按 Throw 的状态）。新建玩家的 `releaseThrow` 为 false，第一帧的 Throw 会被忽略。
  - 液体场景给玩家 Obsidian Skin buff，否则岩浆伤害会走到客户端专用的 `CombatText` 而崩溃。
- 隔离检查见 [`results/isolation.txt`](results/isolation.txt)：
  - Steam 安装和 `~/Library/Application Support/Terraria` 中没有比本任务首个 IL 文件更新的文件；
  - 共享 `.lake/build` 中没有 `OriginalItemThrow` 产物；
  - 仓库只新增 `Lean4Terria/OriginalItemThrow.lean` 和 `Lean4Terria/OriginalItemThrow/`。
- Lean 编译：用 [`build.sh`](build.sh) 输出到本目录的 `build/lib`。共享产物只以符号链接的方式读取。

## 原版路径（[IL](il/)）

### `Player.Update` 中的位置与条件

- `dropItemCheck` 只在 `itemAnimation == 0 && ItemTimeIsZero && reuseDelay == 0` 时调用。
- 之后每帧都执行 `releaseThrow = !controlThrow`。
- 选中格由 `SelectedItemState` 管理。光标非空且可换选时，`PickItemSelectionOverride` 把选中格覆盖为 58。这一步在 `dropItemCheck` 之后执行，从下一帧起生效。

### `dropItemCheck`

1. `!playerInventory` 时 `noThrow = 0`；然后若 `noThrow > 0` 则减 1。
2. 不在向导或重铸菜单时，退回 `guideItem` / `reforgeItem`（本移植假定这两格为空）。
3. `inventory[58] = mouseItem.Clone()`。
4. 若光标非空且 `!playerInventory`：执行 `GetOrDropItem(mouseItem, ReturnItemFromSlot)`，然后清空光标和第 58 格。
   - `GetItem` 放不下的部分用 `NewItem(Center, …, ownership 1, velocity = null)` 生成，速度取随机数。
5. 计算丢弃条件，以下两项满足其一：
   - 快捷栏：`controlThrow && releaseThrow && !inv[sel].favorited && inv[sel].type > 0 && !drawingPlayerChat`；
   - 光标：`((mouseRight && !mouseInterface && mouseRightRelease) || !playerInventory) && mouseItem` 非空。
6. 条件满足时，若 `noThrow <= 0`，或本帧刚按下 Throw（`controlThrow && releaseThrow`），则执行 `DropSelectedItem()`。
7. 第 6 步执行了之后，若 `playerInventory && mouseRight && !mouseInterface && mouseRightRelease`：`releaseUseTile = false`，`Main.mouseRightRelease = false`。

### `DropSelectedItem`

- 光标非空时丢第 58 格（光标），否则在 `!inventoryChestStack[sel]` 时丢选中格。
- 收藏的物品先 `GetItem` 退回背包。全部放下则直接返回（无动画），剩余部分继续丢。
- 右键丢或关闭背包时有一个换格分支：`delayUseItem = true`，`controlUseItem = false`，被丢的仍是光标那一叠。
- 生成：`NewItem(Center, type, stack, prefix, ownership, velocity = (4·direction + velocity.X, −2))`。
  - Guide Voodoo Doll（`DropWithGrabDelayForAllPlayers`，类型 267）的 ownership 为 3，其余为 2。
- 之后清空原格（以及光标）。"恢复 loc1" 分支要求光标在丢完后仍非空，实际不可达。
- 最后执行 `SetItemAnimation(10)`、`JustDroppedAnItem = true`、`DropSelectedItem_InterruptActionsThatUseAnimations()`。
  - 右键丢光标也会播放这个动画，因为光标此时已空。
- 物品 5095（Lucy the Axe）另外生成一个聊天气泡，只影响视觉。

### `NewItem` / `NewItemCore`

1. `stack <= 0` 时直接返回 400。
2. 季节替换（周年 / 万圣节 / 圣诞节）只对 58 / 184（心 / 星）生效，而这两种物品不会进入背包。
3. 选格：`PickAnItemSlotToSpawnItemOn()`。
4. 新建 `WorldItem(16×16)`，`Center = 参数`，于是 `position = Center − 8`。
5. `wet = Collision.WetCollision(position, 16, 16)`。只设 `wet`，`lavaWet` / `honeyWet` / `shimmerWet` 由物品阶段设置。
6. 有速度参数时直接使用，不消耗随机数。无速度参数时依次抽取：
   - `X = Next(−30, 31)·0.1`；
   - `Y = Next(−40, −15)·0.1`，`ItemNoGravity` 物品为 `Next(−30, 31)·0.1`。
7. `timeSinceItemSpawned = Sets.OverflowProtectionTimeOffset[type]`，共 28 个类型有值（如土 200、石 150、木 0）。
8. ownership 为 1 或 2 时 `enemyGrabDelayTime = 100`。
9. `ApplySpawnOwnership`：
   - ownership 2：`grabDelayTime = 100`，`grabDelayPlayer = myPlayer`；
   - ownership 3：`grabDelayTime = 100`，`grabDelayPlayer = 255`；
   - ownership 1：单机下什么都不做。
10. 不继承 `favorited`。

### `PickAnItemSlotToSpawnItemOn`（单机，`timeItemSlotCannotBeReusedFor` 恒为 0）

1. 第一个空格。
2. 否则选 `IsAPickup`（心 / 星）中年龄 > 1200 的最大者。
3. 否则执行 `EmergencyStacking.EmergencyStackItemsToMakeSpace`。它所做的转移即使没有腾出格子也会保留。
4. 否则选年龄 > 0 的最老格（同龄取最小下标）。
5. 都没有时返回 **400**。物品放入 `Main.item[400]` 后，`UpdateWorld_Items` 不再更新它，实测停在原地。

### `EmergencyStacking`

- **候选**：遍历 400 格，取非空、`stack < maxStack`、`shimmerTime == 0` 的物品，记录 `isOnScreen`。
  - `isOnScreen`：物品 `Center.ToPoint()` 落在以玩家 `Center.ToPoint()` 为中心、2320×1600 的矩形内（左上闭、右下开）。
- **为每个源格选一个目标格**：
  - 条件：同类型，不是自己，源格不是"更优目标"（先比在屏内，再比更年轻，再比下标更小），`CanStack`（类型 + 前缀），距离 `|(int)dx| + |(int)dy| ≤ 2400`。
  - 排序键依次比较：
    - `distanceOrder = 距离 / 步长`，源格在屏内时 +3；
    - `StackingPriority`；
    - 距离本身。
- **组**：

  | 组 | 物品 | 优先级 | 步长 |
  |---|---|---|---|
  | RareCurrency | 73 / 74 / 3822 | 6 | 40 |
  | Equipment | 1907 个类型 | 5 | 160 |
  | Silver | 72 | 4 | 160 |
  | Copper | 71 | 3 | 160 |
  | FallenStars | 75 | 2 | 640 |
  | Default | 其余 | 1 | 160 |

- **有序表**：最多 20 项，插入点是第一个"严格更小"的位置。插入点等于 20 时丢弃，表满时先删掉最后一项。
- **执行**：
  - 每项转移先沿前面的转移追溯：目标已变成空格时，改为该空格当时转移去的目标。
  - 然后转移 `min(src.stack, dst.maxStack − dst.stack)`，前提是仍能 `CanStack`。单机下 `HasOwnership` 恒为真。
  - 源格数量 ≤ 0 时变为空格。目标格满堆时，铜 / 银 / 金币 `SetDefaults` 为下一级硬币，数量 1、前缀清零。
  - 返回值是变空的源格中最小的下标。

### 物品阶段与拾取（`WorldItem.UpdateItem`、`Player.GrabItems`）

- `UpdateItem` 每帧的顺序：移动 → 液体标志 → `timeSinceItemSpawned++` → `grabDelayTime--` → `timeToKeepReservation--` → `enemyGrabDelayTime--`。
- `GrabItems` 跳过 `grabDelayTime > 0` 且 `grabDelayPlayer` 为本人或 255 的物品：不拾取、不吸附、不设置 `beingGrabbed`。

## 原版采集结果（[`results/dev/`](results/dev/)，场景定义见 [`harness/scenarios.py`](harness/scenarios.py)）

| 场景 | 原版行为 |
|---|---|
| 快捷栏整组（土 37） | 整组丢出，slot 0。`position = Center−8 = (32882, 4707)`，`velocity = (4, −2)`，age 200，grabDelay 100 / player 1，enemyGrabDelay 100，`itemAnimation` 10（`Update` 结束后为 9） |
| 其他格 / 与 Hotbar 同帧 | 先按 Hotbar5 再 Throw，丢第 4 格。Hotbar3 与 Throw 同一帧时丢的仍是原选中格 0：选格变化在 `dropItemCheck` 之后 |
| 收藏阻止 | 选中格已收藏时，Throw 无任何效果 |
| 按住 / 重新按下 | 按住 25 帧只丢 1 次，中途按 Hotbar2 也不会再丢。松开后再按，丢新的选中格 |
| 动画中再按 | `itemAnimation > 0` 时不调用 `dropItemCheck`。但 `releaseThrow` 照常更新，所以动画中按下再松开不会被记住 |
| 走动 / 转身 | 速度为 `4·direction` 加上一帧末的 `velocity.X`（例如 4.64、−4.64）。转身那一帧仍用上一帧的 `direction`（4.48） |
| 带前缀武器 | 前缀 81 保留 |
| 巫毒娃娃 267 | grabDelayPlayer 255，enemyGrabDelay 0，age 0 |
| 光标右键（背包打开） | 光标整叠丢出，有动画，`mouseRightRelease` 被吃掉。光标在 UI 上（`mouseInterface`）时不丢。按住右键（release 为 false）时不重复丢 |
| 光标 + Throw | 丢的是光标而不是选中格。选中格为空时，第一帧什么也不发生，因为条件看的是 `inv[sel]`。之后选中格被覆盖为 58，下一次 Throw 就会丢光标（盲测中发现） |
| 收藏的光标 + Throw | 退回背包（保留收藏标记），不丢、无动画。背包满时，剩余部分以投掷速度丢出 |
| 关闭背包时手持光标 | `GetItem` 放回背包。背包满时 ownership 1：grabDelay 0，enemyGrabDelay 100，速度随机（种子 1234 时原生路径为 (−1.1, −1.7)） |
| 聊天框打开 | Throw 被阻止，光标右键照常 |
| `noThrow` | 背包打开时每帧减 1，减到 0 之前右键丢被阻止，Throw 不受影响。背包关闭时直接清零 |
| 水 / 岩浆 / 蜂蜜 / 微光 | 生成时只有 `wet = true`。`lavaWet` / `honeyWet` / `shimmerWet` 在同帧物品阶段才设置，土落入岩浆后在物品阶段被烧掉 |
| 浅液面 40 / 只在上方一格 | 不湿（`WetCollision` 只检查中心 10×8 的盒子） |
| 拾取限制 | grabDelay 在物品阶段每帧减 1：第 1 帧丢出，第 100 帧物品阶段后为 0，第 101 帧玩家阶段开始吸附，第 113 帧拾取。期间玩家站在旁边也不吸附 |
| 满世界：有空格 | 进入第一个空格（137） |
| 满世界：心 1500 / 1300 / 1201 / 1200 | 取最老的 1500。年龄 1200 的不算 |
| 满世界：无可堆叠 | 最老且年龄 > 0 的格，同龄取最小下标。全部年龄为 0 时进入 **slot 400** |
| 满世界：紧急堆叠 | 土（slot 5 的 10、slot 30 的 5）并入更年轻的 slot 9（得 35），丢出的物品进入腾出的 slot 5。铜币：slot 3 的 60 给更年轻的 slot 7（50）补 50 → 满 100 → 银币 1，slot 3 剩 10、未腾出。银币 99 + 1 → 金币；金币 99 + 1 → 铂金币。星星（步长 640）5 堆全部并入 slot 40，其中两堆在屏外 |

## Lean 接口（供 `OriginalSession` 接入）

```lean
OriginalItemThrow.step (canDrop : Bool) (c : Controls) (env : Env) (s : State) : Result
```

### 输入

- `canDrop = itemAnimation == 0 && itemTime == 0 && reuseDelay == 0`，取上一帧末的值。
- `Controls`：`controlThrow`、`playerInventory`、`drawingPlayerChat`、`mouseRight`、`mouseRightRelease`、`mouseInterface`。
- `State`：
  - `inventory`（0–57）；
  - `mouse`（`Main.mouseItem`）；
  - `selected`（上一帧的选中格，可以是 58）；
  - `releaseThrow`（上一帧的值）；
  - `noThrow`；
  - `selectedChestStackLocked`。
- `Env`：
  - `grid`（用于 wet 判定）；
  - `body`（帧初的 position / velocity / width / height）；
  - `direction`（上一帧的值）；
  - `world : WorldItems`（`Main.item[0..399]`）；
  - `rng`（`Main.rand`）；
  - `shimmering`（每格 `shimmerTime ≠ 0`）。

### 输出（`Result`）

- **背包与光标**：`state.inventory`、`state.mouse`、`state.noThrow`；`state.releaseThrow = !controlThrow`。
- **世界与随机数**：
  - `world` 已包含紧急堆叠的转移和硬币升级；
  - `rng` 只在背包溢出（光标放不回背包）时前进。
- **`spawns : Array Spawn`**，每项包括：
  - `slot`：400 表示哨兵格，物品不写入 `world`；
  - `drop`：type、count、prefix，`position = Center − 8`，速度，`age = OverflowProtectionTimeOffset`，`liquid.wet`，没有收藏标记；
  - `delays`、`ownership`。
- **`startedAnimation`**：已执行 `SetItemAnimation(10)` 与 `JustDroppedAnItem`。`ItemCheck` 在同一帧会把 10 减到 9。
- **`consumedRightClick`**：应设 `Main.mouseRightRelease = false` 和 `releaseUseTile = false`。
- **`blockedItemUse`**：应设 `delayUseItem = true` 和 `controlUseItem = false`。

### 也可以单独调用

- `newItem`：任何 `NewItem` 调用都能用，包括选格、紧急堆叠、wet、年龄和 ownership。
- `pickSlot`、`findTransfers`、`processTransfers`、`Delays.blocksLocalGrab`。

### 接入注意

- **随机数时序**：当前夹具（站立、无输入）下，原生 `Player.Update` 在 `dropItemCheck` 之前抽取 `Main.rand` 两次。`dropItemCheck` 单独调用时为 0 次。Session 传入的 `rng` 必须是抽到这一步时的状态。
- **背包溢出**：沿用 `OriginalItems.store`，它与 `GetItem(ReturnItemFromSlot)` 一致（不进 Void Vault）。
- **选中格**：选中格（含覆盖为 58）由 Session 自行更新：光标非空且可换选时，下一帧选中格为 58。
- **物品 3822（Defender Medal）**：没有任何输入的 `Player.Update` 会把它从背包删掉，不进任何银行（[`harness/medal_control.py`](harness/medal_control.py)、[`results/medal_control.json`](results/medal_control.json)）。这与丢弃无关，未追查来源。回放中持有 3822 的帧被排除，共 7 帧，并单独计数。

## `Drop` 需要扩充的字段（留给你接入）

`OriginalItems.Drop` 只有 `age`（即 `timeSinceItemSpawned`），缺少下面三个字段。`OriginalItemThrow.Delays` 给出了字段定义和取值：

| 字段 | 原版 | 取值 | 递减时机 | 作用 |
|---|---|---|---|---|
| `grabDelay : Nat` | `grabDelayTime` | ownership 2 / 3 为 100，ownership 1 为 0 | 物品阶段 `UpdateItem` 中，在移动、液体标志、`age++` 之后减 1，最低为 0 | 大于 0 时 `GrabItems`（玩家阶段）完全跳过该物品：不拾取、不吸附、不设置 `beingGrabbed` |
| `grabDelayAllPlayers : Bool` | `grabDelayPlayer == 255` | 只有巫毒娃娃为 true；false 表示本人 | 不递减 | 单机下两种取值的效果相同，都是本人要等待；多人下才有区别 |
| `enemyGrabDelay : Nat` | `enemyGrabDelayTime` | ownership 1 / 2 为 100，巫毒娃娃为 0 | 同一次 `UpdateItem` 中，在 `grabDelay` 之后减 1 | 只影响 NPC 偷取物品 |

时序：第 n 帧玩家阶段丢出（grabDelay 100）→ 同一帧物品阶段第一次递减 → 第 n+99 帧物品阶段后为 0 → **第 n+100 帧玩家阶段起可以吸附和拾取**。实测 n = 1 时第 101 帧开始吸附，与预测一致。`grab-delay-99` 对照会使三条时间线全部失败。

`Spawn.slot = 400` 时，物品只存在于原版的哨兵格，既不更新也不能拾取。Session 可以直接丢弃它，或另行保存。

## 验证

| 集合 | 来源 | 帧 | 世界格比较 | 结果 |
|---|---|---|---|---|
| dev | 49 个手写场景 | 495 | 4446 | **495/495**，拾取延迟时间线 3/3 |
| blind（种子 20261117） | 冻结 Lean 后随机生成：30 组控制序列、8 组液体、10 个满世界、1 个转身 | 323 | 4033 | 首轮 **314/323**，修正后 **316/316**（另排除 7 帧持有 3822 的） |
| blind20261118 | 修正后再次冻结 Lean，新种子 | 335 | 4037 | **335/335** |
| blind_em20261119 | 同一份冻结 Lean：12 个专测紧急堆叠的满世界（10 个有转移，6 个有硬币升级，2 个无可堆叠） | 12 | 4812 | **12/12** |

- 比较内容：
  - 背包和光标（含前缀、收藏）；
  - `noThrow`、`releaseThrow`、`mouseRightRelease`、动画是否开始；
  - 每个新生成的物品：slot、type、stack、prefix，position / velocity 的 float 位，wet，age，grabDelay、grabDelayPlayer、enemyGrabDelay；
  - 满世界帧比较全部 401 格。
- 首轮盲测的 9 个失败：
  - 1 个是规则遗漏：选中格为 58 时应读光标（`selectedStack`）。修正后，冻结哈希更新为 [`lean-frozen-before-blind2.sha256`](lean-frozen-before-blind2.sha256)，原哈希为 [`lean-frozen-before-blind.sha256`](lean-frozen-before-blind.sha256)。
  - 7 个是 3822 被删除。
  - 1 个是未设种子的帧中背包溢出，随机速度不可预测。这类帧现在比较除速度外的全部字段。
- 拾取帧（`GrabItems` 在同一玩家阶段拾取了旧物品）：用 `OriginalItems.store` 组合后比较。
- 负对照（预期失败），见 [`results/replay.log`](results/replay.log)：

  | 对照 | dev | 盲测 |
  |---|---|---|
  | `no-emergency`（禁用紧急堆叠） | 490/495 | blind_em 2/12 |
  | `grab-delay-99` | 455/495，时间线 0/3 | — |
  | `no-wet` | 491/495 | — |
  | `velocity-no-player`（速度不加玩家速度） | 493/495 | — |

- 覆盖统计见 [`results/coverage.txt`](results/coverage.txt)。

## 未覆盖 / 边界

- 向导和重铸槽的退回：输入假定这两格为空。
- `inventoryChestStack` 锁：有输入字段，但未采集。
- 多人：ownership 1 的保留、`SlotsRemainingBeforeEmergencyStackingInMultiplayer`。
- 季节性的心 / 星替换、Lucy 气泡、`InterruptActionsThatUseAnimations` 的内部细节，以及 `ItemCheck` 对动画的后续递减。
- 生成后的移动、液体和拾取本身由现有 `OriginalItems` / `OriginalWorldItemLiquid` 负责。这里只核对了延迟与年龄的时序。

## 重跑

```bash
.lake/original-item-throw/1.4.5.8/replay.sh            # 私有编译 + 4 个集合 + 负对照 + 隔离检查（约 2 分钟，不需要游戏）
.lake/original-item-throw/1.4.5.8/replay.sh --native   # 先重建宿主（如缺）并重跑全部原版采集
```

通过时最后一行是 `replay status 0`。证据摘要见 [`SHA256SUMS`](SHA256SUMS)。

## 文件

- `il/`：原版 IL 摘录。
- `data/`：`sets.json`、`max_stack.json`。
- `harness/`：
  - `throwlib.py`：逐帧驱动与快照；
  - `scenarios.py`、`blind*.py`：场景；
  - `gen_cases.py`：生成回放用例；
  - `gen_data.py`、`export_*.py`：数据导出与生成；
  - `medal_control.py`、`coverage.py`。
- `cases/`：盲测场景定义。
- `results/<set>/`：原版原始快照；`results/<set>.cases.json`：回放用例。
- `CheckThrow.lean`、`build.sh`、`replay.sh`、`isolation.sh`。
