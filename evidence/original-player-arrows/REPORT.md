# 本地玩家木箭：与原版 1.4.5.8 的逐位对照

新叶模块：[`Lean4Terria/OriginalPlayerArrows.lean`](../../Lean4Terria/OriginalPlayerArrows.lean)。接口见 [INTERFACE.md](INTERFACE.md)，失败记录见 [FAILURES.md](FAILURES.md)，绑定的哈希见 RELEASE.json。

## 原版宿主

- Mono 6.13：安装版 `Terraria.bin.osx`（MonoKickstart）的物理副本，原版托管框架的物理副本，以及**未修改**的 `Terraria.exe`。
- 探针 [ArrowProbe.cs](ArrowProbe.cs) 只用反射，不打 IL 补丁。
- 运行在 sandbox-exec 中：只能写本次运行目录，禁止读取 Steam 目录和真实存档。安装二进制与真实存档的 hash 在运行前后各核对一次（每个运行目录的 `input-integrity.json`）。
- 世界：程序生成的平地（360×290，第 150 行起为实心土块），可加墙柱。到期用例另有一个 200×1400 的高世界。
- 初始化按原版顺序：`Initialize_TileAndNPCData1`；en-US 语言与 `InitializeLegacyLocalization`；`ContentSamples.Initialize`；`Initialize_AlmostEverything` 中 IL_0092..IL_0102 的图鉴库、掉落库和合并；`ignoreErrors=false`，让异常不会被吞掉。
- 战斗飘字字体沿用 Guide 箭探针的空字形字体。
- **发射夹具**（私有，不依赖 BowUse）：
  - 在 `SwapRandom("UpdatePlayers")` 下调用真实的 `Projectile.NewProjectile(EntitySource_ItemUse_WithAmmo(玩家, 木弓 39, 木箭 40), …, type 1, owner 0)`。
  - 同一帧在 `SwapRandom("UpdateProjectiles")` 下调用真实的 `Main.UpdateWorld_Projectiles`，每刻一次，直到箭消失。
  - NPC 不更新，保持静止。
- **随机流**：每个阶段前克隆 `UnifiedRandom`，阶段后单步执行克隆体的 `InternalSample`，直到与真实状态一致。这样得到原版本阶段消耗的**全部原始样本**。回放先逐个样本对比，再对比完整的 56 项表和游标。

## 结果

正式语料是 `mono-arm64-6y__ycee`，39 例，另有一份 x86_64（Rosetta）的同探针采集。此前 37 例和 38 例两组语料的 arm64 与 x86_64 采集也都**逐字节相同**。绑定构建 b09 的回放：

> PASS 39 cases, 39 launches, 1648 projectile ticks, 14 NPC hits, 7 loot items, 1183 dust, 7265 raw samples, 115006 field checks

| 类别 | 用例 | 原版结论（Lean 逐位一致） |
|---|---|---|
| 首个空槽 | 空池（两次，代号 1→2）、0/1/3 号槽占用 | 取 0；再取 0（代号递增）；有空隙时取 2 |
| 池满 | 最旧、并列、最旧的是 netImportant、全部 netImportant | 485；412（并列取首个）；0（跳过 netImportant 的 5）；**1000** |
| 生成时限速 | vx=−16、vy=−16、vy=+16、(23.5, −17.25) | vy=−16 不缩放；其余按 ×0.97 循环 |
| 飞行/撞块 | 6 个种子打墙、抛物线落地、陡落、超速、屏外尘 | Next(3) 取到 0/1/2；10 个 7 号尘；屏外不生成尘也不抽样本 |
| 命中 NPC | 绿/蓝史莱姆，暴击，暴击边界（掷 45、暴击率 45 → 暴击），运气 +0.5/−0.6/+1，向左击退，两目标低槽优先，已有免疫 7 | 暴击 → DamageVar(运气) → 粒子点 2 次抽取 → 飘字 → 史莱姆尘 → 死亡掉落 → Kill；免疫被忽略且不写入 |
| 致死 | 绿史莱姆 1 HP；蓝史莱姆 3 HP 暴击 | 凝胶加铜币（回放用 `OriginalCombat.Loot.roll`，只在回放驱动里使用） |
| 到期/越界 | timeLeft 改为 3；自然 1200 刻；寿命在命中那一刻归零；从左边界、上边界离开 | 到期时 10 个尘；同刻时先结算命中（致死加掉落）再到期 Kill；越界时无尘、无样本，仅失活 |

每一刻都比较以下内容：
- 箭：位置、速度、oldPosition、方向、转角、`ai[0..2]`、寿命、穿透、key、owner 标志、伤害、击退、干燥标志。
- NPC：生命、速度、justHit、免疫。
- 新生成的尘：槽号、类型、位置、速度、帧、缩放、alpha、颜色。
- 飘字：数值和是否暴击。
- 世界物品：类型、数量、位置、速度。
- 随机流：样本序列和最终状态。

## 回收请求

1.4.5.8 中木箭**不会**被回收：
- `Kill` 对 type 1 只有一个声音和 10 个 7 号尘（IL_126fc 一段）。
- `Kill_ExplodeTiles` 在 noDropItem 之后只处理 736–738 号、沙球、12、155、506、861 等类型。
- `Projectile` 里全部 `RequestNewItem`、`NewItem` 调用点都与 type 1 无关。

原版实测：38 例中，箭自身死亡（撞块、到期、命中）从未生成物品；仅 NPC 掉落产生过物品。`recoveryRequests` 恒为空。负控 `recovery-wooden-arrow`（撞块时回收 1 支木箭）会被检出。

## 负控

共 23 个单点变异，覆盖：随机抽取的顺序与次数、暴击的 `≤` 与 `<`、运气、免疫、`ai[2]` 位、owner 哨兵值、穿透、目标顺序、四种分配规则、代号、两种限速、重力起点、撞块掷骰、尘数、回收、到期与命中的先后、史莱姆尘数取整、世界边界。每个变异都用私有构建产出真实的可执行文件，再对正式语料回放。

- **r1**（38 例语料）：22 个检出，1 个存活（`expiry-before-hit`）。原因是当时没有命中与到期同刻的用例。记录保留在 `controls/r1/`。
- **r2**（39 例正式语料，b09 回放驱动）：**23/23 检出**，没有构建失败。见 `controls/r2/results.json`。

## 已知限制

- 原版侧没有挂钩，读不到 `StrikeNPC` 的 `from` 实参。回放改用原版命中后的 `playerInteraction[0]` 来对照 `Hit.fromPlayer`（b09 起）；`npcProj-sentinel-owner` 就是通过这一项检出的。
- 原版 `netUpdate`、`localAI[2]` 声音槽和粒子请求没有逐项建模。
- 范围外内容见 INTERFACE.md。

## v2（2026-11-20）：可听音效

应 Root / 主会话 A 的要求，加入可听音效的调用点：
- BowUse：`itemCheckM`、`playUseSound`；
- PlayerArrows：`onSound`、`onKillSound`、`digSound`。

原版对照、语料、负控见 `../original-bow-arrow-audio/REPORT.md`：
- 有声语料 14 例，arm64 / x86_64 逐字节相同；
- 14 个声音负控全部检出；
- 两个模块 v1 的各 23 个负控在 v2 源码上重跑，46/46 检出。

v1 的静音语料在 v2 源码上用原回放驱动重放 PASS。v1 的发布记录保留为 `RELEASE.v1.json`。
