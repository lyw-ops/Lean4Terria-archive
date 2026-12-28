# 召唤式个人存储投射物：Void Bag 传送门、Money Trough、Eye Bone（原版 1.4.5.8 单机）

> **M3 update.** The Chester walking-pet movement (aiStyle 26) and the buff 331 path are now implemented in
> `Lean4Terria/OriginalBankProjectiles/Chester.lean`, so the replay no longer injects vanilla Chester positions.
> All 32 scenarios match: 3876 of 3876 frames and 21 of 21 crafting cases.
> See `evidence/m3/REPORT.md` for details. Any statement below that the Chester AI is not modelled is superseded.

## 交付物

| 路径 | 内容 |
|---|---|
| `Lean4Terria/OriginalBankProjectiles.lean` | 仓库中唯一的新增源码，只 import `OriginalBanks`；其他源码均未改动 |
| `.lake/original-bank-projectiles/traces/` | 原版逐帧输入轨迹：`vl_*` 11 个，`mt_*` 5 个，`eb_*` 3 个；另有制作可见性 `*_craft_visibility*` |
| `.lake/original-bank-projectiles/replay/` | 差分回放：`gen_replay.py`、`ReplayCore.lean`，生成的 `BankProjectileReplay.lean` 和输出 `.out` |
| `.lake/original-bank-projectiles/probe/` | 私有 Mono 宿主和采集脚本。独立 HOME 为 `probe/home`；测试世界为 seed42 副本 `source/seed42_small.wld`（只读，sha256 `910d73d8…d75652`） |
| `.lake/original-bank-projectiles/evidence/` | 各里程碑证据：`m1`（Void Bag 轨迹和 IL），`m1-lean`（Void Bag 回放），`m2`（Trough/Chester 轨迹、回放和 IL），每个目录都有 `SHA256SUMS` |
| `.lake/original-bank-projectiles/run.sh` | 全部重跑：采集，然后生成并执行回放。`./run.sh replay` 只跑 Lean 回放（约 30 秒） |

Steam 安装和真实存档都只读访问。除新增的 `.lean` 文件外，仓库里没有写入任何东西。

## 结果

```
TOTAL 1929/1929 frames, 21/21 craft cases
```

* **比较的字段。** 每帧比较投射物的这些字段：`position`、`velocity`（Float32 位模式），`active`、`alpha`、`timeLeft`、`frame`、`frameCounter`、`direction`、`spriteDirection`。还比较 `player.chest`、`Main.playerInventory`，以及使用召唤物时的 `itemAnimation`/`itemTime`。
* **Void Bag（734）。** 11 个场景共 711 帧，全部位级一致。
* **Money Trough（525）。** 5 个场景共 770 帧，全部位级一致。
* **Chester（960）。** 3 个场景共 448 帧。Lean 没有实现 aiStyle 26（宠物 AI），所以这几个场景把原版位置注入回放，只验证交互、存储开关和保持打开。
* **制作可见性。** `Recipe._recipeChests` 的银行部分，Void Bag 14 例、Money Trough 7 例，全部一致。
* **确定性。** 重跑采集后，轨迹逐字节相同（JSON 的 `doc` 文案除外）。

## 核对过的原版语义

### UseItem 与时序

* **物品参数。**

  | 物品 | useTime / useAnimation | useStyle | autoReuse | shootSpeed | 生成的投射物 | 其他 |
  |---|---|---|---|---|---|---|
  | 4131 Void Bag（开） | 28 | 1 | false | 4 | 734 | |
  | 5325 Void Bag（关） | 28 | 1 | false | 4 | 734 | |
  | 3213 Money Trough | 28 | 1 | false | 4 | 525 | |
  | 5098 Eye Bone | 20 | 1 | false | 0 | 960 | buffType 331，noMelee |

* **开火帧。** 按下的那一帧开火：`itemAnimation = use−1`，`itemTime = use`。之后两者每帧减 1。
* **按住不放只开火一次。** 再次使用必须先松开（`releaseUseItem`）。见 `vl_hold_use`：按住 70 帧，只生成一个。
* **玩家朝向。** 开火帧里由鼠标决定：鼠标 X 大于中心 X 时为 1，否则为 −1。回放直接取这个值作为输入。

### 瞄点与出生（`ItemCheck_Shoot`、`NewProjectile`）

* **发射原点。** `RotatedRelativePoint(MountedCenter)`，站立时等于 `position + (width/2, height/2)`。
* **方向向量。** `dx = (float)mouseX + screenPosition.X − origin.X`，`dy` 同理。`len = (float)Math.Sqrt(dx²+dy²)`。
* **零向量特例。** 当 `dx = dy = 0`（或两者都是 NaN）时，速度为 `(direction·speed, 0)`。见 `vl_aim_center`：鼠标正好在原点，玩家朝向 −1，速度为 `(−4, 0)`。
* **出生位置。** `position = origin − size·0.5`，即碰撞箱以原点为中心。
* **出生当帧。** 当帧的 `UpdateProjectiles` 会先跑一次 AI 和移动，所以第一个快照里已经是 `timeLeft 10799`，734 的 alpha 已是 247。
* **Chester（宠物）。** 生成前先 `Kill` 掉自己已有的同类，新的那只通常落回原槽位（见 `eb_use_twice`）。

### 飞行、碰撞与 AI（`Projectile.Update`）

* **每帧顺序。** AI → `HandleMovement` → `AutomaticallyChangesDirection` → `if (!active) return` → `timeLeft--`；`timeLeft` 到 0 时 `Kill`。
* **移动。** 525 和 734 的 `tileCollide` 为 false，干燥时 `position += velocity`，用的是 AI 之后的速度。
* **朝向。** aiStyle 97 和 154 会被 `AutomaticallyChangesDirection` 改写为 `direction = vx<0 ? −1 : 1`；`spriteDirection` 不受影响。
* **734（`AI_154_VoidLens`）。**
  1. 先跑替换循环。
  2. `velocity *= 0.94f`，`direction = 1`。
  3. 每 5 tick 前进一帧，共 8 帧（`projFrames[734]=8`）。
  4. Opacity 每帧加 0.03，`alpha = (int)Clamp((1−op)·255, 0, 255)`，依次为 255→247→239…。
* **525（`aiStyle 97`）。**
  * **帧动画。** 先更新帧动画：`frameCounter < 4k` 时按 0,1,2,3,4,3,2,1 取帧，计满 32 后归 0（`projFrames[525]=5`）。
  * **漂移（`ai0 == 0`）。** `|v| < 0.1` 时速度置 0，`ai0 = 1`，`ai1 = 45`。否则 `v *= 0.94`，`direction = spriteDirection = sign(vx)`。
  * **悬停。** `spriteDirection` 朝向主人；`ai1++`；`ai1 > 0` 时 `vy −= 0.005`，否则 `vy += 0.005`；`ai1 >= 90` 时 `ai1 = −ai1`。
* **960。** aiStyle 26 为宠物 AI（`tileCollide` 为 true，20×20，`projFrames 20`，`timeLeft 18000`）。buff 存在期间每帧把 `timeLeft` 重设为 2。Lean 未实现这部分。

### 生命周期与替换

* **自然过期。** `timeLeft` 初值为 10800（Chester 为 18000），到 0 时 `Kill`。`Kill` 会把 `active` 置 false、`timeLeft` 置 0，位置和帧不变。
* **替换旧投射物。** 每个投射物在自己的 AI 开头遍历其他同 owner、同 type 的活动投射物。自己的 `timeLeft >= 对方` 就 `Kill` 对方，否则 `Kill` 自己。
  * **734 自杀后。** 立刻 return：不再缩放速度，也不更新帧。但这一帧仍会按旧速度移动一次（`vl_replace` t47）。
  * **525 自杀后。** 不 return，循环和后续 AI 照常执行（`mt_replace` 位级一致）。
* **开着时被替换或过期。** 跟踪引用（`TryGetActive` 校验同一投射物身份与 type）在下一帧失效，于是 `chest = −1` 并播放关闭音效。见 `vl_replace_while_open`（t52 → t53）以及 `vl_expire_while_open` / `mt_expire_while_open`。

### 靠近右键与自动关箱

* **调用位置与返回值。** 在 `Main.DrawProjDirect`（绘制端）调用 `TryInteractingWithVoidLens`（734）或 `TryInteractingWithMoneyTrough`（525 与 960 共用）。
* **能否交互的条件。**
  * 投射物处于活动状态。
  * 碰撞箱上离玩家中心最近的点换算成格后，落在 `IsInTileInteractionRange(Simple)` 内，即 `inToolRange body cell 5 3 0`。
  * 鼠标的 `ToPoint` 在碰撞箱内。
  * `!lastMouseInterface`。
* **悬停效果。**
  * 置 `HasInteractableObjectThatIsNotATile`，同帧之后的瓦片右键被吞掉。该标志在 `DoDraw` IL_127f 清零。
  * `noThrow`：734 为 2，其他为 4。
  * 光标图标：4131、3213 或 5098。
* **右键的触发条件。** 需要同时满足：
  * `Main.mouseRight && Main.mouseRightRelease`；
  * `Player.BlockInteractionWithProjectiles == 0`。它在启动和 `ToggleInv` 时被设为 3，`DoUpdate` 开头在"右键已抬起且已释放"的帧里递减。
* **右键效果。**
  * 消耗本次点击：`mouseRightRelease = false`。
  * `chest` 已等于本类索引（734 为 −5，525/960 为 −2）时，关闭，即 `chest = −1`，并播放关闭音效。
  * 否则打开：
    1. 734 还要求 `disableVoidBag < 0`（`vl_disabled`）；
    2. 设 `stackSplit = 600`；
    3. 设 `chest` 为本类索引；
    4. 设置跟踪引用（734 用 `voidLensChest`，525/960 用 `piggyBankProjTracker`）；
    5. `chestX/Y` 取投射物中心所在格；
    6. `playerInventory = true`；
    7. 播放打开音效。
* **何时可见。** 交互发生在绘制端，所以打开状态在下一帧的 Update 快照里才出现。
* **保持打开（`HandleBeingInChestRange`，在 `Player.Update` 内、移动之前）。**
  * `chest` 与跟踪引用的索引不一致时，丢弃引用。
  * 有引用时：投射物不存在就关闭；存在就把 `chestX/Y` 更新为碰撞箱最近点所在格（`(int)x/16`），超出 `Simple` 范围就关闭并播放关闭音效。
  * 此时跳过瓦片规则。
  * 玩家走远时，关闭比位置越界晚一帧（`vl_open_close_walk` t100，`mt_open_close_walk` t135）。
* **Chester 跟随时。** 存储保持打开（`eb_open_close_walk`：走 80 帧，`chest` 一直是 −2）。

### 同一份个人存储的开关语义

* **一个 `player.chest` 索引，两种入口。** 实体虚空保险库瓦片和传送门共用 −5，存钱罐瓦片和 Trough/Chester 共用 −2。
* **跨入口关闭。**
  * 用瓦片打开（`chest −5`、无跟踪引用）后，右键传送门会走"已等于索引"分支，直接关闭。
  * 用传送门打开后，右键瓦片也会关闭。这一帧没有悬停投射物，标志已清零，所以瓦片点击生效。
  * 见 `vl_vault_tile_same_storage` t71/t77/t81/t85，以及 `mt_piggy_tile_same_storage`。

### 制作取料可见性（`Recipe.CollectItemsFromChests`）

* **银行顺序。**
  1. 当前打开的容器；
  2. Void Vault，条件是 `useVoidBag`（0..57 格内有 stack>0 的 4131）且 `chest != −5`；
  3. `GetBanksInRangeOf(player, 600)`：先按槽位顺序遍历投射物，再扫瓦片，去重。
* **范围。** 以玩家中心格为中心的 79×79 方格（`(int)(600/16+2) = 39`），碰撞箱最近点所在格必须在其中。实测边界内外各差 1 格（左、右、上三个方向）。
* **闭袋屏蔽。** 0..57 格内有 stack>0 的 5325 时，`ContainerIndexToPlayerBank(−5)` 返回 false，传送门不再提供 bank4。
  * 如果同时还持有开袋，`useVoidBag` 仍会加入 bank4（`closed_and_open_bag`）。
  * stack 为 0 的闭袋不计（`closed_bag_stack0_slot0`）。
* **525/960 不受袋子影响。** 它们总是提供 −2（`mt_craft`）。
* **对应函数。** Lean 中为 `craftingBanks`；瓦片部分接 `OriginalBanks.nearby` 的结果。

## 原版素材、帧与音效编号

| | 734 Void Bag 传送门 | 525 Money Trough | 960 Chester |
|---|---|---|---|
| 投射物贴图 | `Images/Projectile_734.xnb`，竖排 8 帧，`Frame(1, 8, 0, frame)` | `Images/Projectile_525.xnb`，5 帧 | `Images/Projectile_960.xnb`，20 帧 |
| 碰撞箱、生命期 | 30×24，10800，alpha 由 255 渐显 | 30×24，10800，alpha 0 | 20×20，18000（宠物，每帧重设为 2） |
| 帧节奏 | 每 5 tick 一帧，循环 0–7 | 每 4 tick，0,1,2,3,4,3,2,1 | aiStyle 26 |
| 悬停描边 | `Images/Extra_93.xnb` | `Images/Extra_94.xnb` | `Images/Extra_244.xnb` |
| 光标/物品图标 | `Item_4131`（关闭态物品为 `Item_5325`） | `Item_3213` | `Item_5098`；buff 图标为 `Buff_331` |
| 使用音效（Item.UseSound） | `SoundID.Item130` = (2,130)，`Sounds/Item_130.xnb` | `Item59`，`Sounds/Item_59.xnb` | `Item2`，`Sounds/Item_2.xnb` |
| 打开 / 关闭音效 | `Item130` / `Item130` | `Item59` / `Item59` | `ChesterOpen` (42,251,×2)：`Sounds/Custom/chester_open_0/1`；`ChesterClose` (42,253,×2)：`chester_close_0/1` |

* **734 的绘制（`VoidLensHelper.DrawToDrawData`）。** `_position` 为 `Center`，`_opacity` 为 Opacity，`_frameNumber` 为 `frame`。分三层：
  1. 主体：颜色为 `Lerp(Lighting.GetColor(中心格), White, 0.5) × opacity`。
  2. 3 层残影（k = 0, 0.34, 0.68）：颜色为 `(127,50,127,0) × opacity × (0.3 + 0.1·cos(2π·t/5))`，`scale × 1.1`，偏移为 `ToRotationVector2(2π(t/5+k)) × (cos+2)`，其中 `t = GlobalTimeWrappedHourly`。
  3. 交互返回非 0 且平均亮度大于 10 时，叠加 `Extra_93`，颜色为 `Colors.GetSelectionGlowColor(返回==2, 亮度)`。
* **525/960 的描边。** 同样的亮度条件下叠加 `Extra_94` 或 `Extra_244`。
* **瓦片侧关箱音效。** 不属于本模块，供对照：`PlaySound(11)`，即 `Sounds/Menu_Close`。

## 调用位点（供 Session/Desktop 接线）

每帧顺序与原版一致，也与 `ReplayCore.lean` 驱动的顺序相同：

1. **`Main.DoUpdate` 开头。** 处理 `BlockInteractionWithProjectiles` 倒计时。它看的是上一帧结束时的 `mouseRight` / `mouseRightRelease`；随后才写入本帧的鼠标状态（`mouseRightRelease = 上帧右键未按下`）。
2. **`Player.Update`。**
   1. 瓦片右键（`OriginalSession`）。上一帧绘制端悬停了投射物时（`Click.blocksTiles`）跳过。
   2. `Use.step kind held`；开火时依次调用 `summon slots (spawn kind serial (shootOrigin body) (aimVelocity origin (mouseWorld mx my screen) direction kind.shootSpeed))`。
   3. `keepOpen storage bodyBeforeMove slots`；返回 `tracked = false` 时走 `OriginalBanks.inOpenRange`。
3. **`UpdateWorld_Projectiles`。** 调用 `updateAll slots (bodyCenter body).x`，传入移动后的玩家。
4. **`DoDraw`。** 先清 `blocksTiles`；按投射物绘制顺序对每个 525/734/960 调用 `interact`，再应用返回的 `Click`：
   * 写回 `storage`；
   * `consumed` 时置 `mouseRightRelease = false`；
   * 播放 `sound`；
   * 设置光标图标；
   * 写入 `stackSplit`。
   最后执行 InterfaceLogic3：背包关闭时 `chest = −1`。
5. **制作。** `craftingBanks storage body inventory slots (OriginalBanks.nearby terrain body inventory)`，结果后面再接世界箱子。

`OriginalSession.OpenStorage` 目前只有 `.chest` / `.bank Placed`。传送门打开的状态需要再加一种（例如 `.portal kind serial`），或者直接保存模块里的 `Storage`；这部分由你负责接线。

## 未覆盖与限制

* **Chester 的 aiStyle 26 运动。** 包括跟随、行走、跳跃和瓦片碰撞。轨迹已采集（`eb_*`），可以作为后续的实现依据。
* **水、岩浆、微光中的移动。** `UpdatePosition` 在潮湿时使用 AI 之前的速度。
* **原点修正。** `gfxOffY`（斜坡、台阶）、坐骑和重力翻转对原点的修正。
* **输入方式。** 智能光标和手柄路径（`SmartInteractProj`）。
* **多人。**
* **槽位竞争。** 1000 个槽位里其他投射物的占用由 Session 维护；模块只假设"取第一个不活动槽位"。
* **复用了既有判定的部分。** 物品时序之外的 `ItemCheck` 细节，例如玩家朝向的决定，仍取原版输入。`IsInTileInteractionRange(Simple)` 复用 `OriginalMining.inToolRange … 5 3 0`，与 `OriginalBanks` 的口径一致，在本组轨迹中逐帧吻合。
