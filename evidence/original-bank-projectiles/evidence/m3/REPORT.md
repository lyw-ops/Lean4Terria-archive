# M3：Eye Bone / Chester 步行宠物（原版 1.4.5.8 单机）

## 交付与接口

### `Lean4Terria/OriginalBankProjectiles/Chester.lean`（新子模块）

* 内容：960 的 aiStyle 26 路径、`HandleMovement` / `UpdatePosition`、buff 331，以及 `WorldGen.SolidTile`、`SolidTileAllowBottomSlope`、`InWorld` 和 `Collision.SolidCollision` 的转写。
* 依赖：只 import `OriginalPlayerCollision`。
* 复用的项目碰撞函数：
  * `OriginalCollision.tileCollision`；
  * `OriginalCollision.slopeCollision`；
  * `OriginalPlayerCollision.Body.stepUp`（即 `Collision.StepUp`，`holdsMatching = false`）。
* 主要定义：

  | 定义 | 作用 |
  |---|---|
  | `Chester.Owner` | AI 每帧从 `Main.player[owner]` 读取的内容，含 `petFlag` |
  | `Chester.Pet` | 宠物状态 |
  | `Chester.ai` | aiStyle 26 中 960 走到的分支 |
  | `Chester.handleMovement` | 移动与碰撞 |
  | `Chester.update` | 一次完整的 `Projectile.Update` |
  | `Chester.Buff` / `Buff.update` | buff 331 |
  | `Chester.spawn` | 生成 |
  | `Chester.eyeBoneBuffTime` | 使用 Eye Bone 时 `AddBuff` 的时长（3600） |

### `Lean4Terria/OriginalBankProjectiles.lean`（扩展）

* `Projectile` 新增宠物字段：`localAI0/1`、`oldPosition`、`rotation`、`tileCollide`、`gfxOffY`、`stepSpeed`。它们都有默认值，原有的构造写法不受影响。
* 新增 `Projectile.toPet` / `withPet`。
* 新增 `updateWorld grid owner slots tracked`：对 525/734 调 `updateSlot`，对 960 调 `Chester.update`。
* 新增 `ownedChesters` 和 `chesterBuffStep`（`UpdateBuffs` 中 buff 331 的处理：buff 存在但没有 Chester 时，在玩家中心补生成）。
* `summon` 已支持宠物：生成前先杀掉旧的 Chester。

### 兼容性

`updateAll`、`interact`、`keepOpen`、`craftingBanks`、`summon` 和 `spawn` 的签名都没变。回放每帧同时跑旧的 `updateAll` 和新的 `updateWorld`，两者对 525/734 的结果一致（该检查计入总数）。

### 只读

Steam 安装、真实存档、共享的 Session/Desktop 以及其他源码都只读访问，没有改动。

## 结果

```
Chester（14 个场景，纯运行时，无注入）  TOTAL 2090/2090 frames
全部 32 个场景（vl 11 + mt 5 + eb 16）  TOTAL 3876/3876 frames, 21/21 craft cases
```

* **逐帧比较的字段。** 都按 Float32 位模式比较：
  * 运动：`position`、`velocity`、`active`、`timeLeft`；
  * 朝向：`direction`、`spriteDirection`；
  * 动画：`frame`、`frameCounter`；
  * 其他：`alpha`、`rotation`、`ai0`、`localAI0/1`、`tileCollide`；
  * 存储：`player.chest`、`playerInventory`。
* **回放输入。** 只用初始状态加上玩家输入：按键、鼠标，以及原版快照里的玩家位置、速度和朝向（玩家物理不在本模块范围内）。
* **地形。** 使用真实的 seed42 世界，加上场景里的 SETTILE 瓦片改动。回放驱动在 Lean 端用 `Terrain.replaceTile` 施加完全相同的改动。
* **验收顺序与确定性。**
  * 第一组纯跟随回放（`eb_summon_follow` / `eb_use_twice` / `eb_open_close_walk`，448 帧）先通过并存档到 `m3/follow`，然后才扩大边界。
  * 抽取 3 个场景重跑原版采集（`eb_ramp`、`eb_far_fly`、`eb_open_idle`），输出逐字节相同。

### 新增原版场景

都在独立 HOME、seed42 测试副本上运行，玩家站在 (2055, 296)，t6 使用 Eye Bone。

| 场景 | 覆盖 |
|---|---|
| `eb_step1` | 单格石块：StepUp，跳 −5.1，回走，静止待机 |
| `eb_wall2` / `wall3` / `wall5` / `wall6` | 墙高 2/3/5/6：跳 −7.1、−9.1、−10.1、−11.1 |
| `eb_slope_half` | slope 1、半砖、slope 2 混合地形 |
| `eb_ramp` | 人造 slope 2 上坡、slope 1 下坡的山形；玩家来回翻越，Chester 在坡面上走 |
| `eb_turn` | 玩家右走、左走、再右走：追随与转身 |
| `eb_far_fly` | 玩家瞬移到 670 px 外的山上：`ai0 = 1` 飞回，在天然 slope 1 上着陆 |
| `eb_up300` | 玩家上移 330 px：\|dy\| > 300 飞回，着陆 |
| `eb_teleport2000` | 玩家上移 2100 px：Chester 直接传送到玩家中心，随后一起下落 |
| `eb_buff_removed` | `Player.ClearBuff(331)`：旗标不再刷新，`timeLeft` 耗尽，Chester 消失 |
| `eb_open_idle` | 静止时右键打开（帧 13，再 14–18 循环），右键关闭（帧 19，再回待机 0–3） |

分支覆盖见 `boundary/il/coverage.txt`。下列分支都有原版帧：

* 五种跳跃速度；
* 飞回与着陆；
* 大于 2000 px 的传送；
* 地面上的 StepUp 和坡面高度变化；
* 方向翻转；
* 存储打开时的动画；
* buff 移除后死亡。

## 真实复现的原版分支

### 切片方法

用常量折叠切片器 `il/ilslice.py`，把 type = 960、aiStyle = 26 当作常量传播进局部变量和分支，裁掉不可达代码：

| 方法 | 原始 IL 指令数 | 切片后 |
|---|---|---|
| `Projectile.AI_026` | 22 451 | 2 947 |
| `HandleMovement` | 8 229 | 2 105 |
| `Projectile.Update` | 2 646 | 2 151 |

然后按切片手写 Lean，IL 偏移如下。

### 1. Buff 路径

* `Player.ResetEffects` IL_0890：`petFlagChesterPet = false`。
* `Player.UpdateBuffs` IL_26a8：对 buff 331 调用 `BuffHandle_SpawnPetIfNeededAndSetTime(i, ref petFlagChesterPet, 960, 18000)`：
  1. `buffTime = 18000`；
  2. 置旗标；
  3. `ownedProjectileCounts[960] <= 0` 时，在玩家中心以零速度 `NewProjectile`。
* AI 内部（IL_14df）：主人死亡时清旗标；有旗标时 `timeLeft = 2`。随后 `Update` 把它减到 1，所以快照里一直是 `tl = 1`。
* 使用当帧：`UpdateBuffs` 在 `ItemCheck`（`AddBuff` 加生成）之前执行，所以当帧没有旗标，`timeLeft` 为 17999；之后每帧都是 1。
* buff 移除后：下一帧旗标为假，1 减到 0，`Kill`。

### 2. 再次使用 Eye Bone

`ItemCheck_Shoot` IL_4cfa 起：`projPet[960]` 为真，先 `Kill` 自己所有的 960，再 `NewProjectile`。新 Chester 通常落回原槽位。

### 3. 步行意图（IL_1992）

* 方向 `dir` 默认取 `sign(玩家中心X − 宠物中心X)`（大于 0 为 1，否则为 −1）；玩家水平速度不为 0 时，改用玩家朝向。
* 目标点：`玩家中心X − 70·dir`。
* 目标落在 ±10 px 死区之外时，置向左或向右的意图。

### 4. 距离规则（IL_494c）

用 `Center = position + size·0.5f` 计算距离 `dist`（float 平方和，转 double 开根）：

* `dist > 2000`：传送到玩家中心。
* 否则 `dist > 500` 或 `|dy| > 300`：按 dy 的方向清掉反向的 vy，设 `ai0 = 1`。

### 5. 飞回模式（IL_4fef–67ef，之后直接 return）

* `tileCollide = false`，加速度 0.4，速度上限为 max(12, 玩家 |vx|+|vy|)。
* 满足以下全部条件时 `ai0 = 0`，且 vy 不低于 −6：
  * `dist < 200`；
  * 玩家 `vy == 0`；
  * 宠物底边不低于玩家底边；
  * `Collision.SolidCollision` 为否。
* 目标速度：距离小于 60 时保持当前速度，否则 `(dx, dy)·speed/dist`。
* 逐轴加速：反向时额外加 1.5 倍加速度。
* 朝向：先按 ±0.5 设 `spriteDirection`，再在 vx ≠ 0 时用 `Math.Sign(vx)` 覆盖。
* 动画与旋转：`frame = 4`，`frameCounter = 0`，`rotation = SafeNormalize(v, −UnitY).ToRotation() + π/2`（atan2 以 double 计算）。

### 6. 步行模式（IL_8d23–a4a4）

1. `rotation = 0`，`tileCollide = true`。
2. 速度上限 6、加速度 0.2；玩家 |vx|+|vy| 超过 6 时，上限改为该值、加速度改为 0.3。
3. 水平速度：
   * 有向左或向右意图：|vx| < 3.5 时加满加速度，否则加四分之一；
   * 无意图：`vx *= 0.9`，落在 ±加速度内时清零。
4. 前方阻挡判定：中心格加上意图方向一格，再加 `(int)vx`；该格为 `SolidTile` 且不是 `ClosedDoors` 时算阻挡。
5. `Collision.StepUp`。
6. `vy == 0` 且有阻挡时，看脚下格：若为 `SolidTileAllowBottomSlope`、半砖或斜坡，按上方空间选择跳跃速度：

   | 条件 | vy |
   |---|---|
   | y−1 和 y−2 都不实 | −5.1 |
   | 仅 y−2 不实 | −7.1 |
   | y−5 实 | −11.1 |
   | y−4 实 | −10.1 |
   | 其他 | −9.1 |

   这一段原版包在 try 块里，异常时取 −9.1。
7. 速度限幅；按速度和意图更新 `direction`；`spriteDirection = direction`。

### 7. 动画（IL_b154）

| 状态 | 帧 | 规则 |
|---|---|---|
| vy ≠ 0（空中） | 4 | `localAI` 清零 |
| 移动中 | 5–12 | `frameCounter += (int)max(2, \|v\|)`，计数超过 6 进一帧，越界回到 5 |
| 静止 | 5–12 收尾 | 计数超过 3 进一帧，到 12 回到 0 |
| 静止，存储打开 | 13 → 14–18 | 首次 `localAI1 = 1`，帧 13；6 tick 后 `localAI0 = 1`，帧 14；之后 14–18 每 6 tick 循环 |
| 静止，存储关闭 | 19 | 停 7 tick 后回到 0 |
| 静止，空闲 | 0–3 | 24 tick 周期，帧 = 计数 / 6 |

* `notMoved` 判定为 `position.X − oldPosition.X == 0`，其中 `oldPosition` 由上一帧的 `Update` 写入。
* 存储是否打开由 `Chester_IsAnyPlayerTrackingThisProjectile` 判定，即 `piggyBankProjTracker` 指向这只 Chester。

### 8. 重力

`vy += 0.4`，上限 10。

### 9. `Projectile.Update`（960）

1. AI 前缓动 `gfxOffY`：步长 `(1 + |vx|/3)·stepSpeed`，向 0 收敛。
2. AI。
3. 写 `oldPosition`。
4. `HandleMovement`：
   * 穿平台条件：`玩家底边 − 12 > 宠物底边`；
   * `Collision.TileCollision(碰撞框, v, 20, 20, fallThrough, fallThrough, 1, closedDoors = true, aether = false, hoik = true)`；
   * 速度不超过 16 px/帧时只走单步路径。
5. `UpdatePosition`：`position += velocity`。960 的 `correctSlopeCollision = true`（宿主实测），所以：
   * `HandleMovement` 内的 `SlopeCollision` 被跳过；
   * 改为在位移之后执行 `SlopeCollision(位移后的位置, v, 20, 20, 0, fall = false)`。

   这一点由 `eb_far_fly` t140 的山坡着陆查出，并在宿主中直接调用原版函数确认（见下文"排错记录"）。
6. `timeLeft--`，到 0 时 `Kill`。`AutomaticallyChangesDirection` 对 aiStyle 26 为假。

### 宿主实测的 960 默认值

| 字段 | 值 |
|---|---|
| `width` / `height` | 20 / 20 |
| `correctSlopeCollision` | true |
| `decidesManualFallThrough` | false |
| `extraUpdates` | 0 |
| `ignoreWater` | false |
| `manualDirectionChange` | false |
| `stepSpeed` | 1.0 |

另外 `GetCollisionParams` 返回 (0.5, 0.5, 20, 20)。

## 素材、帧与音效

* **贴图。** `Images/Projectile_960.xnb`，竖排 20 帧，帧号与上文"动画"一节一一对应：

  | 帧 | 用途 |
  |---|---|
  | 0–3 | 待机 |
  | 4 | 空中/飞行 |
  | 5–12 | 行走 |
  | 13 | 开盖 |
  | 14–18 | 打开循环 |
  | 19 | 合盖 |

* **飞行时的绘制。** 飞行时 `rotation` 沿速度方向加 π/2，绘制需要按 `rotation` 和 `spriteDirection` 翻转/旋转。
* **悬停描边。** `Images/Extra_244.xnb`（M2 已给出）。
* **物品与 buff 图标。** `Item_5098`；buff 图标为 `Buff_331`。
* **音效。**
  * 使用 Eye Bone：`Item_2`。
  * 打开：`Sounds/Custom/chester_open_0/1`。
  * 关闭：`Sounds/Custom/chester_close_0/1`。
  * 行走、跳跃、飞行都没有音效。

## 调用位点与限制（供 Session/Desktop 接线）

### 每帧顺序

1. **`Player.Update`。**
   1. 先调 `chesterBuffStep buff body slots serial`，在 `ItemCheck` 之前，得到 `petFlag`，并在需要时补生成。
   2. Eye Bone 开火时：`buff := { time := Chester.eyeBoneBuffTime }`，然后 `summon`。
2. **`UpdateProjectiles`。** 调 `updateWorld grid owner slots tracked`：
   * `owner` 取本帧 `Player.Update` 之后的玩家位置、速度、朝向，以及 `petFlag`；
   * `tracked` 在 `chest == −2` 时取 `Storage.tracker`；
   * `grid` 用 `Grid.ofTerrain terrain OriginalTileRules.collision`，必须是当前（已编辑过的）地形。
3. **交互、保持打开、制作可见性。** 用法与 M1/M2 相同。Chester 共用 `TryInteractingWithMoneyTrough`，即 `interact` 与 `keepOpen`。

### 未建模，或在有限条件下成立

* 潮湿、蜂蜜、微光、岩浆中的移动：`HandleMovement` 的 wet 分支没有转写。
* 单帧速度超过 16 px 的子步路径：步行时最大约 11.7 px/帧，飞行时 `tileCollide` 为假，因此本组场景都到不了这条路径。
* 抚摸状态（`ai0 = −1/−2`）。
* 碰撞当帧原版会抽一次 `Main.rand.Next(3)`（切砖分支的前置条件）。本模块不碰 RNG，只影响全局随机流，不影响宠物本身。
* `Collision.SwitchTiles`（压力板）。
* 多人与非本地 owner。
* **主人死亡。** `owner.dead` 会清旗标，代码已实现，但没有原版采集验证。
* **buff 仍在、Chester 却消失后的补生成。** 例如被其他投射物挤掉槽位。`chesterBuffStep` 依据 `ownedChesters` 在玩家中心补生成，这一路径没有专门采集。
* **玩家物理。** 由调用方提供；本模块只读玩家状态，不移动玩家。
* **新 Chester 的 `oldPosition`。** 新生成时为 (0,0)，与原版出生帧（帧 5 / 计数 2）一致。槽位复用时原版残留的 `oldPosition` 在 `eb_use_twice` 中也已吻合。

## 排错记录

* **现象。** 首轮边界回放只有 `eb_far_fly` 在 t140 失配：原版落到 slope 1 坡面，y = 4712.334，vy = 0；Lean 继续下落。
* **排查。**
  1. 宿主中直接调用原版 `TileCollision` / `SlopeCollision`，输入为同一帧的位置和速度：两者都不碰撞，与 Lean 相同。
  2. 宿主中直接调用原版 `Projectile.AI()`：输出与 Lean 位级相同。
* **结论。** 吸附发生在 `UpdatePosition` 的 `correctSlopeCollision` 段。宿主读字段确认其为 true 后改正，14 个 Chester 场景全部通过。

## 证据

| 目录 | 内容 |
|---|---|
| `m3/follow/` | 第一组纯跟随回放 448/448：Lean 源码、回放、eb 轨迹、切片 IL |
| `m3/boundary/` | 全部 16 个 eb 轨迹与采集日志、Chester 与总回放输出、切片器与覆盖统计、IL（AI_026、HandleMovement、Update、UpdatePosition、UpdateBuffs、ResetEffects、SlopeCollision）、采集与探针脚本、`run.sh` |

两个目录都有 `SHA256SUMS`。

重跑方式：在 `.lake/original-bank-projectiles` 下运行 `./run.sh replay`（只跑 Lean 回放），或 `./run.sh`（全部原版采集加回放）。
