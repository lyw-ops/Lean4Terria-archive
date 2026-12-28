# Terraria 1.4.5.8 Classic 愤怒骷髅

[OriginalAngryBones.lean](../../Lean4Terria/OriginalAngryBones.lean) 实现普通、短型、大骨架、大型、肌肉和头盔型六个 netID 的出生及干地地牢更新。六组原版 `NPC.NewNPC` 实测核对了规则、尺寸、浮点出生坐标、生命、攻击、防御、击退抗性、尺寸倍率、掉落价值、槽权重和初始标志。[出生默认值](controlled-42-nvwhahqo/births.json)

## 自然出生与连续对照

| 原版场景 | 自然出生事件 | 敌怪更新 | 地形观测 |
| --- | --- | ---: | --- |
| [种子 42，玩家站位 (3500, 543)](natural-42-9cypuvpc/native.json) | 第 2,070 tick，槽 0，295，锚点 (56232, 9376) | 1,131 | 原版地牢砖和墙，步行、下落、跨缺口跳跃 |
| [种子 49，玩家站位 (3501, 543)](natural-49-auqajgq7/native.json) | 第 1,164 tick，槽 2，296，锚点 (56184, 9376) | 1,437 | 原版地形的坡面子阶段调整了 26 次位置 |
| [种子 49，玩家站位 (3494, 586)](natural-49-8eyzqqr9/native.json) | 第 1,738 tick，槽 0，31，锚点 (55992, 8688)。第 2,022 tick，槽 2，294，锚点 (56024, 8688) | 2,642 | 31 一次坡面修正。294 十次坡面修正，第 2,199 和 2,288 tick 各有一次内联台阶抬升 |

三个场景均加载同一份原版小世界地形，修改私有世界副本的骷髅王胜利位和所列种子字符串。玩家按表固定在真实地牢墙前，使用保留的现场信息运行同版原版刷怪阶段、NPC 阶段、投射物、时钟和群系扫描。固定目标省略 `Player.Update`。此前的完整玩家更新在死亡重生时进入了需要照明对象的桌面相机路径。这里保持原版刷怪率、选址和 NPC 逻辑，记录实际 `Spawner.SpawnNPC` 的像素锚点和返回槽号。表内四次出生脚下均为粉地牢砖 44，背景墙为 96。

玩家站位 (3494, 586) 的第一处实现差异是第 2,021 tick，槽 0 的普通愤怒骷髅将 `ai[3]` 从 59 加到 60。原版从该帧起进入摆脱阻挡路径，同时跳过声音的 `Next(1000)`，使后一槽拿到正确的随机状态。修正后继续通过第 3,200 tick。在该场景的第 2,199 tick，大型变体 294 的 AI 将 Y 从 8537.7998046875 抬到 8536，下一阶段轮到通用重力与瓦片碰撞。

## 受控站位

四组受控场景在原版地牢的不同锚点直接调用 `NPC.NewNPC`，每组对六种变体各回放 160 帧。地砖、坡面和墙取自未经地形编辑的世界副本。

- [起始房间](controlled-42-nvwhahqo/native.json)验证六种变体的贴近跳扑、目标转向和动画。
- [斜坡与台阶](controlled-42-fk033mi6/native.json)从 (3498, 538) 出生，向 (3489, 535) 移动。六种变体在第 20 或 21 tick 抬升 16 像素。原版坡面子阶段调整了 53 次位置。
- [下层通道](controlled-42-u_g0wcag/native.json)及[反向追踪](controlled-42-_srhw46f/native.json)验证了同一片原版通道的左右移动、落差和墙面碰撞。

通过 **5,210 次自然更新、3,840 次受控更新和 6 组出生默认值**。每槽从实际出生锚点初始化，此后逐帧沿用 Lean 状态。位置、速度、旧位置、旧速度、朝向、目标矩形、碰撞和台阶标志、四个 AI 槽、存活计时、动画行与旋转均核对。动画计数用双精度推进，比较采样器读回的 Float32 位。另逐槽核对零次或一次声音抽取及完整 RNG 表。其他 NPC 槽的随机消耗采用采样给出的入槽状态。[验证日志](results.log)

## 接入

```lean
OriginalAngryBones.spawn (netId x y : Int) : Option Enemy
OriginalAngryBones.update
  (world : OriginalGreenSlime.World)
  (players : Array OriginalGreenSlime.Player)
  (rng : OriginalGreenSlime.Rng)
  (enemy : Enemy) : Except String Step
```

- `spawn` 使用原版像素锚点，调用者负责共用 NPC 槽。−13 与 −14 的 `npcType` 均为 31，保留各自的 `netId`、尺寸、倍率和槽权重。
- 按 `UpdateNPCs` 的实际槽顺序传入 `rng`，把 `Step.enemy` 写回该槽、`Step.rng` 传到下一槽。`Step.nearby` 是活跃 NPC 对玩家计数的增量，`Step.ambientSound` 是命中原版声音抽取时的坐标。绘制用 `body.frameY` 的贴图行、`spriteDirection` 和 `scale`。
- 模块覆盖地下干地 Classic 的出生后动作和存活受击后的更新。死亡由战斗阶段处理。已入水或触液、真实门开合与地形编辑、地表行为仍有待覆盖。自然刷新记录覆盖 31 和 294–296，两个负 netID 由原版受控出生和整帧更新验证。

## 战斗、掉落和旗帜

使用同版桌面原版 `Terraria.exe` 的物理副本，以 `netMode = 0`、Classic、零运气、困难模式前和骷髅王已败的私有干地夹具采样。探针替换了无窗口宿主需要的字体与贴图元数据，记录随机调用和掉落规则，并跳过资源加载、广播与成就呈现。实际受击、更新、玩家接触、物品生成和旗帜计数都由原版方法执行。采样前后原版程序与世界源文件哈希一致。[战斗原版宿主](CombatProbe.cs) · [观测钩子](CombatPatch.cs) · [源文件哈希](combat-strike-y76z1ejk/input-integrity.json)

| 独立回放 | 样本 | 已核对 |
| --- | ---: | --- |
| [玩家打中骷髅](combat-strike-y76z1ejk/native.json) | 120 | 六种变体、24 次致死、朝向、暴击、不同力度和可见性。即刻核对伤害、生命、击退、受击与玩家归属字段。存活者再核对下一次 NPC 更新、AI 槽、动画与随机表。致死者核对骨尘、掉落、旗帜与随机表。 |
| [玩家被骷髅碰撞](combat-contact-19ca0adt/native.json) | 48 | 原版 `Player.Update_NPCCollision` 的非致死普通伤害、四档防御、两侧击退、已免疫门槛、免疫刻数、恢复计时、668 个血尘及随机表。 |
| [死亡掉落](combat-loot-q_2meoox/native.json) | 1,014 | 六种变体的 `NPCLoot` 与带玩家归属的 `checkDead`。3,548 个物品出生记录的 ID、数量、前缀、浮点坐标与速度，以及随机表。 |
| [旗帜计数](combat-banner-i0jeyg3d/native.json) | 288 | 六种变体共用一项计数，覆盖第 49、50、51、100 和 150 杀、领取数 0、1、9,998 和 9,999，以及已有或未设新标记。原版更新无随机抽取。 |

远离镜头的致死样本跳过骨尘，仍观测到五次尸体碎片请求共十个随机抽取。实心粉地牢砖 44 属于原版已加载地形的碰撞表，无窗口初始化遗漏这条标志会使第一个存活样本漏触发跳扑。另有一轮浅地图探针把地牢放进了实际的 Cascade 掉落深度。原版 `YoyoCascade.CanDrop` 检查 `NPC.position.Y / 16 > maxTilesY - 350`，并要求已取得玩家目标等条件。普通地牢夹具用 600 格高度将地面放在阈值以上，保持玩家和骷髅的相对位置不变。[原版 Cascade 门槛](il/YoyoCascade.CanDrop.il) · [深层样本](combat-strike-h2ikg4hx/native.json) · [最终回放日志](combat-results.log)

### 掉落顺序

六种变体先各自抽取 Ancient Necro Helmet (959，1/450) 和 Clothier Voodoo Doll (1307，1/300)。随后依次尝试 Bone Wand (932，1/250)、Tally Counter (3095，1/100) 和金钥匙 (327，1/65)，前一项抽取失败才进入下一项，全部失败时 Classic 掉 1–3 根骨头。Tally Counter 使用共享原版饰品前缀池，样本观测到 62 和 64。之后结算铜银钱币，以及按玩家生命、魔力缺口生成的心和星。[原版规则表](combat-rules-cikb51eu/native.json) · [带规则调用顺序的掉落实录](combat-loot-q_2meoox/native.json)

六种变体的旗帜共用索引 247、物品 3451，带玩家交互的击杀每 50 次增加一面可领取旗帜，最多积攒 9,999 面。计数在上限时仍增长。增加领取数时，如果增加前的领取数为零，设置新标记，否则沿用原标记。应把领取数和击杀数写回世界的同一个旗帜索引。[击杀记录原版指令](il/BannerSystem.AddNPCKillBy.il) · [领取标记原版指令](il/BannerSystem.AddClaimableBanner.il)

### 正式入口的接线

```lean
Enemy.toCombatNpc (n : Enemy) (playerSlot : Nat := 0) : OriginalStarterMelee.Npc
Enemy.applyHit (n : Enemy) (hit : OriginalStarterMelee.Npc)
  (playerSlot : Nat := 0) (credited : Bool := true) : Enemy
hitEffects (pool : OriginalForestGuideArrow.DustPool) (freeGoreSlots : Nat)
  (hitDirection dealt : Int) (n : OriginalStarterMelee.Npc) (rng : UnifiedRandom) : HitEffects
dropLoot (env : OriginalCombat.Loot.Context) (n : Enemy) (rng : UnifiedRandom) : OriginalCombat.Loot.Result
contact (enemy : Enemy) (body : OriginalPlayerCollision.Body)
  (health : OriginalPlayerLiquidHealth.Health) (defense : Int)
  (pool : OriginalForestGuideArrow.DustPool) (rng : UnifiedRandom) : Option ContactHit
BannerProgress.recordKill (before : BannerProgress) : BannerProgress
```

- 共享槽用 `toCombatNpc` 走已有命中流程，先结算暴击、伤害、击退和战斗文字，再把该随机流传给 `hitEffects`，致死时继续传给 `dropLoot`。同一次受击用 `applyHit` 写回槽，下一次 NPC 更新用 `justHit` 清掉卡住计数，并保留这次击退速度。玩家近战和有资格获得归属的投射物各自在击杀事件计数一次。原版在掉落阶段检查是否已有玩家交互。 [战斗槽接线](../../Lean4Terria/OriginalCombat.lean)
- 接触使用当前玩家防御、免疫和粒子池。保留返回的血尘和随机状态。生命为零时走已有玩家死亡处理。世界副本更新索引 247 的击杀和领取数。 [读档和导出](../../Lean4Terria/OriginalSession.lean)

独立回放还未覆盖致死接触后的玩家死亡与墓碑、完整尸体碎片生命周期、旗帜领取界面和存档往返，也未覆盖困难模式、节日、深层 Cascade、非零运气及玩家的旗帜战斗加成。正常桌面入口上的连续遭遇、击杀和拾取由接线验收处理。

## 复跑

在仓库根目录执行。回放通过私有编译目录使用现有依赖模块。

```sh
fixture="$PWD/.lake/original-angry-bones"
bash "$fixture/replay.sh"
bash "$fixture/combat_replay.sh"
bash "$fixture/combat_replay.sh" strike "$fixture/combat-strike-y76z1ejk/native.json"
bash "$fixture/replay.sh" --diagnose "$fixture/natural-49-8eyzqqr9/native.json"
python3 -B -I "$fixture/route.py" "$fixture/natural-49-8eyzqqr9/native.json" 2021 --slot 0
python3 -B -I "$fixture/capture.py" natural --seed 42 --player 3500 543 --frames 3200
python3 -B -I "$fixture/capture.py" natural --seed 49 --player 3494 586 --frames 3200
python3 -B -I "$fixture/capture.py" controlled --anchor 3498 538 --player 3489 535 --frames 160
python3 -B -I "$fixture/combat_capture.py" strike
```

原版采样使用物理副本和无窗口私有宿主。两个独立复采在新增坡面观测之外复现了相同的出生、地形和更新记录。Steam 的两份原版可执行文件和世界源文件前后 SHA-256 一致。[自然场景哈希](natural-49-8eyzqqr9/input-integrity.json) · [受控场景哈希](controlled-42-fk033mi6/input-integrity.json)
