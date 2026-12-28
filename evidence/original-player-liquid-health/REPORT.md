# 呼吸、溺水与岩浆接触的生命结算（Terraria 1.4.5.8 单人 Classic，无装备）

## 结论

- **模块。** 新增 `Lean4Terria/OriginalPlayerLiquidHealth.lean`，只 import `OriginalPlayerWet`、`OriginalTileRules`、`UnifiedRandom`。
  - 公开接口都是纯函数：`Health`、`Health.step`、`Health.stepOn`，以及分阶段的 `beginFrame`、`liquidChecks`、`afterWet`、`deadFrame`。
  - 碰撞探针：`drownCollision`、`lavaCollision`；入水判定复用 `OriginalPlayerWet.wetCollision`。
- **对照结果。** 12 个原版场景共 5,875 帧逐帧一致（`out/compare.log`，12/12），比较的字段：
  - 生命：`statLife`、`statLifeMax2`、`lifeRegen`、`lifeRegenCount`、`lifeRegenTime`（float32 位模式）；
  - 呼吸：`breath`、`breathCD`；
  - 受伤与冷却：`immune`、`immuneTime`、`hurtCooldowns[0..5]`、`lavaTime`、`lavaMax`；
  - 增益：`buffType[0..43]`、`buffTime[0..43]`；
  - 状态：`lavaWet`、`dead`、`respawnTimer`。
- **随机数。** 玩家阶段随机流的抽取次数，在活着且不跨越液面的每一帧都对上，扣除的是本模块之外的那部分（每帧 3 次）。
- **逐帧闭环。** 先做的是水中溺水（`water_drown_full`，1,780 帧），之后扩展到蜂蜜、恢复、岩浆和死亡边界。
- **顺序反证。** 把每帧的探针输入换成本帧结束时的位置和速度，只有 7/12 个场景、4,299/5,875 帧一致（`out/compare.order-end.log`）。由此确认：探针读的是帧开始时的状态。
- **确定性。** 原版采集完整重跑一遍，12 个 JSON 逐项相同（不计耗时字段）。
- **只读与未改动。** Steam 安装、真实世界和角色存档只读；世界是私有只读副本，角色是内存中新建的。以下都没有改动或使用：Session、Desktop、其他会话的源码、仓库 lakefile、`.lake/build`；本轮没有提交。

## 1. 原版逻辑与 `Player.Update` 里的先后（IL 在 `probe/il/`，共 24 份）

活着的玩家，每帧按以下 IL 偏移顺序执行：

| 顺序 | IL | 方法 | 本模块 |
|---|---|---|---|
| 1 | IL_1f08 | `UpdateImmunity`：`immuneTime−1`，到 0 时取消 `immune`；`hurtCooldowns[i]>0` 的各减 1 | `beginFrame` |
| 2 | IL_2006 | `ResetEffects`：`lifeRegen=0`、`statLifeMax2=statLifeMax`、清 `onFire`/`honey`、`lavaMax=0` | `beginFrame` |
| 3 | IL_2281 | `UpdateBuffs`：每个增益先减 1 刻，再设标志（24 → `onFire`，48 → `honey`） | `beginFrame` |
| 4 | IL_23c5 | 删除时间到 0 的增益（`DelBuff`，后面的往前补位） | `beginFrame` |
| 5 | IL_3228 | `UpdateLifeRegen` | `updateLifeRegen` |
| 6 | — | 水平移动、跳跃、`GrappleMovement` | — |
| 7 | IL_7270 | `CheckDrowning` | `liquidChecks` |
| 8 | IL_72c1–7418 | 岩浆段：`LavaCollision`、`lavaTime`、`Hurt`、着火 | `liquidChecks` |
| 9 | IL_7445 | `Collision.WetCollision`（`OriginalPlayerWet`）。之后：蜂蜜加 Honey 增益 1800 刻（IL_752d）；碰到非岩浆液体时删除着火（IL_7542）；探针未判入水则 `lavaWet=false` | `afterWet` |
| 10 | IL_8ab8 | 移动碰撞（`WetCollision`/`DryCollision`），位置在这里更新 | — |
| 11 | IL_8e4e | `ItemCheck` | — |
| 12 | IL_8e7a | `statLife` 截到 `statLifeMax2` | — |

所有玩家更新完之后，依次执行 `UpdateItems` 和 `WorldGen.UpdateWorld`；液体每两帧更新一次（`UpdateLiquid`）。

溺水、岩浆、入水三个探针读的都是帧开始时的位置，因为位置要到第 10 步才更新；`UpdateLifeRegen` 读的是帧开始时的 `velocity.X`。这一点有两条证据：

- 回放按这个顺序做才全部一致，换成帧末的值就会出错（第 4 节）；
- `lava_walk_400` 第 27 帧：`LavaCollision` 已经判中并扣了血，但更窄的 `WetCollision` 探针没判入水，所以这一帧结束时 `lavaWet` 为假。

死亡的玩家改为在 IL_0b4e 执行 `UpdateDead`，然后返回：清除非持久增益（就地清零，不补位）、`statLife=0`、`respawnTimer−1`，到 0 时调用 `Player.Spawn`。此时 `immune` 和 `hurtCooldowns` 不再变化。

### `CheckDrowning` 与 `DrownCollision`

- **判定框。** 头部框宽 ≤10、高 ≤12 像素，左上角在 (`position.X + width/2 − 5`, `position.Y − 2`)。
- **计入的液体。** 水和蜂蜜计入；岩浆和微光不计。最上一行的实心方块（不含平台）跳过。
- **液面。** 液面在格内下沉 `(256−liquid)/32·2` 像素，判定用严格不等式。
- **溺水时：**
  - 每帧 `breathCD+1`，到 `breathCDMax`（无装备为 7）时归零并 `breath−1`；
  - `breath ≤ 0` 后：`lifeRegenTime=0`、`breath=0`、`statLife−2`；
  - `statLife ≤ 0` 时调用 `KillMe(ByOther(1), 10)`。
- **不溺水时。** `breath+3`，上限 `breathMax` 200；`breathCD=0`。
- **随机数。** 溺水的每一帧抽一次 `Main.rand.Next(20)`；抽到 0、且不在岩浆或蜂蜜里时生成气泡尘，这一步只在客户端执行。

### 岩浆段与 `Hurt`

- **判定。** `lavaWet = LavaCollision(position, width, height)`，判定盒是整个身体，岩浆液面同样下沉。
- **在岩浆中、无岩浆免疫、`hurtCooldowns[Lava(4)] ≤ 0` 时：**
  - `lavaTime > 0` 则减 1；
  - 否则调用 `Hurt(ByOther(2), 80, 0, …, cooldown Lava, dodgeable)`，伤害大于 0 时再加着火 420 刻。
- **不在岩浆中。** `lavaTime` 增长到 `lavaMax`，并截在 `lavaMax`；无装备时 `lavaMax=0`，所以一直是 0。
- **`Hurt` 的这条路径：**
  - **伤害。** `CalculateDamagePlayersTake`，Classic 下为 `80 − 防御·0.5`，至少 1；
  - **扣血与冷却。** 生成一条 `CombatText`（2 次抽取），`statLife −= 伤害`；冷却计数原为 0 时，`hurtCooldowns[Lava] = 40`（伤害为 1 时是 20）；`lifeRegenTime=0`；
  - **未死。** 血尘循环 `ceil(伤害/statLifeMax2·100)` 次，每次先 `NextFloat`，再 `Dust.NewDust`（专用服务器上 `NewDust` 直接返回，但 `NextFloat` 已经抽了）；
  - **死亡。** `statLife=0`，调用 `KillMe(ByOther(2))`；
  - **不经过的分支。** `immune` 只在通用冷却（General）下设置，岩浆不经过；出生时的无敌也挡不住岩浆。

### `UpdateLifeRegen`（无装备）

- **着火。** `lifeRegen` 先截到 ≤0，`lifeRegenTime=0`，再 `lifeRegen−8`。
- **Honey 增益：**
  - `lifeRegen` 为负时 +4，但不超过 0；
  - 另外 `lifeRegenTime+2`、`lifeRegen+2`。
- **自然回复。** `lifeRegenTime+1`；它每跨过 300、600、900、1200、1500、1800、2400、3000 中的一个阈值，回复量 +1；达到 3600 时再 +1，并把 `lifeRegenTime` 截在 3600。
- **系数。** 站立（`velocity.X == 0`）×1.25，移动 ×0.5；再乘 `statLifeMax2/400·0.85+0.15`（float32）。
- **取整。** `Math.Round` 按银行家舍入，结果加到 `lifeRegen`。
- **计数。** `lifeRegenCount += lifeRegen`：
  - 每满 +120，`statLife+1`；
  - 每满 −120，`HurtLifeRegen(min(count/−120, 4))`，伴随一条 `CombatText`（2 次抽取）；
  - 生命归零时调用 `KillMe(ByOther(8))`，即烧死。

## 2. 采集方法

- **宿主与复现。** 私有 Mono 宿主由只读的 Steam 安装重建，读档复现沿用前几轮的做法。
- **角色。** 内存中新建的 Classic 本地玩家 1，出生后放到天空平台夹具上：石台在 (1000, 100)，地面 y 110，玩家身体 x 1008–1009、y 107–109。
- **液体。** 用 SETLIQ 写入，不加入队列，所以液体不会流动。
- **每帧流程。** 与水桶那一轮相同：
  1. `SwapRandom("UpdatePlayers")`，写入按键；
  2. 真正的 `Player.Update(1)`；
  3. `SwapRandom("UpdateItems")` 和 `UpdateWorld_Items`；
  4. 隔一帧执行一次 `UpdateLiquid`。
- **每帧记录。** 第 0 帧（开始前）和每帧结束时记录：
  - 31 个玩家字段：位置、速度、液体标志、呼吸、生命、回复、免疫、岩浆、死亡、控制键等；
  - `buffType`、`buffTime`、`hurtCooldowns` 三个数组（反射转储）；
  - 玩家随机流的 SeedArray，由此算出每帧抽取次数。
- **新增宿主操作 90–97。** 用于构造对象：未初始化对象、存取槽、写对象字段、建数组、写数组元素、写静态字段，以及调用非公开构造函数。
  - 用途：给 `FontAssets.CombatText` 填一个没有字形的 `DynamicSpriteFont` 资源，使 `CombatText.NewText` 在专用宿主上也能走完原版代码，包括它的 2 次抽取。
  - 原因：不填会因为缺字体而在 `MeasureString` 抛空引用。
  - 另试过把整帧切到客户端模式（`dedServ=false`），但 `CaptureManager` 需要图形设备，无法运行。

## 3. 场景与结果（12/12，5,875/5,875 帧）

| 场景 | 帧数 | 内容与原版结果 |
|---|---|---|
| `water_drown_full` | 1780 | 第 1 帧就在水下，无输入。呼吸每 7 帧减 1，第 1400 帧到 0，同一帧第一次扣 2 血；第 1743 帧溺死；之后 37 个死亡帧，`respawnTimer` 从 600 递减 |
| `water_recover` | 670 | 水下 300 帧后向右走出：第 359 帧离水（呼吸 152），每帧 +3，第 375 帧回到 200；第 536 帧走回水里，第 542 帧呼吸开始下降 |
| `water_death_quick` | 100 | 初始呼吸 1、生命 5：先扣 2 血，第 21 帧死亡，之后都是死亡帧 |
| `honey_drown` | 600 | 蜂蜜，初始呼吸 20：Honey 增益每帧重置为 1800，`lifeRegen` +2。第 140 帧呼吸耗尽；每 7 帧扣 2 血，同时每 60 帧回 1 血；第 504 帧死亡 |
| `honey_recover` | 610 | 蜂蜜中溺水后走出：第 299 帧离开（呼吸 161），第 312 帧回到 200；离开后 Honey 增益继续倒计时 |
| `wet_head_dry` | 200 | 只有第 8–9 行有水：身体在水里、头在外面，`wet` 为真，呼吸保持 200 |
| `head_liquid_1` | 40 | 头所在的第 7 行只有 1 点液量：`DrownCollision` 仍判溺水 |
| `lava_stand` | 80 | 第 1 帧就在岩浆里：扣 80 血，冷却 40，着火 420，出生无敌挡不住。第 41 帧冷却结束，第二次受伤致死 |
| `lava_walk_400` | 575 | 生命上限 400，走过 3 格宽的岩浆带（约 40 帧）：带内冷却到期，共受伤两次（400 → 320 → 238）。之后着火燃烧（每 15 帧 −1），着火结束后开始自然回复 |
| `lava_burn_death` | 360 | 生命 90，走过 1 格岩浆：受伤一次剩 10，之后着火烧死（第 184 帧，`UpdateLifeRegen` 调用 `KillMe`） |
| `lava_then_water` | 160 | 先过岩浆、再进水：第 62 帧入水时着火被水移除（IL_7542） |
| `dry_control` | 700 | 无液体的对照：每帧 3 次抽取，第 254 帧多 5 次 |

每帧比较的字段见「结论」。随机数抽取次数：

- **怎么比。** 原版每帧的总抽取数减去 Lean 的抽取数，应该等于本模块之外的部分：活着时每帧 3 次（第 1 帧 5 次），死亡帧 0 次。所有场景的这类帧全部吻合。
- **单列、不参与比较的帧：**
  - `KillMe` 所在的死亡帧：血块、尘、墓碑等的抽取，不由本模块负责；
  - 跨越液面的帧：入水和出水的水花尘，属于 `OriginalPlayerWet`，那边也没有建模；
  - 一个与液体无关的 +5 事件：`dry_control` 的第 254 帧同样出现。它属于 `Player.Update` 的其他部分，来源未查明。

## 4. 原版导出与实际回放的区分

- **回放输入。** 只有三样：
  - 第 0 帧的玩家字段，作为初始状态；
  - 每帧开始时的位置和 `velocity.X`，即原版上一帧结束时的值；
  - 用夹具重建的地形：解码世界副本，再覆盖平台、方块和液体。

  溺水、岩浆、入水三个判定都由 Lean 在这份地形上自己计算。
- **只采集、未回放：**
  - 位置和速度本身：属于 `OriginalPlayerWet` 和移动模块；
  - `wetCount` 与控制键；
  - 死亡帧里 `KillMe` 的抽取；
  - 复活时的 `Player.Spawn`。

  后两项只以 `Event.died` 和 `Event.respawn` 的形式给出。
- **顺序反证。** 环境变量 `HEALTH_ORDER=end` 让回放改用本帧结束时的位置和速度：
  - 岩浆受伤会提前一帧（第 26 帧，原版是第 27 帧）；
  - `honey_recover` 第 201 帧的移动系数随之出错；
  - 原地不动的场景不受影响。

  结果见 `out/compare.order-end.log`（7/12）。
- **没有模型、也无法在专用宿主上实测的部分：**
  - 客户端才有的气泡尘和血尘的 `Dust.NewDust` 抽取；
  - 受伤和溺水音效的音调抽取。

  专用服务器上这些都直接返回。
- **范围外：**
  - 装备：呼吸芦苇、潜水头盔、鳃、熔岩护身符、黑曜石玫瑰、闪耀石、护甲防御等；
  - 专家和大师模式，微光，坐骑；
  - 多人模式；
  - 出生与复活后的状态：由 `Spawn` 设定。

## 5. 重跑与存档

```
.lake/original-player-liquid-health/run.sh               # 原版采集 → Lean 回放 → 对照 → 顺序反证 → Session 调用编译检查
.lake/original-player-liquid-health/run.sh --no-vanilla  # 只用已存的原版记录（约 20 秒）
.lake/original-player-liquid-health/run.sh lava_stand    # 只跑指定场景
```

- `probe/`：
  - 宿主：`tools/build_host.py` 新增操作 88–97，`tools/ilasm_mini.py` 新增 `isinst` 指令；
  - 只读的世界副本 `work/seed42_health.wld`；
  - 采集脚本 `hlib.py`、场景 `scen.py`、对照脚本 `compare.py`；
  - `il/`：24 份 IL。
- `out/`：
  - `vanilla/`：12 个原版场景的记录；
  - `lean/`：对应的 Lean 回放输出；
  - `compare.log`、`compare.order-end.log`、`SHA256SUMS`。
- `replay/`：独立的 Lake 包，只在 `replay/.lake` 里构建。包含：
  - 回放程序 `health-replay`；
  - `SessionCheck`：建议的 Session 调用，已对当前的 `OriginalSession` 编译通过。中途有一次，因为另一个会话正在修改共享的 `OriginalCrafting`，导入链暂时编译不过；`run.sh` 会如实报告这种情况。
- `evidence/`：
  - `vanilla-pass1/`：第一次采集。其中两个「出水」场景走得不够远，没有真正出水；两个岩浆行走场景在第一版里没能走出岩浆。这些都已在最终版改正；
  - `final/`：最终的原版和 Lean 输出、两份对照日志、脚本、模块快照，以及 `SHA256SUMS`。
