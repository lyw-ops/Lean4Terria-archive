# Terraria 1.4.5.8 Classic 诅咒骷髅

[独立 Lean 模块](../../Lean4Terria/OriginalCursedSkull.lean)提供 type 34 的出生、普通 style-10 飞行、动画、活性检查、接触与诅咒、受击效果、普通掉落和旗帜计数。复用了现有 `Slime` 状态、目标选择、活性检查、玩家接触伤害、武器受击、掉落物生成、饰品前缀、钱币和恢复物规则。官方 Wiki 描述了地牢中的穿墙飞行敌怪及其诅咒，具体数值与更新顺序用本机同版程序核对。 [官方 Wiki](https://terraria.wiki.gg/wiki/Cursed_Skull)

## 原版样本和边界

自然样本在完整的 `4200 × 1200` 种子 42 世界中运行原版刷怪、NPC 槽、投射物、时钟和群系扫描。私有世界副本仅设置骷髅王胜利位，并把种子字符串分别改为 48 和 43。两份副本使用同一张原始地形。玩家站在地牢格 `(3397, 672)`，宿主按阶段驱动更新，角色输入、受伤和重生阶段由夹具省略。退场样本从第 4,000 刻把玩家右移 2,800 像素，随后每刻继续右移 6 像素。 [采集脚本](capture.py) · [槽与抽取观测](Patch.cs)

插桩只写私有宿主和程序集的物理副本。原版刷怪概率、目标移动规则和 NPC 状态更新由原版执行。专服宿主走单人分支，其无贴图 `FindFrame` 使用帧高 1。桌面绘制另用原版 `Terraria.exe` 与 FNA，纹理对象只装入从本机 XNB 解码得到的宽高。采集均为无窗口进程。 [私有宿主与源哈希检查](safeio.py) · [桌面采集器](CombatProbe.cs) · [桌面观测钩子](CombatPatch.cs)

Steam 桌面程序 SHA-256 为 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`，专服程序为 `513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa`。每次采集保存两份安装程序和世界源文件的前后哈希。 [自然样本完整性](natural-43-gcwa1nl7/input-integrity.json) · [桌面样本完整性](combat-contact-qee5olel/input-integrity.json)

## 自然轨迹、槽序和随机流

| 样本 | 自然出生 | 连续 NPC 更新 | 中心位于实心格 | 加速更新 | 转身 | 退场 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [种子 48，玩家远离](natural-48-qsgfm6nz/native.json) | 第 1,463 刻，槽 9，锚点 `(54616, 11376)` | 3,286 | 1,802 | 255 | 12 | 1 |
| [种子 43，固定玩家](natural-43-gcwa1nl7/native.json) | 第 789 刻槽 6，锚点 `(53976, 11456)`、第 1,656 刻槽 11，锚点 `(55064, 11408)` | 7,557 | 4,684 | 561 | 30 | 0 |

两条轨迹共 **10,843 次自然 NPC 更新**。Lean 从原版 `Spawner.SpawnNPC` 的锚点和返回槽建立状态，随后沿用自身上一帧，比较位置、速度、上帧位置与速度、朝向、目标矩形、AI 槽、生命、动画、碰撞标记、存活计时及完整随机表。每帧另核对被观察 NPC 的升序槽顺序。种子 43 的两个骷髅同时进入同一原版槽循环。 [连续回放](Replay.lean) · [结果](results.log)

生成阶段的探针位于实际 `NPC.SpawnNPC` 内部，处于原版 `SwapRandom("SpawnNPC")` 的作用域。共记录 **9,850 个生成阶段、9,335 次有界抽取**。Lean 从首个阶段的随机状态开始连续重放所有记录的上下界，比较每个返回值与每阶段全部 56 个表项及游标。普通 type 34 的单次 NPC 更新保持进入该槽时的随机流，其他 NPC 的消耗由原版入槽快照提供。自然轨迹记录了其余敌怪的出生请求，整个 NPC 循环的其他种类仍由原版运行。

另有 [1,400 刻受控出生](controlled-42-ef_mqg2o/native.json) 和 [第 700 刻玩家死亡的 1,600 刻受控轨迹](controlled-42-6rlugmz8/native.json)，合计 3,000 次更新。受控 `NewNPC` 的默认值也逐项对齐。全部所列轨迹合计回放 **13,843 次 NPC 更新**。 [默认值](controlled-42-ef_mqg2o/births.json)

### 已核对的规则

- type 34 的宽高为 26×28，生命 40、伤害 35、防御 6、击退系数 0.2、钱币基准 150 铜、附近刷怪权重 0.75，无重力并穿过地形。普通出生的 `timeLeft` 为 937。 [默认值指令](il/NPC.SetDefaults.type34.il)
- `ai[1]` 每刻加 1，超过 600 后进入加速阶段，超过 650 后归零。目标距离超过 250、300、350 像素时分别使用 1.5、3、5 的速度参数及 0.1、0.2、0.3 的加速度。近距离绕行用 `ai[0]`，每刻加 0.9，超过 200 后重置为 −200，速度扰动按重置前的值计算。各轴趋近目标速度时可以越过目标值。 [style-10 指令](il/NPC.AI.type34.il)
- 转身与旋转按目标方向计算。原版在 `Sqrt` 和 `Atan2` 前后保留对应的 Single 与 double 运算顺序。存活目标每刻重新选择。玩家死亡后的向上撤离方向由受控连续轨迹核对。
- 三帧动画每 4 刻前进一帧。附近玩家刷新 750 刻存活计时，随后同刻递减。自然远离样本在第 4,748 刻以 `timeLeft = 0` 退场。 [原版 FindFrame](il/NPC.FindFrame.il)
- 地牢选型复用既有 `OriginalForestSpawn`，普通墙型 0 的 `Next(7) == 0` 分支产生 type 34。本轮对照自然产生的三个锚点、实际返回槽和抽取记录。 [已有选型器](../../Lean4Terria/OriginalForestSpawn.lean)

## 接触和诅咒

[160 组原版接触](combat-contact-qee5olel/native.json)比较生命、伤害、玩家速度、无敌时间、恢复时钟、全部 Buff 槽、血尘与完整 RNG，确认接触后 NPC 状态不变。样本包含两侧接触、4 种防御、视口内外、已有 120 或 360 刻诅咒、诅咒免疫、玩家最后一刻无敌、停用 NPC、零伤害和未重叠。普通命中给 40 刻无敌，最终伤害 1 时给 20 刻。 [回放结果](combat-results.log)

有效且非致死的接触在玩家受伤与血尘后执行 `StatusFromNPC`。`Next(3) == 0` 请求 Buff **23，Cursed，240 刻**。免疫标记在 `AddBuff` 入口检查，因此诅咒免疫仍消耗这次概率抽取。已有诅咒保留两者中更长的时间。接触被玩家无敌、敌怪停用、零伤害或距离挡住时不会进行这次抽取。 [状态施加指令](il/Player.StatusFromNPC.il) · [接触调用门槛](il/Player.Update_NPCCollision.il) · [AddBuff](il/Player.AddBuff.il)

满槽样本覆盖 44 个普通 Buff、44 个 Debuff，以及只有末槽可替换的情况。原版删除 Buff 时只压缩前 `maxBuffs - 1` 个槽。独立模块用已有 `Health.delBuff` 处理前段，再保留或清除末槽，随后复用 `Health.addBuff`。全是 Debuff 的满槽状态拒绝新诅咒。判断使用本机原版读取的 76 个 `Main.debuff` 标记。 [原版标记](combat-buffs-giig7wb1/native.json) · [满槽加入规则](il/Player.AddBuff_ActuallyTryToAddTheBuff.il) · [原版删除规则](il/Player.DelBuff.il)

正式会话需要把装备产生的 `buffImmune[23]` 传给 `immuneToCursed`。独立 `contact` 接口返回施加后的 Buff 槽与随机流，接触回放覆盖存活玩家。致死玩家接触后的死亡阶段交给现有玩家死亡流程。

### 持续计时和物品禁用的语义边界

以下逐帧顺序与物品入口结论来自本机原版 IL 读取。现有动态专项验证了接触当刻写入 240 刻、已有诅咒取较长时间、概率抽取、免疫及满槽替换。连续 240 刻的完整玩家更新和各物品使用入口仍待独立动态回放与正式会话验收。

普通活玩家路径依次调用 `ResetEffects`（`IL_2006`）、`UpdateBuffs`（`IL_2281`）、`Update_NPCCollision`（`IL_7186`），之后调用 `ItemCheckWrapped`（`IL_8e4e`）。`ResetEffects` 清除上帧的 `noItems` 和 `cursed`。`UpdateBuffs` 对进入该阶段时类型与剩余时间均为正的 Buff，先递减本地玩家的时间，再执行该类型的效果。Buff 23 同时设置 **`noItems = true` 和 `cursed = true`**。 [玩家阶段顺序](il/Player.Update.curse-order.il) · [标记重置](il/Player.ResetEffects.il) · [逐刻计时和 Buff 23 效果](il/Player.UpdateBuffs.il)

- 新接触在本帧 `UpdateBuffs` 之后调用 `AddBuff`，本次写入 Buff 槽后，要到下一次 `UpdateBuffs` 才产生诅咒的物品禁用标记。接线时本帧标记应根据进入 Buff 更新前的状态计算。
- 剩余 1 刻的诅咒在本帧先减到 0，仍执行 Buff 23 的效果，所以当帧物品禁用仍有效。下一帧重置效果后恢复使用。仅检查递减与清理后的 Buff 槽会提前一帧解除。
- 重新受击成功施加时，240 是写入请求的时长。已有较长诅咒取较长值，免疫或满槽拒绝加入的情况保持原 Buff 数组，概率抽取照常发生。

原版 `ItemCheck_CheckCanUse_Inner` 根据 `noItems` 否决新物品使用，诅咒标记还会阻止该入口的卸下坐骑例外。`QuickHeal`、`QuickMana` 和 `QuickBuff` 在 `cursed` 为真时提前返回，`QuickGrapple` 也受对应禁用检查约束。接线目标包括武器、工具、放置物、消耗品及快捷治疗、魔力、增益和抓钩入口。 [普通物品门槛](il/Player.ItemCheck_CheckCanUse_Inner.il) · [快捷治疗](il/Player.QuickHeal.il) · [快捷魔力](il/Player.QuickMana.il) · [快捷增益](il/Player.QuickBuff.il) · [快捷抓钩](il/Player.QuickGrapple.il)

Buff 23 设置的是上述物品标记。原版 `CCed` 读取冻结、蛛网和石化标记，`ItemCheck` 的 `CCed` 提前退出路径会清除引导与动画。诅咒接线需要保留这些原有门槛的含义。移动与跳跃、已起手动画、持续引导、已有投射物、已挂住的钩子、背包操作和居民交互仍需逐入口动态验收。 [CCed 定义](il/Player.get_CCed.il) · [ItemCheck 入口](il/Player.ItemCheck.il)

独立模块当前完成 NPC 更新与接触等专项对照。正式玩家阶段、装备免疫来源、物品禁用、窗口操作与存档的完整游戏支持以集成验收结果为准。

## 受击、掉落和旗帜

- [20 组 StrikeNPC](combat-strike-ldy5nxg2/native.json)覆盖两侧与零方向、暴击、4 档击退、视口内外、非致死和致死。核对实际伤害、击退、AI 槽、受击后的下一次 NPC 更新、粒子、掉落、旗帜和 RNG。`Enemy.toCombatNpc` 始终提供 `noGravity = true` 和 `noTileCollide = true`，武器命中资格继续使用现有共享逻辑。
- 每次受击生成 type 15 与 26 的成对尘粒，初速度来自受击后 NPC 速度乘 −0.2。两种粒子速度再乘 1.3，倍率分别为 1.8 和 0.9。第一种无重力，两种都设 `noLight`。非致死时成对数量为 `ceil(damage / lifeMax × 30)`，致死时固定 15 对，没有碎片请求。接口的 `HitEffects.noLight` 对返回的全部粒子生效。 [受击指令](il/NPC.HitEffect.type34.il)
- [2,048 组掉落](combat-loot-6olg9uun/native.json)覆盖 512 次 `checkDead` 和其余直接 `NPCLoot`，核对 7,215 个物品出生。覆盖 Cream Soda 4018 的 1/70 独立抽取，失败继续的 Bone Wand 932 的 1/250、Tally Counter 3095 的 1/100、金钥匙 327 的 1/65，以及 1–3 根骨头。最后独立抽取 Nazar 891 的 1/100，再走共享钱币和恢复物规则。
- Nazar 的自然前缀复用了现有 Tally Counter 饰品池。21 个 Nazar 样本覆盖普通无前缀及 12 种前缀，位置、速度、数量和完整随机表均对齐。普通专属掉落全部出现于所列样本。掉落环境为零运气、非雕像、普通地牢深度，季节和深层全局掉落另需覆盖。 [原版规则表](combat-rules-ppw4ghnw/native.json)
- [48 组旗帜](combat-banner-7e72zcis/native.json)覆盖 0、48、49、50、99、149 杀，领取数 0、1、9,998、9,999 以及新标记。对应索引 **102**、物品 **2911**，每 50 次有归属的击杀增加一面可领取旗帜，计数过程不抽取 RNG。

原版 `SetDefaults` 的音效为 **`SoundID.NPCHit2` 和 `SoundID.NPCDeath2`**。 [音效读取](combat-sounds-xxgdi88t/native.json)

## 动画和绘制参数

本机 `NPC_34` XNB 为 **28×90**，共三帧，每帧 **28×30**。桌面原版实际执行 `FindFrame` 和 `DrawNPCDirect`，截取提交给 SpriteBatch 的参数，共 [54 组输入](combat-draw-_nr4156v/native.json)，覆盖三帧循环、两种朝向、三种 `gfxOffY` 和 0.75、1、1.3 倍大小。这批旧回放以帧行构建通用位置公式，不能单独证明当前生产的像素 frame.Y 接线。当前生产使用自己的 `OriginalCursedSkull.npcSprite`，其真实 update(frameHeight 30) → draw 的 72 帧连续组合对照见 [生产验收](production/REPORT.md)。 [贴图尺寸与哈希](texture-metadata.json) · [绘制回放](CombatReplay.lean)

普通 type 34 的绘制颜色为 **RGBA (255, 255, 255, 255)**。`DrawNPCDirect` 在 style 10 且 type 不等于 694 时使用白色。位置相对相机，以帧中心 `(14, 15)` 为旋转原点。Y 为脚底减去半帧高度乘倍率，再加 4 像素与 `gfxOffY`。保留 Float32 运算顺序。 [原版白色分支](il/Main.DrawNPCDirect.type34.il)

本轮核对提交参数。实际贴图合成、受击 type 15 的完整生命周期、正式会话中的物品禁用和装备免疫，以及窗口操作与存档需要集成验收。

## 接线接口

```lean
spawn (netId x y : Int) : Option Enemy
update (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player)
  (random : UnifiedRandom) (enemy : Enemy) : Except String Step
Enemy.toCombatNpc (enemy : Enemy) (playerSlot : Nat := 0) : OriginalStarterMelee.Npc
Enemy.applyStrike (enemy : Enemy) (hit : OriginalStarterMelee.Npc)
  (playerSlot : Nat := 0) (credited : Bool := true) : Enemy
contact (enemy : Enemy) (body : OriginalPlayerCollision.Body)
  (health : OriginalPlayerLiquidHealth.Health) (defense : Int) (pool : DustPool)
  (random : UnifiedRandom) (immuneToCursed : Bool := false) : Option OriginalAngryBones.ContactHit
hitEffects (pool : DustPool) (dealt : Int) (hit : OriginalStarterMelee.Npc)
  (random : UnifiedRandom) : HitEffects
dropLoot (env : OriginalCombat.Loot.Context) (enemy : Enemy) (random : UnifiedRandom) : Result
Enemy.recordBannerKill (enemy : Enemy) (credited : Bool) (banner : BannerProgress) : BannerProgress
```

NPC 出生进入共享槽，按槽序调用 `update` 并累加 `Step.nearby`。正式桌面会话传 `world.frameHeight = 30`，`body.frameY` 保存像素源 Y（0、30、60），绘制直接使用它。独立专服轨迹的 `frameHeight = 1` 仅用于对照专服。当前桌面接口为 `OriginalCursedSkull.npcSprite (enemy : Enemy) (screen : Vector) : NpcSprite`，详见 [生产更新到绘制组合验证](production/sprite-replay.log)。实际命中后调用 `applyStrike`，沿用命中返回的随机流执行 `hitEffects`，致死时继续 `dropLoot` 并结算击杀归属。接触结果已含玩家 Buff 槽与诅咒抽取后的随机流。受击粒子队列需要保留 `HitEffects.noLight`。

本轮范围为 Classic、普通 type 34、单人、常规装备条件。非零 `ai[2]` 或 `ai[3]` 的特殊 style-10 状态由 `update` 返回明确错误。特殊种子、困难模式大型诅咒骷髅、NPC 自身异常状态、玩家致死后的完整死亡随机流、旗帜领取与战斗加成仍需后续覆盖。

## 复跑

```sh
fixture="$PWD/.lake/original-cursed-skull"
bash "$fixture/replay.sh"
bash "$fixture/combat_replay.sh"
python3 -B -I "$fixture/capture.py" natural --seed 43 --player 3397 672 --frames 5000
python3 -B -I "$fixture/capture.py" natural --seed 48 --player 3397 672 --frames 4850 --retreat-at 4000
python3 -B -I "$fixture/capture.py" controlled --seed 42 --player 3501 543 --anchor 3499 543 --frames 1400
python3 -B -I "$fixture/capture.py" controlled --seed 42 --player 3501 543 --anchor 3499 543 --frames 1600 --dead-at 700
python3 -B -I "$fixture/combat_capture.py" contact
python3 -B -I "$fixture/combat_capture.py" strike
python3 -B -I "$fixture/combat_capture.py" loot
python3 -B -I "$fixture/combat_capture.py" banner
python3 -B -I "$fixture/combat_capture.py" draw
python3 -B -I "$fixture/combat_capture.py" sounds
python3 -B -I "$fixture/combat_capture.py" rules
python3 -B -I "$fixture/combat_capture.py" buffs
```

回放脚本在私有临时目录编译 `OriginalCursedSkull`，依赖 `.olean` 从当前共享构建只读链接。采集与回放不需要打开游戏窗口。 [NPC 结果](results.log) · [战斗和绘制结果](combat-results.log)


## 11 月 18 日正常会话交付

NPC 34 与玩家 Cursed 时序已接正常会话，通过 2,400 刻和四阶段完整随机状态对照、160 个生产接触案例、普通木剑/短剑战斗、旗帜及原版存档读回。绘制接口使用像素 frame.Y。详见 [生产报告](production/REPORT.md) 与 [玩家状态动态对照](player-status/REPORT.md)。
