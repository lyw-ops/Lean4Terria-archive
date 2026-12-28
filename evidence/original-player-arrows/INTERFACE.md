# `Lean4Terria.OriginalPlayerArrows` 接口

本地玩家的木箭（投射物 type 1）。适用于 Terraria 桌面版 1.4.5.8 Classic，干燥地形，`owner == Main.myPlayer`。模块只读依赖 `OriginalForestGuideArrow`（尘粒池类型）、`OriginalStarterMelee`（`rollAndStrike`、`Npc`、`Strike`、`OnSound`、`NpcSound`）、`OriginalNpcCombatText`、`OriginalLuck`、`OriginalTileHitEffects`（声音上下文）。v2（2026-11-20）加入可听声音的调用点，见“声音（v2）”；v1 的接口与行为不变，见 `INTERFACE.v1.md`。不依赖弓的发射（BowUse），也不依赖任何共享调用端。证据和数字见同目录 `RELEASE.json`、`REPORT.md`。

## 调用顺序（与原版一帧内一致）

1. **玩家阶段（`UpdatePlayers` 流）**：弓的拥有者交来 `Launch`（中心点、速度、最终伤害、击退、owner）。
   - `slot := allocate slots`。`slots` 是 `Main.projectile[0..999]` 的 `active`、`netImportant`、`timeLeft`。规则：取首个非活动槽；全满时取 `findOldest`，即非 netImportant 中 `timeLeft` 严格最小的首个槽；全部 netImportant 时返回 1000，原版确实写进 `Main.projectile[1000]`，更新循环不会访问它。
   - `(key, gen) := nextKey myPlayer slot slotGenerations[slot]`，调用端把 `gen` 写回自己的 `slotGenerations[slot]`。`Key.bits` 是原版 `ProjectileKey.Pack`。
   - `arrow := spawn launch slot key`。左上角为中心减 (5, 5)。aiStyle 1 的限速：只要 `vx ≥ 16`、`vx ≤ −16`、`vy ≥ 16` 或 `vy < −16`（最后一个是严格不等号），速度就 ×0.97。
   - 整个发射过程不抽任何随机数，已实测。
   - 池满时复用旧槽，旧投射物被 `SetDefaults` 直接覆盖，原版不对它调用 `Kill`。
2. **NPC 阶段**：由调用端负责。
3. **投射物阶段（`UpdateProjectiles` 流）**：按槽号升序，对每支活动的箭调用 `step ctx arrow targets random dustPool`。
   - `targets[i]` 是当前 NPC 槽 i 的 `Target`：NPC 身体、是否史莱姆，以及 HitEffect 尘粒的 alpha 和颜色。
   - `ctx.shooter` 是拥有者的 `rangedCrit` 和 `luck`（玩家已在本帧更新过）。
   - 把返回的 `random`、`dustPool` 接着传给下一支投射物。
   - 下一支投射物更新之前，先应用 `Step.hit`：把 `hit.strike.npc` 写回 `hit.slot`，并处理 `hit.drops`（掉落来自 `ctx.onKill`）。
   - 声音（v2）：`hit.sounds` 和 `Step.sounds` 是调用端声音通道解析出的实例，按调用顺序排列；`hit.styleCalls` 是本次命中的 `PlaySound(LegacySoundStyle, …)` 调用数，每次调用都从客户端的 `SoundStyle._random` 取一个样本，无论是否听得到。
   - `Step.ended`：`tile`（撞块）、`enemy`（穿透用尽）、`expired`（寿命到期）、`outsideWorld`（离开世界，无尘无随机数）。结束后 `arrow.active = false`，调用端可以释放该槽。

## 原版行为要点（本模块据此实现，均有原版对照）

- **命中**（`Damage_PVE_Inner`）依次做：
  - 掷暴击：`Next(1,101) ≤ rangedCrit + max(bonusCritChance, 0)` 时暴击。
  - `Main.DamageVar(damage, player.luck)`。
  - `NextVector2FromRectangle(npc.Hitbox)` 两次抽取，用于粒子位置，只影响视觉。
  - `StrikeNPC(fromPlayer = owner)`，含战斗飘字 2 或 3 次抽取。
  - 史莱姆 HitEffect 尘粒：未死时数量为 ⌈伤害 / 生命上限 × 100⌉，死亡时为 50。
  - `ctx.onStrike`。
  - `ctx.onSound false`：受击音效 `HitSound`（`StrikeNPC_Inner` IL_0b1a..0b5d，HitEffect 之后）。
  - 若死亡，调用 `ctx.onSound true`：死亡音效 `DeathSound`（`checkDead` IL_05d0），然后调用 `ctx.onKill`，即调用端的 NPCLoot，玩家已参与击杀。
  - `penetrate−1`，`ai[2]` 置位 HarpyCharmed | HarpyCharmConsumed（`Arrow.features ||| 3`）。
  - 本帧结束时调用 `Kill`：先调用 `ctx.onKillSound`，即 `PlaySound(0, (int)X, (int)Y, 1)`（Dig，int 重载，不取 `SoundStyle._random`），然后生成 10 个 7 号尘。
- **免疫**：`maxPenetrate == 1` 时忽略 `npc.immune[owner]`，命中后也不写入。已实测：原有免疫 7 保持 7，原有 0 保持 0。
- **目标顺序**：按 NPC 槽从小到大，命中第一个合法且相交的 NPC 后，穿透用尽即停止。
- **撞块**（`HandleMovement`）：先抽 `Next(3)`。抽到 0 时还会做第二次可切割块扫描，干地里没有效果。然后 `Kill`，原版随后再推进一次位置。
- **回收请求**：1.4.5.8 没有木箭回收。`Kill` 对 type 1 只有声音和尘；`Kill_ExplodeTiles` 没有 type 1 分支；所有 `RequestNewItem` 和 `NewItem` 调用点都与木箭无关。`recoveryRequests` 恒为空。37 个用例中，箭自身死亡从未生成物品（原版实测）。
- **owner 标志**（`flags`，原版逐项比对）：`friendly`、`ranged`、`arrow` 为真；`hostile`、`npcProj`、`noDropItem` 为假；`tileCollide` 为真；`maxPenetrate` 为 1；不使用本地或静态 NPC 免疫。

## 范围外（调用端或其他叶负责）

- 液体（`wet` 恒为假，不处理入水尘、`WetCollision`）、可切割植被（`CutTiles`、484 号块）、压力板。
- 斜坡和半砖：碰撞代码与 Guide 箭共用，未单独做原版对照。
- 魔法箭袋、Harpy Charm 等饰品效果，多人模式和非本地 owner。
- 尘粒池饱和（仅在空池附近验证）、绘制（见 `OriginalForestGuideArrow.draw`）。
- NPC 死亡掉落规则：`onKill` 由调用端提供。回放用现有 `OriginalCombat.Loot.roll` 验证了绿、蓝史莱姆的凝胶和铜币掉落。
- `Projectile.netUpdate`、`localAI[2]` 声音槽，以及原版给粒子系统的请求。

## 声音（v2，2026-11-20）

开着窗口音频时，箭命中和箭死亡的声音会在原版位置从 `UpdateProjectiles` 流抽 `Main.rand`。v1 只能把它们当作边界。现在由调用端在 `Context` 中提供：

- **`onSound : OnSound`**：签名与 `OriginalStarterMelee.meleeHitNpcsWithText` 相同。
  - 参数：`death`、NPC 槽、被击后的 NPC、流。
  - 返回：解析出的 `NpcSound`、是否发生了调用（NPC 是否有该声音）、声音抽取之后的流。
  - 原版通道是 `OriginalNpcSound.strike death netId npc.position context random`：可听时抽音高 `Next(-10, 11)`。
- **`onKillSound : Vector → UnifiedRandom → Option NpcSound × UnifiedRandom`**：原版通道是本模块的 **`digSound context`**。门控与位置音量、声像与其他传统声音相同；可听时依次抽变体 `Next(3)`（资源 `Dig_{variation}`）和音高 `Next(-10, 11) × 0.01`；同一变体的上一个实例会被停止，这一步不抽随机数。
- **默认值**：`noStrikeSound`，以及不抽随机数的空 `onKillSound`，与 v1 的行为逐位相同。v1 的 39 例语料已在 v2 源码上重放通过。

**顺序**（原版实测）：HitEffect 尘 → `onStrike` → 受击音效 → [死亡音效 → NPCLoot] → `penetrate−1` → `Kill`（Dig → 10 个尘）。

**证据**：`.lake.nosync/original-bow-arrow-audio/`。
- 原版宿主：Mono 与未修改的 Terraria.exe 克隆；FNA.dll 克隆上加录音钩子，方法与已发布的 NightEnemies 证据相同。
- 有声语料：arm64 / x86_64 逐字节相同。
- 用例：受击不致死、致死（NPC_Hit_1 → NPC_Killed_1 → Dig）、两次命中（第二次受击停掉第一次的实例）、撞地 Dig、远处 Dig。
- 负控：8 个声音变异全部检出（受击、死亡缺失，死亡与掉落顺序，Kill 声音缺失或晚于尘，变体不抽，音高范围，位置不截断）。v1 的 23 个负控也在 v2 源码上重跑。
