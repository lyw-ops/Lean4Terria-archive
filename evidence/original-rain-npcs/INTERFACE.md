# `Lean4Terria.OriginalRainNpcs` 接口

雨天的三种 NPC：雨中僵尸（type 223，含 net ID −54 小号、−55 大号）、飞鱼（224）和雨伞史莱姆（225）。范围是从 `NPC.NewNPC` 出生起，到逐帧更新、被打、死亡掉落和接触伤害。适用于 Terraria 桌面版 1.4.5.8 Classic，单人模式。

只读依赖：
- `OriginalGreenSlime`：数据结构、碰撞、`checkActive`、史莱姆帧；
- `OriginalPlayerWet`；
- `OriginalStarterMelee`：`strikeNpc`、视线判定；
- `OriginalNightEnemies`：碎片 `Gore`、`HitEffects`、`naturalPrefix`；
- `OriginalCombat.Loot`；
- `OriginalAngryBones.contactNpc`。

证据见 `RELEASE.json` 和 `REPORT.md`。

## 选型不在本模块

自然出生时“生成哪一种”由已发布模块决定：
- 夜间：`OriginalSurfaceNightSpawn` IL_b37a，结果为 223 / −54 / −55；
- 白天：`OriginalForestSpawn` IL_a88e..a921，结果为 224 / 225。

调用端在它们发出 `NewNPC(x, y, netId)` 时调用 `birth`。

**集成缺口（请 Root / Forest 负责人处理）**：`OriginalForestSpawn.surfaceNightBranch` 把 `Main.raining` 既写进 `Context.raining`，又放进 `offFlags`。结果雨夜一律在 `Spawner::SpawnAnNPC: raining is set` 处成为边界。

本叶的回放驱动 `ReplayRainNpcs.resumeRainyNight` 演示了正确的组合：
1. 从该停点继续；
2. `raining` 只放进 `Context.raining`；
3. 使用同一条随机流和同一组 ops，每个出生都经 `spawnOne`。

这样与原版逐位一致。修复应在 OriginalForest* 里做，本叶没有改动它。

## 调用

```lean
birth (grid : Grid) (netId x y : Int) (activeTime : Int := 750) : Option Npc
update (world : World) (players : Array Player) (rng : Rng) (npc : Npc)
       (wetPlayers : Array Nat := #[]) (fishPositions : Array Vector := #[]) : Except String Step
Npc.toCombatNpc / Npc.applyHit
hitEffects (grid) (pool : DustPool) (goreOccupied : Array Bool) (npc) (direction : Int) (dealt : Float) (random) : OriginalNightEnemies.HitEffects
dropLoot (env : OriginalCombat.Loot.Context) (npc) (rng : UnifiedRandom) : Except String OriginalCombat.Loot.Result
contact (npc) (body) (health) (defense : Int) (pool) (rng) : Option OriginalAngryBones.ContactHit
```

### `birth`

即 `NPC.NewNPC(source, x, y, netId)`：
1. `SetDefaults` / `SetDefaultsFromNetId`：−54 / −55 是 223 按 scale 0.9 / 1.1 缩放的变体；
2. 设置 `Bottom = (x, y)`；
3. `timeLeft = (int)(activeTime × 1.25)`；
4. `WetCollision`。

槽位由调用端分配，不消耗随机数。返回 `none` 表示不是这五个 net ID。

### `update`

即一次 `NPC.UpdateNPC(i)`，作用于干燥地形中的活跃 NPC，使用 `SwapRandom("UpdateNPCs")` 流。返回的 `Step` 字段：
- `npc`：更新后的 NPC；
- `rng`：写回的随机流；
- `nearby`：`Player.nearbyActiveNPCs` 的增量，由调用端累加；
- `groan`：僵尸的 `Next(1000) == 0` 呻吟请求，由声音拥有者播放。

各类型的行为：
- **雨中僵尸**：走 `AI_003_Fighters` 的 3 号路径，唯一差别是速度基数 1.05（IL_7b42）。只在追击时（夜间，或白天位于地表以下）每帧抽一次 `Next(1000)`。
- **飞鱼**：`aiStyle 44`，不抽随机数，`noGravity` 在第一帧被设为真。追击计时 `ai0` 在以下任一情况重置为 90：目标为 255、目标在水中、目标已死、`CanHit` 为真；只有视线被挡时才递减。`fishPositions` 不参与计算，原版对 224 没有同类互推（双鱼用例已验证）。
- **雨伞史莱姆**：走 `AI_001_Slimes` 的绿史莱姆路径，没有体内物品，帧高 60。

### 受击

调用顺序：
1. `OriginalStarterMelee.strikeNpc npc.toCombatNpc …`；
2. `applyHit`；
3. `hitEffects … dealt`；
4. 如果生命 ≤ 0：`dropLoot`，然后把 `active` 置为假。

全部在同一条随机流上，例如本地玩家近战时用 `UpdatePlayers`。`dust`、`gore` 和掉落都是真实的粒子 / 物品请求，各自占用槽位。

`HitEffect` 的各类型参数：
- **223 族**：血尘 5。活着时数量为 ⌈伤害/生命上限×100⌉，速度 (dir, −1)。死亡时 50 个尘，速度 (2.5·dir, −2.5)，碎片 309、310×2（y+20）、311×2（y+34），尺寸按 npc.scale。
- **224**：活着时系数为 20。死亡时 10 个尘，速度 (2·dir, −2)，碎片 312、313。
- **225**：史莱姆尘 4，alpha 100。死亡时 50 个尘，碎片 314（尺寸按 scale）。

### 掉落 `dropLoot`

适用条件：普通的困难模式前、非节日、非空岛世界，幸运值为 0，NPC 不是雕像生成的。条件不满足的全局规则不抽随机数。各类型的规则：
- **223 / −54 / −55**：216 (1/50)、1304 (1/250)、5332 (1/1500)、OneFromOptions [1135, 1136] (1/20)、282 ×1..4。
- **224**：4021 (1/50)、4057 (1/100)、282 ×1..4。
- **225**：1243 (1/45)，掷失败时掉凝胶 23 ×2..6。

之后依次是 `NPCLoot_DropMoney` 和 `NPCLoot_DropHeals`。`env.luck ≠ 0` 时抛出。

### `contact`

即 `Player.Update_NPCCollision` 命中后的普通 `Hurt`，没有减益效果。使用 `UpdatePlayers` 流。

## 边界（抛出或不覆盖）

- 水、熔岩、蜂蜜、微光中的 NPC：`update` 会抛出。
- 僵尸前方有门：`update` 会抛出。
- 平台、斜坡、多人模式、雕像生成。
- 掉落时幸运值不为 0。
- 声音：只返回请求，不播放。
