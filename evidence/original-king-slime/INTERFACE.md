# OriginalKingSlime — 接线接口

正式文件：`Lean4Terria/OriginalKingSlime.lean`（新建，命名空间 `Lean4Terria.OriginalKingSlime`）。
原版：desktop Terraria 1.4.5.8 `d52c7ea7…3e0`，Classic、单人、桌面客户端。证据见 `REPORT.md`、`RELEASE.json`。

只读依赖：`OriginalEyeOfCthulhu`（复用 `Actor`、`PlayerView`、`Env`、`Effects`、`Sound`、`Chat`、`SlotView`、
`ItemDrop`、`SpawnResult`、`SummonResult`、`spawnArea`、`hasTileSpawnSpace`、`notSpawningOnScreen`、`checkActive`、
`BossBar`、`requestsBossMusic`）、`OriginalGreenSlime`（`Slime`、`targetClosest`、`gravityFor`、`spawn`、蓝史莱姆的
`update`）、`OriginalStarterMelee.LineOfSight`（`canHit`、`canHitLine`）、`OriginalCollision`、`OriginalCombat.Dust`、
`OriginalCombat.Loot`、`OriginalRecipeCraft`。

## 类型

| 类型 | 含义 |
|---|---|
| `King` | 史莱姆王：`actor : Actor`（type 50）加 `hide`（= `NPC.hide` = `dontTakeDamage`，传送消失时为真） |
| `Births` | `Array (Nat × Slime)`：AI 召唤的蓝史莱姆（`OriginalGreenSlime` 身体，`netId 1`） |
| `DeathEnv` / `Death` | 死亡输入（幸运与需要、`downedSlimeKing`、`unlockedSlimeBlueSpawn`、`slimeRain`、槽位）与结果 |
| `TownSlimeBirth` | 首次击败生成的城镇史莱姆（type 670）：槽位、`Bottom`、速度 |

格子读取都来自 `OriginalCollision.Grid`（`rules`：`tileSolid`、`tileSolidTop`、`platform`），`houseWall` 由调用方给
`Main.wallHouse`。

## 入口

| 入口 | 原版 | 说明 |
|---|---|---|
| `summonItemCheck activeTypes` | `Player.SummonItemCheck(item 560)` | 已有活跃史莱姆王时为 false（CanUse 拦下，不消耗）。 |
| `useSummonItem env grid houseWall plr rng` | `ItemCheck_UseBossSpawners` 的 560 分支 | 不分昼夜：`applyItemTime`（useTime 45，由调用方执行）→ 吼叫 `Sound.legacy 15 x y 0`（经 `playSound`）→ `spawnOnPlayer`。 |
| `spawnOnPlayer env grid houseWall plr rng` | `NPC.SpawnOnPlayer(plr, 50)` → `SpawnBoss` → `NewNPC(start 1)` | 通用搜索加两条 type-50 额外规则：前 250 轮跳过 `Main.tile[y, y].wall > 0`（原版把 x 写成了 y），前 400 轮要求落点上方 20 格能看到天空、且从那里看得到玩家。返回 `SpawnResult`（`chats` 含 `hasAwoken 50`，由 `NewNPC` 发出；`timeLeft` = 937×20）。 |
| `advanceSlimeRain slimeRain isRainNpc kingAlive downed kills` | `NPC.DoDeathEvents_AdvanceSlimeRain(killer)` | 史莱姆雨中击杀 `Main.slimeRainNPC` 类型、场上无史莱姆王时计数加一；达到 150（已击败过为 75）返回 `true`：调用方立刻用击杀者调用 `spawnOnPlayer`，计数变为 `-limit/2`（截断：-75 / -37）。由各史莱姆的 `NPCLoot`（`DoDeathEvents` 开头）调用。 |
| `surfaceRoll kingAlive rng` | `Spawner.SpawnAnNPC` IL_a3cc | 白天地表、离出生点超过 `maxTilesX/3` 的干燥位置、`arg3 == 2` 时抽 `Next(300)`；为真则 `SpawnOnPlayer(plr, 50)`。`OriginalForestSpawn` 目前在该位置报 `unsupported`（外侧三分之一），接线时在那里调用这两个函数。 |
| `update env world frameHeight king fx` | `NPC.UpdateNPC(i)` | NPC 阶段按槽位调用；`world` 是蓝史莱姆用的 `OriginalGreenSlime.World`（桌面客户端 frameHeight 26），`frameHeight` = `kingFrameHeight`（120）。返回 `Step`：`king`、`fx`、`births`（**立即**入槽并置 protected = 2；原版在 `NewNPC` 之后又 `SetDefaults(1)`，所以 `timeLeft` 为 750）、`nearby`、`deactivated`、`gravity`（`NPC.gravity` 静态量）。蓝史莱姆随后由 `OriginalGreenSlime.update` 更新。 |
| `checkDead env king rng` | `NPC.checkDead()`（life ≤ 0） | 死亡音 `Sound.style 4 1`；`NPCLoot`：19 条全局规则（仅安静状态）→ 奖杯 2489 1/10 → 非专家链：鞍 2430 1/4、面具 2493 1/7、忍者装 256/257/258 三选一、钩爪 2585 1/3（`Next(3)`，不吃幸运），钩爪没中则史莱姆枪 2610、凝固器 998、史莱姆法杖 1309 1/30 → `DoDeathEvents`：史莱姆雨中则 `StopSlimeRain`（抽 `Next(3024,6048)`，`stopSlimeRain` 给出新的 `slimeRainTime`）、首次（`!unlockedSlimeBlueSpawn`）则 `townSlime`（`NextFloatDirection` 定水平速度）、`downedSlimeKing = true`（`firstClear`）、药水 28 ×`Next(5,16)`、心 ×`Next(5)+5`、击败公告 → 钱币（value 10000）→ 通用红心/星星。 |
| `bossBar slot king` | 首领血条 | 头像 `Sets.BossHeadTextures[50]` = 7。 |
| `requestsBossMusic screen king` | `UpdateAudio_DecideOnNewMusic` | Boss 1 音乐，判定同克眼。 |

## 注意

- 史莱姆王有重力和格子碰撞：`Collision_DecideFallThroughPlatforms` 对 type 50 在目标玩家低于其底边时为真（穿平台下落，
  `stairFall` 置真），`updateCollisionFall` 实现了这一点。
- `Entity.Center/Top/Bottom` 用浮点除法 `width / 2f`；史莱姆王宽度随缩放变成奇数，必须这样算。
- 随机数：本模块用 `UnifiedRandom`；`OriginalGreenSlime.update` 用它自己的 `Rng`（同一算法、可读表）。同一帧的蓝史莱姆
  更新后，调用方要让 `Main.rand` 前进相同的步数（回放的 `follow` 按状态逐步推进并核对一致）。这是现有两套随机数类型
  的接缝，不是本模块新增的；接线时 A 需要统一处理。
- 城镇史莱姆 670 的 AI、`HitEffect`/`StrikeNPC`、专家/大师路径不在本叶；遇到会报错或交给调用方。
