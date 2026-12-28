# OriginalEyeOfCthulhu — 接线接口

正式文件：`Lean4Terria/OriginalEyeOfCthulhu.lean`（新建，命名空间 `Lean4Terria.OriginalEyeOfCthulhu`）。
原版：desktop Terraria 1.4.5.8 `d52c7ea7…3e0`，Classic、单人、桌面客户端。证据见 `REPORT.md`、`RELEASE.json`。

只读依赖（均已在共享构建里）：`UnifiedRandom`、`OriginalGreenSlime`（NPC 身体 `Slime`、`targetClosest`）、
`OriginalCombat.Dust`（`DustPool.create`）、`OriginalCombat.Loot`（`rollLuck`、`dropMoneyAt`、`dropHealsAt`）、
`OriginalRecipeCraft`（`rollNaturalPrefix`）。时间调用方 `OriginalWorldTimePhase` 只在回放里用到，模块本身不 import。

## 数据类型

| 类型 | 含义 |
|---|---|
| `Actor` | 一个克眼（type 4）或仆从（type 5）：`body : Slime` 加 `localAI`、`oldPos`/`oldRot`（拖影 10 格）、`reflectsProjectiles`、`netSpam`、`targetSetFrame`、`interacted`、`boss` |
| `PlayerView` | `Main.player[i]` 的只读视图（位置、尺寸、active/dead/ghost、aggro、itemAnimation、手持物品与 scope） |
| `SlotView` | NPC 槽位查询：`inUse i` = `npc[i].active || spawnSlotProtected[i] > 0`；`replaceable i` = `CanBeReplacedByOtherNPCs` |
| `Env` | 一次调用的环境：玩家、`isDay`（= `Main.IsItDay()`）、世界宽高、`slots`、`ticker`（`Main.EverLastingTicker`）、`playSound` |
| `Effects` | 共用的帧状态：`random`（`Main.rand`）、`dust`（`DustPool`）、本帧新粒子、`goreOccupied`（600 槽）与新碎块、`sounds`、`chats` |
| `Sound` | 声音请求：`legacy id x y style`（`PlaySound(int,int,int,int,1f,0f)`）或 `style id style pos`（死亡音） |
| `Chat` | 聊天请求：`hasAwoken 4`（"Eye of Cthulhu has awoken!"）、`hasBeenDefeated 4`（"…has been defeated!"），颜色 `ChatColors.BossOrEvent`（175,75,255） |
| `ItemDrop` | 一次 `Item.NewItem`：物品、数量、前缀、`center`（`Item.Center`）、速度 |
| `SpawnTiles` | 刷怪搜索读的格子：`nactiveSolid`（`nactive() && tileSolid[type]`）、`houseWall`（`wallHouse[wall]`）、`lava` |

## 入口

| 入口 | 原版 | 调用时机 / 说明 |
|---|---|---|
| `summonItemCheck activeTypes` | `Player.SummonItemCheck(item 43)` | `ItemCheck_CheckCanUse_Inner` 的门槛：场上已有活跃克眼时为 false，物品不会进入使用（不消耗）。 |
| `useSummonItem env tiles plr rng` | `ItemCheck_UseBossSpawners` 的 43 分支 | 前提：`ItemTimeIsZero && itemAnimation > 0 && SummonItemCheck`。白天（`env.isDay`）返回 `applyItemTime = false`，什么也不做——没有 itemTime，所以通用 `ItemCheck` 不会消耗物品。夜里：`applyItemTime = true`（调用方执行 `ApplyItemTime`，43 的 useTime 45；消耗由通用 ItemCheck 在 itemTime == itemTimeMax 时完成），先在玩家位置发出 `Sound.legacy 15 x y 0`（吼叫，经 `playSound`），再 `spawnOnPlayer`，最后 `clearsSpawnEye`（`WorldGen.spawnEye = false`）。 |
| `spawnOnPlayer env tiles plr rng` | `NPC.SpawnOnPlayer(plr, 4, 0,0,0,0)` → `SpawnBoss` → `NewNPC(start 1)` | 返回 `SpawnResult`：新 RNG、`eye : Option (slot × Actor)`、`chats`（`hasAwoken 4`）。调用方把 Actor 放进该槽并置 `spawnSlotProtected[slot] = 2`。找不到位置或没有空槽时 `eye = none`，RNG 仍按原版推进。**自然出现**：`OriginalWorldTimePhase.advance` 挂起在 `.spawnOnPlayer p 4` 时，用 `state.world.random` 调这里，再把结果 RNG 写回状态并 `resume … .unit`（回放 `runNatural` 就是这样接的，5 个时刻逐位一致）。 |
| `newNPC env x y type start target` | `NPC.NewNPC` + `SetDefaults(4/5)` | 一般不必直接调；`update` 里仆从出生走它。 |
| `update env frameHeight actor fx` | `NPC.UpdateNPC(i)` | NPC 阶段按槽位顺序调用。`frameHeight`：桌面客户端 `eyeFrameHeight` = 166、`servantFrameHeight` = 32（服务器为 1）。返回 `Step`：新 Actor、`fx`、`births`（仆从：`(slot, Actor)`，**必须立即**写入槽位并置 protected = 2，后面槽位的更新要看得见它——同一帧它若在更高槽位还会被更新）、`nearby`（`Player.nearbyActiveNPCs` 增量）、`deactivated`（调用方置 `NPC.noSpawnCycle`）。仅 Expert 才可达的状态返回 `Except.error`。 |
| `checkDead env actor rng` | `NPC.checkDead()`（life ≤ 0） | 由 `StrikeNPC` 在 `HitEffect` 之后调用。顺序：`noSpawnCycle` → 死亡音 `Sound.style 4 1 pos`（经 `playSound`）→ `NPCLoot`：19 条全局规则（仅支持“安静”状态：困难模式前、无节日、无史莱姆雨，否则报错）→ 克眼专属规则（奖杯 1360 1/10、面具 2112 1/7、望远镜 1299 1/40、邪箭 47 ×20–50、按 `crimson` 选猩红矿 880 ×30–90 + 猩红种子 2171 ×1–3 或魔矿 56 ×30–90 + 腐化种子 59 ×1–3，各项 `RollLuck` 用玩家幸运）→ `DoDeathEvents`：`downedBoss1 = true`（`firstClear` 表示首次，调用方触发 `OnGameEventClearedForTheFirstTime(13)`）、次级治疗药水 28 ×`Next(5,16)`、心 58 ×`Next(5)+5`、`EoCKilledToday = true`、击败公告 → 钱币（value 30000）→ 通用红心/星星。仆从只有钱币（value 0，仍抽随机）和红心/星星。返回 `Death`：新 RNG、`items`（按生成顺序）、`sounds`、`chats`、`downedBoss1`、`firstClear`、`eocKilledToday`、`killCredit`（有交互时的图鉴/旗帜计数，交给调用方）。 |
| `bossBar slot actor` | `BigProgressBarSystem` 跟踪的首领血条 | 类型化请求：`life`、`lifeMax`、头像 `headIcon`（`GetBossHeadTextureIndex`：0；`ai[0] ≥ 2` 后为 1）。 |
| `requestsBossMusic screen actor` | `Main.UpdateAudio_DecideOnNewMusic` 的 NPC 扫描 | 克眼以中心为心的 10000×10000 框与屏幕矩形相交时请求 Boss 1 音乐。 |

## 每帧调用顺序（与原版一致）

1. `NPC.UpdateProtectedSpawnSlots`：`prot[i] = max(0, active ? 2 : prot[i] - 1)`（`Main.DoUpdate`）。
2. `Main.UpdateWorld_NPCs`：把各玩家 `nearbyActiveNPCs` 清零，再对 0..199 槽位依次 `update`；同一个 `Effects`（RNG、尘埃池、碎块池）在 NPC 之间串联；`births` 立即入槽。
3. 击杀：`StrikeNPC` → `HitEffect`（战斗模块）→ `checkDead`。

## 前置条件与注意

- `Env.playSound` 必须在原调用点执行（可能抽 `Main.rand`，例如听得见的 NPCHit 音高 `Next(-10,11)`）；音频关闭时用恒等函数。不要把随机选择挪到后面的声音队列。
- 克眼 `noTileCollide`/`noGravity`：不做碰撞与液体；`wet` 不更新（原版对 noTileCollide 只调用 `WetCollision` 处理易灭效果）。
- `DustPool` 的 viewport 必须是本帧的 `Main.screenPosition` 与屏幕尺寸（`Dust.NewDust` 的可见性判断）；尘埃更新（`UpdateDust`）归调用方。
- 碎块 6/7/8 是普通碎块（sticky，timeLeft = `Gore.goreTime`），更新归调用方。
- 仆从每帧都 `TargetClosest`（原版条件 `target <= 255` 恒真）；目标无效时瞄准 (0,0)，与原版一致。
- 全局掉落规则不安静、`WoFKilledToday` 为真（獾帽）、Expert/Master 路径：返回 `Except.error`，调用方应停在边界上，不要回退到通用逻辑。
- 本模块不写共享状态；`downedBoss1`、`EoCKilledToday`、`spawnEye`、`noSpawnCycle`、槽位保护、物品池、聊天、成就都由调用方按返回值落地。
