# 土块、石块、矿石掉落与拾取的原生轨迹（原版 1.4.5.8）

在原版 1.4.5.8 中用完整加载的 `seed42_small.wld` 副本跑 11 个场景：

1. 用铜镐（物品 3509）挖方块，`PickTile` 生成世界物品。
2. 记录 `WorldItem.UpdateItem`、`Player.GrabItems`、`PullItem_Common` 和 `PickupItem` 逐帧的位置、速度（浮点原始位）、16 × 16 碰撞框、拾取范围、接触和背包槽变化。

只读了 Steam 安装、真实存档和仓库源码。世界副本的 SHA-256 前后都是 `910d73d8…75652`。同一场景在不同进程里重跑，逐字节一致。

## 1. 每帧顺序与宿主做法

原版 `Main.DoUpdateInWorld_Inner` 的阶段顺序是：

```
UpdatePlayers → SpawnNPCs → PressurePlates → NPCs → Gores → Projectiles → UpdateItems → Dust → …
```

每个阶段外面包一层 `Main.SwapRandom(name)`。

宿主每帧只执行其中与掉落相关的两段，其余阶段不碰物品：

```
Main.SwapRandom("UpdatePlayers"); 设置控制和鼠标; Main.player[1].Update(1)
Main.SwapRandom("UpdateItems");   Main.instance.UpdateWorld_Items()   // 对 i = 0..399 调用 Main.item[i].UpdateItem(i)
```

`Player.Update` 内部的相关顺序：

- 先执行 `GrabItems(i)`（IL_6b2e），处理拉取和接触拾取。
- 再执行 `ItemCheckWrapped`（IL_8e4e），走 ItemCheck → `PickTile` → `KillTile` → `Item.NewItem`。

因此：

- 掉落物在生成的那一帧就会被 Items 阶段移动一次。
- 下一帧的 Players 阶段才会抓取或拾取它。
- 每帧记两份物品快照：Players 阶段之后一份、Items 阶段之后一份。
- `UpdateItem` 在被抓取分支里会把 `beingGrabbed` 清零，所以只有“Players 之后”那份能看到 `beingGrabbed = true`。

## 2. 随机数（受控部分）

- **按阶段分流。** `Main.SwapRandom(name)` 从 `Main._rngs[name]` 取出该阶段专用的 `UnifiedRandom`，替换 `Main.rand`，退出阶段时再换回原值。`_rngs` 在 `Main.Initialize` 中创建。某阶段第一次运行时，用 `ActiveWorldFileData.Seed`（本世界是 42）新建这个流，之后整局一直沿用，不会重新播种。
- **掉落速度来自 Players 流。** `Item.NewItem` 是在 Players 阶段里调用的，所以速度用的是 "UpdatePlayers" 流：
  - `vx = Next(-30, 31) × 0.1`
  - `vy = Next(-40, -15) × 0.1`
  - 生成时 `timeSinceItemSpawned` 取 `ItemID.Sets.OverflowProtectionTimeOffset[type]`，本次为 200。
- **本宿主中的流状态。** 宿主里两个流都从世界进入后的第一帧开始，挖掘之前没有其他消耗。真实对局中，从进入世界起 Players 流就在不断被消耗，所以生成速度的具体值取决于之前的全部调用历史。本轮观察到的值：
  - 草/土 2 下挖掉：(0.8, −3.5) 和 (−2.7, −3.0)
  - 石 3 下：(1.3, −3.6)
  - 放置的土：(−2.8, −2.5)

  同一帧里随机数的消耗量还受邻格重绘时抽取帧变体的影响，`HitTileObject.AddDamage` 每次真实命中也会消耗一次。Lean 端应把这两个速度当作输入，或者完整复现 Players 流。

## 3. 客户端初始化与宿主替代

专服程序集直接跑本地玩家的 `Update` 需要补下面几项：

| 问题 | 处理 | 影响 |
|---|---|---|
| `Main.Achievements` 为空，`HandleRunning` 会崩 | 新建 `AchievementManager` 放进 `Main.instance._achievements`，再调用 `AchievementInitializer.Load()`；客户端在 `PostContentLoadInitialize` 里做的就是这件事 | 只更新成就计数 |
| `Main.GameViewMatrix` 为空 | 建一个单位矩阵的 `SpriteViewMatrix` | 只影响乐器距离 |
| `PlayerInput` 会覆盖控制状态 | 设 `isControlledByFilm = true`，这是原版的录像回放开关，会跳过输入块 | 控制改由宿主每帧注入 |
| `tileTargetX/Y` 每帧由鼠标位置重新计算 | 设 `Main.screenPosition = (0,0)`，鼠标放在目标格中心（16x + 8, 16y + 8） | 与真实鼠标路径一致 |
| 拾取时 `PopupText.NewText` 需要字体 | 设 `Main.showItemText = false`，即原版设置“显示物品文字”；`NewText` 开头会直接返回。已确认这段代码不消耗随机数 | 不显示“+1”浮字 |

玩家与物品：

- 玩家 1 用 `Player.Spawn` 放在出生点，位置 (33630, 4870)，碰撞框 20 × 42。初始生命 100/100，没有装备和饰品。
- 背包 0 号格是铜镐（3509），选中 0 号格；其余格子按场景设置。
- 没有使用原版新角色的初始物品，例如铜短剑和铜斧。

## 4. 实测规则

- **世界物品的碰撞框是 16 × 16**，土、石、铜矿都一样。生成位置是方块格的左上角，例如 (2104,307) 生成在 (33664, 4912)。
- **未被抓取时**（`UpdateItem` → `MoveInWorld`）：
  - 重力每帧 +0.1，最大下落速度 7；在水、蜂蜜、微光中参数不同。
  - 有方块碰撞。第一次移动就可能被墙清零 vx，例如近处那次从 (0.8, −3.5) 变成 (0, −3.4)。
  - 每帧依次执行 `TryCombiningIntoNearbyItems`、`CheckInWorld` 和消失检查。
- **拾取范围**：`Player.defaultItemGrabRange = 42`，无饰品加成。范围矩形是 `(int)pos.X − 42, (int)pos.Y − 42, w + 84, h + 84`，与物品碰撞框做 `Rectangle.Intersects`（严格相交，边贴边不算）。
- **`GrabItems` 对每个物品依次检查**：
  1. 物品为活动状态，`shimmerTime == 0`。
  2. 抓取延迟和保留归属满足条件。
  3. `CanAcceptItemIntoInventory`。背包满时在这一步就失败，既不拉取也不能接触拾取。
  4. 如果玩家碰撞框与物品相交，并且 `i == myPlayer`，并且不是“手里空着且 `itemAnimation > 0`”，就调用 `PickupItem`。
  5. 否则在拾取范围内，并且 `ItemSpace`、`CanPullItem` 都通过时，设 `beingGrabbed = true`，然后调用 `PullItem_Common(item, 0.75)`。
- **`PullItem_Common`**：`itemGrabSpeed = 0.45`，`itemGrabSpeedMax = 4.0`。
  - x 轴：玩家中心在物品右侧时，若 vx < 4 + 玩家vx，则 vx += 0.45；若此时 vx < 0，再加 0.45 × 0.75。玩家在左侧时方向相反。
  - y 轴：同样处理，但不加玩家速度。
  - 实测验证：−4.3 + 0.45 + 0.3375 = −3.5125。
- **被抓取时**（`UpdateItem` 抓取分支）：清除所有湿润标记和 `beingGrabbed`，然后 `ApplyMovement`，即 `position += velocity`。**没有重力，也没有方块碰撞。**
- **进入背包**：在 Players 阶段内完成。`PickupItem` → `GetItem`，先填已有的同类未满堆叠（`FillIntoOccupiedSlot`），再填第一个空格（从 0 号开始，0 号被镐占用，所以是 1 号）。拾取后世界物品变为空，留下的字段值不再变化。

## 5. 场景结果

帧号从 1 开始。“生成”指 Players 之后快照里第一次出现物品的帧。

| 场景 | 生成 | 开始被抓取 | 拾取 | 结束时背包（不含镐和火把） |
|---|---|---|---|---|
| `dirt_near`：天然草 (2104,307) 挖 2 下，落在范围内 | t16 | t17 | t25 | 1 号格：土块 ×1 |
| `dirt_far_then_walk`：山顶草 (2107,305) 落在范围外，站 60 帧后向右走 | t16 | t100（走动中进入范围） | t111 | 1 号格：土块 ×1 |
| `stone_near` / `stone_far_then_walk`：放置的石块，挖 3 下 | t31 | t32 / t115 | t40 / t126 | 1 号格：石块 ×1 |
| `copper_ore_near` / `copper_ore_far_then_walk`：放置的铜矿 | t31 | t32 / t115 | t40 / t126 | 1 号格：铜矿 ×1 |
| `dirt_near_existing_stack`：5 号格已有土块 ×10 | t16 | t17 | t25 | 5 号格：土块 ×11（并入已有堆叠） |
| `dirt_near_existing_full_stack`：5 号格已有土块 ×9999 | t16 | t17 | t25 | 1 号格：土块 ×1，5 号格不变 |
| `dirt_near_full_inventory`：1–49 号格放火把 ×9999 | t16 | 无（一直在范围内，但不拉取） | 无 | 物品落进挖出的坑里，之后一直留在原地 |
| `dirt_block_on_ground_full_inventory_walk_into`：背包满，在面前地面上放土块再挖，然后走过去 | t16 | 无 | 无 | **物品活动期间有 40 帧与玩家相交，仍然没有拾取** |
| `dirt_block_on_ground_control`：与上一行相同，但背包空 | t16 | t17 | t21 | 1 号格：土块 ×1 |

物品在范围外时，`GrabItems` 跳过它，所以它一直按普通物理运动。例如 `dirt_far` 在 t16–t96 之间落在山顶坑里，最后静止在 (33712, 4896)。

## 6. 文件

全部在 `/tmp/scratchpad/drop/`：

- `drop_traces.json`：11 个场景的完整逐帧记录，所有浮点值附原始位（`_bits`）。每帧包括：
  - 玩家：位置、速度、控制状态、`itemAnimation`、`itemTime`、`toolTime`、生命值和尺寸。
  - WorldItem 0 和 1 号槽，在 Players 之后和 Items 之后各一份：位置、速度、宽高、wet、`beingGrabbed`、`grabDelayTime`、`grabDelayPlayer`、保留归属、`timeSinceItemSpawned`、`timeToKeepReservation`、`enemyGrabDelayTime`、`onConveyor`。
  - 当前活动物品列表、背包和目标格状态。
- `csv/<场景>.csv`：每个场景一张逐帧扁平表，含玩家和物品的位置/速度原始位、两阶段的抓取与活动状态、宽高、`contact_afterPlayers` 和背包变化。
- `summary.json`：每个场景的生成帧、生成时状态（速度原始位、尺寸、保留归属）、开始被抓取帧、拾取帧、最终背包和接触帧数。
- 脚本：`droprun.py`（场景定义和逐帧驱动）、`droplib.py`（客户端初始化和新增宿主操作）、`minelib.py`、`framelib.py`。
- 宿主：`tools/build_host.py` 新增 NEWINTO（59，向字段放入新对象）、SNAPI（60，读取 `Main.item[i]` 的快照）、DUMPINV（61）、SETINV（62），以及字符串参数和 `Main.instance` 目标。
- `il/`：本轮读过的原版 IL，包括 `UpdateItem`、`GrabItems`、`PullItem_Common`、`PickupItem`、`GetItem*`、`MoveInWorld`、`DoUpdateInWorld_Inner`、`SwapRandom`。

## 7. 没覆盖的部分

- 除 Players 和 Items 以外的阶段没有运行。
- 没有跑完整的 `Main.DoUpdate`；Players 阶段里也只运行了 `Player.Update`，`UpdateWorld_Players` 的其余部分（Boss 索引、坐卧锚点、`ActiveSections`）没跑。
- `MoveInWorld` 只做了实测，没有逐行转写成规则。液体、传送带、微光、熔岩里的情况没有覆盖。
- 物品合并（`TryCombiningIntoNearbyItems`）、时间到期消失、多人联机下的保留和抓取延迟没有覆盖。
- 磁铁类饰品的拾取范围加成没有覆盖。
