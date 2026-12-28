# Terraria 1.4.5.8 Classic 地牢史莱姆

[独立 Lean 模块](../../Lean4Terria/OriginalDungeonSlime.lean)实现 NPC 71 的出生、干地 NPC 更新、受击、接触、死亡掉落、旗帜计数，以及桌面版体内金钥匙和本体的绘制几何。这些部分都与本机原版逐位对照。

## NPC ID

- 官方 Wiki 记为内部 ID 71、Slime AI、生命 150、防御 7、伤害 30、击退抗性 40%、价值 1 银 50 铜、金钥匙 100% 掉落、不掉凝胶。[Dungeon Slime](https://terraria.wiki.gg/wiki/Dungeon_Slime)
- 本机原版的三处位置给出相同的 ID。`NPC.SetDefaults` 在 `IL_2989` 处理 `type == 71`，内容为 36×24、aiStyle 1、伤害 30、防御 7、生命 150、alpha 60、价值 150、缩放 1.25、击退系数 0.6、rarity 1、npcSlots 2。`Spawner.SpawnAnNPC` 在 `IL_425d` 处 `RollLuck(35) == 0` 时调用 `SpawnNPC(..., 71)`。桌面原版宿主读到的 `netID` 和掉落表键也都是 71。实际 `NewNPC` 后尺寸为 45×30，`timeLeft` 为 937，颜色为 (0,0,0,0)。[SetDefaults](il/Terraria.NPC.SetDefaults.il) · [刷怪分支](il/Spawner.SpawnAnNPC.il) · [原版默认值与规则](combat-rules-_lvw7avg/native.json)

## 原版路径与转译要点

- **AI**。`AI_001_Slimes` 对 type 71 只有一处专门分支：`IL_4b52` 让每个着地帧的 `ai[0]` 再加 3。地下的 `aggressive` 恒为真，所以每个着地帧共加 5。四段只对 type 1 生效的代码对 71 不执行：`ai[1] == 75` 的发光、体内物品抽取、`IL_0893`–`IL_154f` 的着色与涂漆检查，以及 `IL_29f5` 的 `direction == 0 → 1`。新模块复用 `OriginalGreenSlime` 的 `targetClosest`、重力、瓦片碰撞、`FindFrame`、`CheckActive`，这些原版代码与绿史莱姆共用。`FindFrame` 的类型 switch 把 71 和 1 都分到 `IL_8c5c`。[AI 指令](il/Terraria.NPC.AI_001_Slimes.il) · [FindFrame](il/desktop.Terraria.NPC.FindFrame.il)
- **体内物品**。原版 `NPCID.Sets.SlimeCanContainItems[71]` 为假，`ai[1]` 始终为 0。AI 不抽物品，`DrawNPC_SlimeItem` 不画物品，全局规则 `SlimeBodyItemDropRule` 也不掉物品。看到的金钥匙由 `DrawNPCDirect` 的 `IL_1c8b` 无条件绘制。它先于本体绘制，使用 `Item_327`（14×24）。相对本体中心偏移 `(−0.6·vx, −0.3·vy)`，旋转 `0.09·vx`，原点为 (7,12)，颜色为未乘 alpha 的环境光。[绘制指令](il/desktop.Terraria.Main.DrawNPCDirect.il) · [贴图尺寸与哈希](texture-metadata.json)
- **金钥匙必掉的前提**。NPC 71 的专属规则只有 `CommonDrop(327, 1, 1, 1)`，排在 19 条全局规则之后。普通 Classic 困难模式前、零运气时，这些全局规则不抽随机数。每次进入 `NPCLoot` 的掉落阶段，钥匙都必然掉落：`RollLuck(1)` 和 `Next(1, 2)` 各抽一次，随后 `Item.NewItem` 抽两次。之后是基础值 150 的钱币，再是心和星。`NPCLoot` 开头只有两个条件会使整个掉落阶段不执行，也不抽随机数：
  1. 多人模式客户端（`netMode == 1`）。
  2. 骷髅王未击败，且 `getGoodWorld` 为真或 `worldSurface ≤ 50`，同时不是 `onlyShimmerOceanWorlds`。

  雕像生成（`NoEarlymodeLootWhenSpawnedFromStatue[71]` 为假，`StatueSpawnedDropRarity[71] = −1`）、无玩家击杀归属、骷髅王前的普通世界和困难模式都不影响掉落，仍然 100% 掉钥匙。这些都由原版实测确认，见下表。`checkDead` 无条件调用 `NPCLoot`。旗帜计数的入口 `CountKillForBannersAndDropThem` 本身每次调用都计数，它只在 `GetWereThereAnyInteractions()` 为真时由 `NPCLoot` 调用。[NPCLoot 开头](il/Terraria.NPC.NPCLoot.il) · [世界地表判定](il/desktop.Terraria.Main.get_isThereAWorldSurface.il) · [checkDead](il/Terraria.NPC.checkDead.il)
- **受击效果**。走 `HitEffect` 中 type 1/16/71/244/535 共用的史莱姆分支（`IL_e131`），不走 `ai[1] == 1345` 或 type 16 的分裂。存活时生成 `⌈伤害 / 生命上限 × 100⌉` 个 type 4 尘粒，死亡时生成 50 个。尘粒带 NPC 自身的 alpha 60 与颜色 (0,0,0,0)，没有碎片。`StrikeNPC_Inner` 里没有 type 71 专用的回写（`IL_08ac` 的 type 1 分支属于绿史莱姆），击退按 0.6 系数走通用路径。[HitEffect](il/desktop.Terraria.NPC.HitEffect.il) · [StrikeNPC_Inner](il/desktop.Terraria.NPC.StrikeNPC_Inner.il)
- **离屏退场**。`CheckActive` 与绿史莱姆相同。玩家处于屏幕扩展矩形内时，计时刷新为 750，当帧减到 749。离开屏幕后每帧减 1，到 0 时失活。玩家离开 `activeRange` 时当帧失活。每个处于活动范围内的玩家累加 2 个附近 NPC 权重。

## 自然出生

用本机 1.4.5.8 专服程序集的物理副本运行无窗口 Classic 单人宿主。世界是种子 42 完整小世界的私有副本，只把 `downedBoss3` 置为真。玩家固定站在地牢地面上，省略 `Player.Update`。每帧按桌面顺序执行原版 `UpdateProtectedSpawnSlots`、`UpdateWorld_SpawnNPCs`、`UpdateWorld_NPCs`、投射物、时间和群系扫描。插桩记录 `Spawner.SpawnNPC` 的参数和返回槽，以及每次 type 71 更新的 `UpdateNPC`、`AI`、`UpdateCollision`、斜坡子阶段前后的全部状态和完整随机表。[采集脚本](capture.py) · [插桩](Patch.cs) · [宿主与读档](base_probe.py)

先从世界文件中找出 70 个地牢站位（[选点](find_spots.py)、[站位表](spots.json)），每个站位跑 12,000 帧，只读回刷怪钩子。共有 1,842 次地牢刷怪，其中 17 次自然出生了地牢史莱姆，最早一次在第 804 刻。[侦察汇总](scout-summary.json) · [侦察日志](scout-all.log)

随后用完全相同的输入完整采集了两个站位。侦察和完整采集的出生刻与槽号一致，说明完整采集时的读取操作没有改变随机流。

| 轨迹 | 自然出生 | 实际更新 | 结局 |
| --- | --- | ---: | --- |
| [玩家站位 (3246, 566)](natural-3246-566-kf9s77qr/native.json) | 第 804 刻，槽 5，锚点 (53064, 8592) → 左上角 (53041.5, 8562) | 2,197 | 第 823 刻首次小跳（ai[0] = −95、−90……每刻加 5），第 984 刻首次大跳。3 次卡墙转向，447 帧侧向碰墙，至第 3,000 刻仍在屏幕内 |
| [玩家站位 (3186, 744)](natural-3186-744-od65uw3x/native.json) | 第 1,331 刻，槽 0，锚点 (50744, 11200) | 1,967 | 99 帧停在平台上，斜坡子阶段修正 183 次。最后一次在屏幕内是第 2,548 刻，此后掉到屏幕外，计时于第 3,297 刻归零退场。原版在第 3,448 刻把槽 0 复用给被绑的机械师 |

第二条轨迹出生前两帧的速度为 0，位置每帧左移 1 像素。原因是着地落地判定 `collideY && oldVelocity.y != 0 && SolidCollision` 发现出生框嵌入实心块，于是执行 `position.x -= velocity.x + direction`。Lean 与原版一致。

## 受控出生与专项场地

用 `NPC.NewNPC(71)` 在第 2 槽出生（槽 0、1 是存档里的老人和向导）。出生默认值按字段与原版比较，此后不运行刷怪阶段。

| 场景 | 原版地形 | 更新 | 覆盖 |
| --- | --- | ---: | --- |
| [愤怒骷髅用过的斜坡与台阶](controlled-3489-535-e7ngdool/native.json) | 未改动 | 900 | 136 帧平台，50 次斜坡修正 |
| [平地](arena-flat-3507-543-izshxkzn/native.json) | 清空 37×8 后铺粉砖 | 900 | 每帧在屏幕内刷新计时 |
| [平台](arena-platform-3509-540-mciyaawy/native.json) | 两侧 3 格高的木平台，中间 6 格高的平台 | 900 | 440 帧停在平台上，跳上去后不会下穿 |
| [斜坡](arena-slope-3513-539-5kq9iagu/native.json) | 两侧 4 格斜坡、半砖和斜坡顶 | 900 | 24 次斜坡修正 |
| [台阶 ×2](arena-step-3515-541-8vyxwibd/native.json) | 半砖与斜坡交替的低台阶，[对侧](arena-step-3483-541-7s46_pq2/native.json) | 2×1,200 | 2×99 次斜坡修正，2×114 帧碰墙 |
| [远离退场](arena-flat-3507-543-wou9dd0w/native.json) | 平地，第 240 刻玩家移到 300 格外 | 240 | 当刻失活 |

## 对照结果

[`replay.sh`](replay.sh) 从原版出生锚点初始化各槽，此后逐帧沿用 Lean 状态。其余 NPC 槽在 71 前的随机消耗由原版入槽随机表提供。每次更新核对以下内容：位置、速度、旧位置、旧速度、尺寸、朝向、碰撞标志、`stairFall`、目标与目标矩形、存活与计时、`gfxOffY`、`stepSpeed`、旋转、缩放、槽权重、动画行、`frameCounter` 的 Float32 位、四个 AI 槽的 Float32 位、生命、伤害、防御、`soundDelay`、`netUpdate`、`justHit`、`aiAction`，以及 AI 后和更新后的完整 56 项随机表与游标。

**9 条轨迹共 10,404 次更新全部一致**，其中 4,164 次来自自然出生。地牢史莱姆的 AI 与更新在这些路径上不抽 `Main.rand`。改去 `+3` 的变异版本在第一刻（第 804 刻）就因 `ai[0]` 不一致而失败。[回放日志](results.log) · [回放源](Replay.lean)

[`combat_replay.sh`](combat_replay.sh) 对照桌面原版 `Terraria.exe` 物理副本的无窗口宿主采样。地牢为合成的粉砖干地，单人 Classic，零运气。[原版采样器](CombatProbe.cs) · [随机与绘制钩子](CombatPatch.cs) · [日志](combat-results.log)

| 原版样本 | 用例 | 已核对 |
| --- | ---: | --- |
| [规则与集合](combat-rules-_lvw7avg/native.json) | 1 | 出生默认值、颜色、四个集合标志、帧数 2、旗帜 107 / 物品 2916 / 50 杀、专属规则 `CommonDrop(327, 1/1)` |
| [死亡掉落](combat-loot-xxn8v14h/native.json) | 456 | 432 例完整比较 1,239 个物品出生的 ID、数量、前缀、浮点坐标、速度和 8,510 次随机抽取后的表。变体覆盖普通、带归属 `checkDead`、无归属 `checkDead`、雕像、骷髅王前、FTW 骷髅王前 / 后、低地表骷髅王前、客户端。另有 24 例困难模式，只核对钥匙仍掉 |
| [受击](combat-strike-sn33xtu_/native.json) | 48 | `StrikeNPC_Inner` 的伤害、击退、归属、1,172 个尘粒的槽位、类型、alpha、颜色、坐标、速度、缩放和帧，含屏幕外。12 次致死另核对 47 个掉落和随机表，36 次存活后再核对一次桌面 `UpdateNPC` |
| [接触](combat-contact-ktzufjkf/native.json) | 24 | `Player.Update_NPCCollision` 的 22 次命中与 2 次免疫跳过，含六档防御、两侧击退、`fallStart`、恢复计时、294 个血尘计数和随机表，史莱姆状态不变 |
| [旗帜](combat-banner-s06o8cwi/native.json) | 96 | 第 49/50/99/149 杀、领取数 0/1/9998/9999、新标记，不抽随机数 |
| [绘制](combat-draw-gp9fsw9k/native.json) | 48 | 钥匙和本体 `SpriteBatch.Draw` 的源矩形、浮点位置、原点、旋转、缩放、翻转与颜色，覆盖两朝向、三种速度、两帧、两种缩放和两种 alpha。输入使用原版原始像素 `frame.Y`（0 或 34） |
| [真实动画→绘制](combat-animate-yo25sv_x/native.json) | 160 刻 | 原版桌面版连续执行 `UpdateNPC`（真实 `FindFrame`，帧高 34）和 `DrawNPCDirect`。`frame.Y` 实际在 0 与 34 之间交替。Lean 从 `spawn` 起沿用自己的状态，逐刻核对全部状态、钥匙与本体的源矩形、位置、颜色和翻转，全程不抽随机数 |

所有原版运行前后都校验了源文件 SHA-256。86 次运行的 `Terraria.exe`（`d52c7ea7…103e0`）、`TerrariaServer.exe`（`513d8295…eaa`）和 `seed42_small.wld`（`910d73d8…75652`）全部不变。插桩只写入每次运行目录里的普通文件副本。`safeio.py` 写入前检查路径和符号链接，原版进程在只允许写入私有目录的沙箱中运行。夹具中没有符号链接。[示例哈希记录](natural-3246-566-kf9s77qr/input-integrity.json)

## 接线接口

```lean
OriginalDungeonSlime.spawn (x y : Int) : OriginalGreenSlime.Slime
OriginalDungeonSlime.update (world : OriginalGreenSlime.World) (players : Array OriginalGreenSlime.Player)
  (rng : OriginalGreenSlime.Rng) (n : Slime) : Step   -- slime, rng, gravity, nearby, unsupported
OriginalDungeonSlime.desktopWorld (grid) (worldSurface rockLayer : Float) : OriginalGreenSlime.World  -- frameHeight 34
OriginalDungeonSlime.toCombatNpc (n : Slime) (playerSlot := 0) : OriginalStarterMelee.Npc
OriginalDungeonSlime.applyHit (n : Slime) (hit : Npc) (playerSlot := 0) (credited := true) : Slime
OriginalDungeonSlime.contactSource (n : Slime) : Option (Int × String)
OriginalDungeonSlime.contact (n) (body) (health) (defense) (pool : DustPool) (rng) : Option OriginalAngryBones.ContactHit
OriginalDungeonSlime.hitEffects (n) (pool) (direction damage : Int) (hit : Npc) (rng) : OriginalAngryBones.HitEffects
OriginalDungeonSlime.dropLoot (env : OriginalCombat.Loot.Context) (n : Slime) (rng) (world : LootWorld := {}) : Loot.Result
OriginalDungeonSlime.recordBannerKill (credited : Bool) (banner : BannerProgress) : BannerProgress
OriginalDungeonSlime.keySprite (n : Slime) (screen : Vector) : Sprite          -- draw first
OriginalDungeonSlime.bodySprite (n : Slime) (screen : Vector) (light : Color) : BodySprite
```

- **出生**。`OriginalForestSpawn.dungeonSpawn` 已在 `IL_425d` 选出 71，并给出像素锚点 `(x*16+8, y*16)`。把 `spawn` 的结果放进 `NewNPC` 分配的共享槽，同帧是否更新由槽号决定。旧的紧凑世界模块 `Lean4Terria/DungeonSlime.lean` 与本模块无关，没有改动。
- **更新**。按 `UpdateNPCs` 的槽顺序传入 `Main.rand`，把 `Step.slime` 写回原槽，把 `Step.rng` 传给下一槽，把 `Step.nearby`（每个玩家 2）加入附近权重。`Step.slime.active = false` 就是原版退场，槽随即空出可复用。`unsupported` 非空时说明遇到未转译分支（入液、`ai[0] = −999`），不要继续猜测。专服的帧高为 1，桌面用 `desktopWorld` 的 34。
- **受击**。共享命中流程先算伤害和战斗文字，再调用 `hitEffects`（史莱姆尘粒），致死时用返回的随机流调用 `dropLoot`。`applyHit` 写回生命、速度、`justHit`、免疫和归属。
- **掉落**。普通世界取 `LootWorld` 的默认值，即骷髅王已败、单人、有地表，掉落为钥匙、钱币、心和星。击杀事件在有玩家交互时调用一次 `recordBannerKill true`，与原版 `NPCLoot` 的归属门槛一致。
- **接触**。复用 `OriginalAngryBones.contactNpc`，基础伤害为 30。致死结果的生命为 0，交给已有的玩家死亡流程。
- **绘制**。先画 `keySprite`（`Item_327`，环境光），再画 `bodySprite`（`NPC_71`，44×34 帧，颜色走 `NPC.GetAlpha`，`spriteDirection == 1` 时水平翻转）。`Slime.frameY` 是像素单位的 `frame.Y`：`FindFrame` 每次加 `World.frameHeight`，桌面生产值为 0 或 34。`bodySprite` 直接用它作源矩形 Y，`keySprite` 的 120/360/480 判断也按像素计。受击与死亡音效为 `NPCHit1` 和 `NPCDeath1`。

### 绘制单位修正

- **问题**：GUI 验收发现，此前 `bodySprite` 把 `frameY` 当作帧行号再乘 34。非零帧的源矩形 Y 变为 1,156，超出贴图，窗口里只剩浮空的钥匙。
- **测试为何没发现**：旧的 `CombatReplay.readSlime` 从采样器的派生字段 `frameRow`（`frame.Y / 34`）读取 `frameY`，绕开了生产中真实的像素表示。所以 48 组绘制对照通过了，却没有检验这个单位。这是测试输入单位的问题。
- **修正**：`bodySprite` 的源 Y 现在直接取 `n.frameY`。`readSlime` 改读原版原始的 `frame.Y`。另补了上表的真实动画→绘制对照。
- **负控**：把旧公式（`frameY × 34`）放回后，绘制对照在第 4 例失败，真实动画在第 8 刻失败，都是 Lean 给出 `(0, 1156, 44, 34)`、原版为 `(0, 34, 44, 34)`。[负控日志](negative-control.log)
- **修正后重跑**：
  - [战斗与绘制回放](combat-results.log)：规则 1、掉落 456、受击 48、接触 24、旗帜 96、绘制 48，共 673 例，另有 1 段 160 刻真实动画，全部通过。
  - [状态回放](results.log)：9 条轨迹 10,404 次更新全部通过。

## 仍未覆盖

- 斜坡阶梯的 `gfxOffY` / `stepSpeed`。代码与绿史莱姆共用并已转译，但两组专门搭建的台阶场地都没有触发：跳跃型史莱姆着地后的滑行没有走到 `SlopeCollision` 的阶梯分支。
- 入水、入岩浆、入蜂蜜和微光，门，`ai[0] = −999` 的雕像帧，附近蜜蜂造成的伤害，多人同步，特殊种子，节日与月相事件。
- 困难模式的灵魂、钥匙模具等全局规则，以及困难模式钱币倍率（目前只核对了钥匙仍然掉落），非零运气，旗帜战斗加成与领取界面。
- 致死接触后的玩家死亡与墓碑（已有共享流程），尘粒的后续生命周期与场景光照传播。
- 连续桌面会话、存档往返和实机窗口验收，由共享接线负责。

## 复跑

```sh
fixture="$PWD/.lake/original-dungeon-slime"
bash "$fixture/replay.sh"
bash "$fixture/combat_replay.sh"
python3 -B -I "$fixture/combat_capture.py" animate
python3 -B -I "$fixture/capture.py" natural --player 3246 566 --frames 3000
python3 -B -I "$fixture/capture.py" natural --player 3186 744 --frames 3600
python3 -B -I "$fixture/capture.py" controlled --player 3489 535 --anchor 3498 538 --frames 900
python3 -B -I "$fixture/capture.py" arena --arena platform --player 3509 540 --anchor 3499 543 --frames 900
python3 -B -I "$fixture/capture.py" arena --arena slope --player 3513 539 --anchor 3499 543 --frames 900
python3 -B -I "$fixture/capture.py" arena --arena flat --player 3507 543 --anchor 3499 543 --frames 600 --away 240 3199 543
bash "$fixture/scout_all.sh" 12000
for m in rules loot strike contact banner draw; do python3 -B -I "$fixture/combat_capture.py" $m; done
```

Lean 模块通过 `build.sh` 链接到项目现有的构建产物，在私有目录中编译，不改动共享构建。
