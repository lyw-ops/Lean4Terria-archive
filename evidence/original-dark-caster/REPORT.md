# Terraria 1.4.5.8 Classic 暗黑施法者与水球

[独立 Lean 模块](../../Lean4Terria/OriginalDarkCaster.lean)实现暗黑施法者 32 和水球 33 的出生及普通干地 NPC 更新。水球在原版占用 NPC 槽。出生时速度为零，在首次槽位更新时瞄准，之后按该方向以约每刻 6 像素穿过地形。 [原版 Wiki](https://terraria.wiki.gg/wiki/Water_Sphere) · [原版 `NPC.AI`](il/NPC.AI.il)

## 原版对照

用本机 1.4.5.8 原版二进制的物理副本运行无窗口 Classic 单人宿主。地形来自种子 42 的完整小世界，两个样本用私有副本设置骷髅王胜利位和所列种子字符串。玩家固定站在原版地牢，省略角色输入、死亡和重生相机，保留原版刷怪、NPC 槽、投射物、时钟和群系扫描阶段。宿主记录每个目标槽前后的状态和完整随机表，并记录实际 `Spawner.SpawnNPC` 与 `NPC.NewNPC` 参数和返回槽。 [采集脚本](capture.py) · [原版观测钩子](Patch.cs)

| 轨迹 | 施法者自然出生 | 选址和传送 | 水球出生 | 施法者更新 | 水球更新 |
| --- | --- | --- | ---: | ---: | ---: |
| [种子 49，玩家站位 (3494, 586)](natural-49-vy2u262k/native.json) | 第 2,716 刻，槽 3，像素锚点 (56024, 8688) | 第 2,865 和 3,514 刻选中 (3510, 586) 和 (3509, 586) | 3 | 860 | 924 |
| [种子 61，玩家站位 (3501, 543)](natural-61-819ee41k/native.json) | 第 2,037 刻，槽 2，像素锚点 (56216, 9376) | 第 2,186 和 2,835 刻选中 (3490, 535) 和 (3486, 558) | 6 | 1,414 | 1,831 |

从原版出生锚点构造 Lean 槽状态，逐帧沿用 Lean 的上一状态。其余 NPC 的随机消耗由原版入槽快照提供。对照核对位置、速度、上帧位置与速度、目标、朝向、旋转、动画行、碰撞、AI 槽、生命、存活计时和完整 RNG 表。自然轨迹通过 **2,274 次施法者更新、2,755 次水球更新、4 次传送和 9 次水球出生**。水球中心有 1,599 帧处于实心格内，8 次退场与原版一致，包含退场后的槽位复用。另用两次受控 `NewNPC` 核对出生默认值，其中施法者 50 生命、2 防御、击退系数 0.6，水球 1 生命、0 防御、击退系数 0。 [出生样本](controlled-61-868vij80/births.json) · [回放日志](results.log)

- **传送**。时钟从 500 起步，首次更新到 501，到 650 时重置为 1 并选址。对四次落点分别检查了原版从第 4、7、11、14 次抽取的候选开始成功的路径。选址在目标周围 41×41 区域抽样，逐列向下寻找地面，并检查地牢墙、岩浆、3×4 净空，以及玩家当前和沿速度外推 20 刻的矩形并集。下一刻实际移动，重置速度和落点字段。 [原版选址](il/NPC.AI_AttemptToFindTeleportSpot.il) · [原版净空](il/Collision.SolidTiles.il)
- **蓄力和受击**。时钟在 100、200、300 且玩家距离满足门槛时进入蓄力。倒数到 25 时创建水球。另用受控样本在 `ai[0] = 103, ai[1] = 26` 执行原版 `StrikeNPC_Inner`，伤害为 5，施法时钟变为 400，已蓄好的水球仍在下一次更新射出。两组受控场景共对齐 12 次施法者更新和 10 次水球更新。 [原版受击规则](il/NPC.StrikeNPC_Inner.il) · [受击样本](shot-order-61-qjoafnwc/native.json)
- **槽位顺序**。自然样本的水球都分到施法者之后的槽，同刻开始移动。受控样本从槽 12 发射，原版在第 1 刻把水球放入槽 2，水球在第 2 刻才开始瞄准和移动。水球每次 AI 先把存活计时压到最多 100，之后通用活性检查在玩家屏幕范围内可刷新计时。原版计数明确排除水球的刷怪槽权重。 [低槽样本](shot-order-61-asqtgp1v/native.json) · [出生方法](il/NPC.NewNPC.il) · [退场计时](il/NPC.EncourageDespawn.il)

## 正式入口的接线

```lean
spawn (netId x y : Int) : Option Enemy
update (arena : Arena) (players : Array OriginalGreenSlime.Player)
  (random : UnifiedRandom) (enemy : Enemy) (dustPool : DustPool := { enabled := false }) :
  Except String Step
Enemy.toCombatNpc (enemy : Enemy) (playerSlot : Nat := 0) : OriginalStarterMelee.Npc
Enemy.applyStrike (enemy : Enemy) (hit : OriginalStarterMelee.Npc)
  (players : Array OriginalGreenSlime.Player) (playerSlot : Nat := 0) (credited : Bool := true) : Enemy
```

- `OriginalForestSpawn` 已能选择 32。正式出生分支把像素锚点传给 `spawn 32`，放进既有 NPC 槽。槽循环给 `Arena` 传地图、玩家速度和当前场景是否有骷髅王，串接 `Step.random`，并把 `Step.nearby` 加入附近敌怪权重。 [已有选型](../../Lean4Terria/OriginalForestSpawn.lean)
- `Step.sphere` 记录实际生成请求。用当前正在遍历的演员数组与保护计时选空槽，用 `request.enemy` 写入同一个数组。同帧是否更新由槽号决定，循环上限要能覆盖本轮新分配的高槽。满槽时跳过出生。已有 `State.firstSpawnSlot` 和 `setActor` 可用于分配和保护。 [共用槽实现](../../Lean4Terria/OriginalCombat.lean)
- `Enemy.toCombatNpc` 提供现有命中系统需要的状态。只在实际命中后调用 `applyStrike`，并以玩家当前状态重设施法者的目标。接触、死亡掉落和旗帜的接口见下节。
- `Step.castSounds` 提供传送两端和发射时的 Item8 音效坐标。启用 `DustPool` 后，接口按原版顺序处理 type 172 的传送尘、水球尾迹和对应随机数。粒子出生、生命周期和绘制参数的独立桌面对照见下节。 [桌面尘粒初始化指令](il/desktop.Dust.NewDust.il)

本轮独立验证覆盖普通种子、Classic、干地、固定目标和一次受击边界。仍待覆盖移动目标的扫掠净空、连续 100 次候选全失败、满槽替换、液体、特殊种子及困难模式变体。正式 NPC 槽循环已接入，并通过 20 个原版阶段和 24 个正式接触用例。窗口、连续会话和存档另由集成夹具验收。 [正式槽循环](integration/slots.log) · [正式接触](integration/contact.log)

## 战斗、掉落与旗帜

在单人 Classic 私有桌面原版宿主执行 `Update_NPCCollision`、`UpdateImmunity`、`ItemCheck_MeleeHitNPCs`、`Projectile.Damage`、`StrikeNPC_Inner` 和 `NPCLoot`。宿主使用原版桌面程序物理副本、普通粉地牢砖干地和零运气角色，并记录随机抽取的调用位置。视口内外各有样本，测试全程无窗口。 [原版采样器](CombatProbe.cs) · [随机观测钩子](CombatPatch.cs) · [战斗回放](combat-results.log)

| 样本 | 已通过的对照 |
| --- | --- |
| [接触](combat-contact-lrzbj0d7/native.json) | 施法者 12 次接触和水球 60 次接触。核对生命、普通无敌时间、两侧击退、血尘和 RNG。 |
| [木剑与木箭](combat-weapons-vv6wn6j7/native.json) | 13 组原版命中资格，包含未重叠、目标无敌、不能受伤、不可被追踪、隔砖和箭的穿透设置。木剑另完整回放伤害、尘粒和 RNG。 |
| [施法者死后的水球](combat-survival-pjw8jyo6/native.json) | 比较击杀和存活对照，两颗水球都由原版施法发出。亲代死亡当刻未改写水球槽。两组以同一随机流继续，各有 16 次水球更新，对齐了状态和 RNG。 |
| [直接受击](combat-strike-bjp1dj95/native.json) | 40 组，含 5 次施法者致死与 20 次水球致死，核对伤害、击退、AI 写回、869 个尘粒和死亡掉落后的随机表。 |
| [死亡掉落](combat-loot-shb7mgbi/native.json) | 338 组，施法者 613 个物品出生记录，覆盖每种专属掉落。水球 169 组均无物品。核对 ID、数量、前缀、位置、速度和随机表。 |
| [旗帜](combat-banner-hcdcczue/native.json) | 96 组，覆盖第 50、100、150 杀、领取数为零、已有领取数、上限及新标记。 |

飞行中的水球接触玩家后保持活跃和原速度。测试把玩家移回球旁，确认同一颗和另一颗都受玩家全局无敌时间约束。普通命中给 40 刻无敌时间，只有 1 点伤害时给 20 刻。主动调用原版无敌计时阶段后，最后 1 刻仍免伤，归零时可再受同一颗或另一颗的伤害。水球沿自己的方向与退场计时更新。 [接触原版指令](il/desktop.Player.Update_NPCCollision.il) · [计时原版指令](il/desktop.Player.UpdateImmunity.il)

水球的 `noTileCollide` 也参与玩家攻击判定。原版木剑在挥击框重叠时可打中隔砖的水球，普通施法者仍走视线判定。木箭样本从已重叠的位置调用伤害阶段，原版的单穿透木箭能命中带玩家 NPC 免疫的水球。把同支箭改为 2 穿透后，该免疫会挡住命中。标记为不可追踪本身不会挡木剑或木箭，显式禁止受伤会挡住两者。 [木剑视线与受伤门槛](il/desktop.Player.ProcessHitAgainstNPC.il) · [投射物免疫规则](il/desktop.Projectile.Damage_PVE_Inner.il)

施法者掉落依次抽 Ancient Necro Helmet (959，1/450)、Clothier Voodoo Doll (1307，1/300) 和 Dark Forebodings (5632，1/150)。随后是失败才继续的 Bone Wand (932，1/250)、Tally Counter (3095，1/100)、金钥匙 (327，1/65) 和 1–3 根骨头。之后以 140 铜为基准计算钱币，再结算玩家缺血或缺魔时的心与星。水球的物品和恢复物掉落均为空，钱币基准为零。它仍执行钱币和恢复物判定，在 169 个样本中消耗了 10–14 个随机值。 [原版掉落表](combat-rules-op3itl2v/native.json) · [原版钱币](il/desktop.NPC.NPCLoot_DropMoney.il) · [原版恢复物](il/desktop.NPC.NPCLoot_DropCommonLifeAndMana.il)

两者映射到同一个暗黑施法者旗帜索引 68，物品 1682。水球属于 `ProjectileNPC`，死亡计数排除它。施法者带玩家击杀归属时计数，每 50 杀增加一面可领取旗帜，累积上限 9,999。已有领取数时沿用新标记，领取数从零增加时设置它。 [原版计数排除](il/desktop.NPC.ExcludedFromDeathTally.il) · [原版旗帜计数入口](il/desktop.NPC.CountKillForBannersAndDropThem.il)

### 战斗接口

```lean
Enemy.contactSource (enemy : Enemy) : Option (Int × String)
contact (enemy : Enemy) (body : OriginalPlayerCollision.Body)
  (health : OriginalPlayerLiquidHealth.Health) (defense : Int)
  (pool : DustPool) (random : UnifiedRandom) : Option OriginalAngryBones.ContactHit
hitEffects (enemy : Enemy) (pool : DustPool) (freeGoreSlots : Nat)
  (direction damage : Int) (hit : OriginalStarterMelee.Npc) (random : UnifiedRandom) :
  OriginalAngryBones.HitEffects
dropLoot (env : OriginalCombat.Loot.Context) (enemy : Enemy) (random : UnifiedRandom) :
  OriginalCombat.Loot.Result
Enemy.recordBannerKill (enemy : Enemy) (credited : Bool)
  (banner : OriginalAngryBones.BannerProgress) : OriginalAngryBones.BannerProgress
```

- 让 `Enemy.toCombatNpc` 的 `noTileCollide` 传给近战和投射物。玩家碰撞只更新玩家状态、尘粒和随机流。返回零生命时接已有玩家死亡流程，保留接触 NPC 的槽。
- 现有命中流程先结算伤害和战斗文字，再走 `hitEffects`，致死时用返回的流继续走 `dropLoot`。施法者走骨尘和 5 个碎片请求，水球走 20 对蓝尘并请求 Item10 音效。旗帜从实际击杀事件调用一次 `recordBannerKill`，带上当前或前序玩家命中归属。 [原版受击效果](il/desktop.NPC.HitEffect.il)

本轮对照范围是普通 Classic、无额外战斗加成。玩家致死接触、旗帜的战斗加成与领取界面、特殊种子、节日、困难模式和深层全局掉落需单独验收。

## 原版受击和死亡音效

无窗口原版宿主实际执行两种 NPC 的 `SetDefaults`，读取 `HitSound` 和 `DeathSound`，再按对象引用匹配本次加载的 `Terraria.ID.SoundID` 静态字段。每个字段都唯一匹配到下表中的名称。原版桌面程序 SHA-256 为 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。 [原版读取结果](combat-sounds-usv85xpq/native.json) · [采集前后源文件哈希](combat-sounds-usv85xpq/input-integrity.json)

| NPC | `HitSound` | `DeathSound` |
| --- | --- | --- |
| 32 暗黑施法者 | `SoundID.NPCHit2`，SoundId 3、Style 2 | `SoundID.NPCDeath2`，SoundId 4、Style 2 |
| 33 水球 | `SoundID.NPCHit3`，SoundId 3、Style 3 | `SoundID.NPCDeath3`，SoundId 4、Style 3 |

水球的 `HitEffect` 在 `IL_27328` 检查 type 33，并在 `IL_27335` 额外播放 `SoundID.Item10`。通用 `StrikeNPC_Inner` 在 `HitEffect` 后播放 `HitSound`，随后调用 `checkDead`，致死时后者播放 `DeathSound`。普通 1 生命水球被有效攻击击破时，这条调用路径依次请求 `Item10`、`NPCHit3` 和 `NPCDeath3`。施法者传送和发射使用 `SoundID.Item8`。本节核对音效请求与默认值，实际混音由桌面集成验收。 [水球 HitEffect](il/desktop.NPC.HitEffect.il) · [通用受击顺序](il/NPC.StrikeNPC_Inner.il) · [死亡音效](il/desktop.NPC.checkDead.il)

## 粒子生命周期和施法者绘制

[独立效果模块](../../Lean4Terria/OriginalDarkCasterEffects.lean)提供 `advanceDust`、`dustAlpha` 和 `npcSprite`。原版宿主实际执行 `Dust.UpdateDust` 和 `Dust.GetAlpha`。只把光照写入截取为输入参数记录，保留粒子状态变化。绘制调用实际 `Main.DrawNPCDirect`，在提交给 SpriteBatch 时记录参数，环境光以固定颜色输入。素材宽高从本机 XNB 只读解码取得，探针创建相同宽高的纹理元数据。 [原版生命周期](il/desktop.Dust.UpdateDust.il) · [颜色](il/desktop.Dust.GetAlpha.il) · [绘制](il/desktop.Main.DrawNPCDirect.il) · [贴图尺寸与哈希](texture-metadata.json)

五组粒子场景共 **163 个出生粒子、5,036 次活跃更新**。逐槽沿用 Lean 粒子状态，核对位置、速度、大小、旋转、贴图帧、重力标记、寿命与每次发光坐标和 RGB，并对照三种入射光下的 `GetAlpha`。所有粒子阶段核对完整随机表，生命周期更新没有抽取随机数。 [连续记录](combat-particles-dq4wwa6k/native.json) · [效果回放](effects-results.log)

| 来源 | 出生粒子 | 最后一个粒子的退场刻 |
| --- | ---: | ---: |
| 施法者环境光尘 | 1 个 type 172 | 18 |
| 施法者传送两端 | 100 个 type 172 | 35 |
| 水球飞行尾迹 | 6 个 type 172 | 27 |
| 水球被击破 | 40 个 type 172，两两交替重力标记 | 63 |
| 受控 type 6 | 16 | 41 |

先前模块把施法者传送尘写成 type 6，本轮由原版实际 `AI` 修正为 **type 172、基础倍率 1.5、初速度乘 3、无重力**。传送两端各生成 50 个。启用尘粒后逐项核对了这些出生字段和随机流。type 6 另以原版 `NewDust` 建立受控生命周期样本。 [原版传送分支](il/NPC.AI.il) · [粒子实录](combat-particles-dq4wwa6k/native.json)

type 172 的 `GetAlpha` 对这三种入射光都返回 RGBA (250, 250, 250, 150)。它的发光强度在本帧移动后、缩小前计算。令 `v = min(1, scale / 2)`，光照请求为 `(0, v × (v × 0.25), v × v)`。type 6 保留入射光 RGB，Alpha 取 25，并发出上限为 0.6 的暖色光。两种粒子都保持固定透明度，尺寸随生命周期递减。无重力粒子每刻先减去 0.01，再减去 0.04，横向速度先乘 0.99，最后两轴都乘 0.92。受击生成的带重力蓝尘只减去 0.01，Y 速度增加 0.1。 [原版更新和发光](il/desktop.Dust.UpdateDust.il) · [原版颜色](il/desktop.Dust.GetAlpha.il)

72 组 `DrawNPCDirect` 输入覆盖两种 NPC、两个朝向、静止及升降、蓄力开关，以及 0.75、1 和 1.3 倍大小。核对源矩形、浮点绘制位置、原点、颜色、旋转、倍率和翻转。原版 NPC_32 为 40×336，共 6 帧，每帧 40×56。普通状态使用第 0、1、2 帧。X 位置为角色中心相对镜头的位置，Y 位置为脚底相对镜头的位置减去半帧高度乘倍率，再加 4 像素和 gfxOffY。旋转原点是帧中心 (20, 28)。NPC_33 为 16×16，原版仍提交一个全透明精灵。 [原版绘制记录](combat-draw-uujtiuij/native.json) · [绘制回放](effects-results.log)

### 桌面接线

```lean
advanceDust (dust : DustParticle) (view : Viewport) : DustStep
dustAlpha (dust : DustParticle) (light : UInt32) : UInt32
npcSprite (enemy : Enemy) (screen : Vector) (textureWidth frameHeight : Nat)
  (light : UInt32) : NpcSprite
```

- 正式 `OriginalSession` 已在尘粒阶段按槽序把 type 172 和 6 交给 `advanceDust`，保留 `DustStep.particle` 并按 `active` 移除退场粒子。桌面颜色使用 `dustAlpha`，取帧和缩放接入现有绘制接口。`DustStep.light` 的场景传播留到下一里程碑，目前桌面使用预览光照。 [正式会话](../../Lean4Terria/OriginalSession.lean) · [桌面绘制](../../Lean4Terria/OriginalDesktop.lean)
- 施法者桌面绘制已使用 `npcSprite` 返回的位置和帧中心原点。以 56 为帧高度、40 为纹理宽度，保留 Float32 的运算顺序后再交给绘制端。
- `EffectsReplay.lean` 从原版帧矩形推导帧行时使用整数除法，传给绘制接口的帧高经 `frameHeight.toNat` 转换。保留此修正后，`effects_replay.sh` 通过全部 5,036 次粒子更新和 72 组绘制输入。 [连续回放实现](EffectsReplay.lean) · [重跑结果](effects-results.log)
- 本轮源自正常出生的粒子均为零 fadeIn、无 customData、默认光照标志，且粒子总量未进入拥挤处理。高密度尘粒、定制附着数据、环境光在场景中的传播与实际合成画面仍需单独验收。

## 复跑

```sh
fixture="$PWD/.lake/original-dark-caster"
bash "$fixture/replay.sh"
bash "$fixture/combat_replay.sh"
bash "$fixture/effects_replay.sh"
python3 -B -I "$fixture/combat_capture.py" contact
python3 -B -I "$fixture/combat_capture.py" weapons
python3 -B -I "$fixture/combat_capture.py" survival
python3 -B -I "$fixture/combat_capture.py" particles
python3 -B -I "$fixture/combat_capture.py" draw
python3 -B -I "$fixture/combat_capture.py" sounds
python3 -B -I "$fixture/capture.py" natural --seed 61 --player 3501 543 --frames 3450
python3 -B -I "$fixture/capture.py" shot-order --seed 61 --player 3501 543 --anchor 3499 543 --frames 6 --hit
```

采集只写私有夹具。Steam 原版两份可执行文件和世界源文件采集前、后 SHA-256 一致。 [自然轨迹哈希](natural-61-819ee41k/input-integrity.json) · [受击轨迹哈希](shot-order-61-qjoafnwc/input-integrity.json)
