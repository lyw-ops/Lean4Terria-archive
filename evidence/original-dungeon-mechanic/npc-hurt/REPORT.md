# 被绑机械师受地牢敌怪伤害、致死与救援

Terraria 1.4.5.8 Classic 中，被绑机械师（NPC 123，`friendly`，非城镇 NPC）每次 `UpdateNPC` 都会执行 `CheckLifeRegen` 和 `GetHurtByOtherNPCs`。[OriginalDungeonMechanic](../../../Lean4Terria/OriginalDungeonMechanic.lean) 原有的 `advance` 和 `rescue` 都没有这两步。本目录补上被现有地牢敌怪伤害的完整路径：受伤、致死，以及受伤后的救援。每一部分都给出原版证据和负控。`advance`、`spawn`、`rescue` 保持原样，供现有生产调用继续使用。

## 原版顺序

[UpdateNPC](../../original-dungeon-slime/il/Terraria.NPC.UpdateNPC.il) 的顺序是：AI → `immune[]` 倒数 → 重力 → `CheckLifeRegen` → `GetHurtByOtherNPCs(AllNPCs)` → `UpdateCollision` → `FindFrame` → `CheckActive` → 清除 `justHit`。

- [CheckLifeRegen](il/Terraria.NPC.CheckLifeRegen.il)：生命低于上限时，`friendlyRegen` 每次更新 +1（123 与 124 都是 +1，向导 22 才另加 5）。超过 180 时归零并回 1 点生命。
- [GetHurtByOtherNPCs](il/Terraria.NPC.GetHurtByOtherNPCs.il)：`immune[255] != 0` 时跳过。否则按槽序找第一个满足以下条件的 NPC：不是自己、活跃、非友好、伤害 > 0，且 `Hitbox` 相交（另排除 624、690 和会反咬的小动物）。
- [BeHurtByOtherNPC](il/Terraria.NPC.BeHurtByOtherNPC.il)：`DamageVar(攻击者.damage)` 抽 1 次随机数 → `StrikeNPCNoInteraction(伤害, 6, 远离攻击者中心的方向)`，没有玩家归属 → `immune[255] = 30`。打击过程中：
  1. 战斗文字抽 2 次随机数。
  2. 城镇 NPC（即救援后的 124）在 `StrikeNPC_Inner` `IL_01d6` 再抽一次 `Next(300)`，并设置 `ai[0] = 1`、`ai[1] = 300 + 该值`、`ai[2] = localAI[3] = 0`，朝向改为受击方向。
  3. 执行 `HitEffect`，然后播放 `NPCHit1`。
- 受击效果（`HitEffect` `IL_1d19b`，123 和 124 共用）：
  - **存活**：生成 `⌈伤害 / 250 × 100⌉` 个 type 5 血尘，速度 (方向, −1)。
  - **致死**：生成 50 个血尘，速度 (2.5×方向, −2.5)，再生成 5 块碎片：151 在身体顶部，152 在 +20 像素（两块），153 在 +34 像素（两块）。屏幕外的血尘被剔除，不抽随机数。碎片不受屏幕剔除，只在多人服务器（`netMode == 2`）跳过；每块碎片抽 `Next(10, 31)` 和 `Next(-20, 21)`，速度 = NPC 速度 + (0.1×后者, −0.1×前者)。
- **致死的后续**：`checkDead` 播放 `NPCDeath1` 并执行 `NPCLoot`。价值为 0，钱币阶段仍抽 10 次随机数但不掉钱；心和星按玩家缺血、缺魔掉落。然后设 `active = false`，最后 `immune[255] = 30`。**同一次更新仍会执行 `UpdateCollision`，按击退速度移动**，随后 `CheckActive` 因不活跃直接返回：不减计时，也不计入附近权重。槽位此后可被复用；没有玩家交互，所以不计旗帜。
- **救援**（[AI_000_TransformBoundNPC](il/desktop.Terraria.NPC.AI_000_TransformBoundNPC.il) → [Transform](il/desktop.Terraria.NPC.Transform.il)）：`SetDefaults(124)` **保留** `immune[255]` 和 `friendlyRegen`，生命按比例换算。同一次 `UpdateNPC` 接着对新的 18×40 身体做 `immune[]` 倒数、生命回复（+1）和 `GetHurtByOtherNPCs`，免疫已结束且贴着敌怪时，救援当刻就会受伤。124 是城镇 NPC，`CheckActive` 直接返回。

## Lean 接口

```lean
structure HurtBound where bound : Bound; friendlyRegen : Int := 0
structure Other where slot; typeId; active; friendly; damage; position; width; height
structure Gore where typeId : Nat; position velocity : Vector
structure Hit where
  attacker : Nat; rolled damage direction : Int; dust : Array DustParticle
  killed : Bool := false; gores : Array Gore := #[]; drops : Array OriginalItems.Drop := #[]
  panic : Option Int := none                     -- 城镇 NPC 的 ai[1]
def advanceAmong (world player) (slot : Nat) (others : Array Other) (rng) (h : HurtBound)
  (pool : DustPool := { enabled := false }) (loot : OriginalCombat.Loot.Context := {}) : HurtStep
def rescueAmong (world player) (slot : Nat) (others : Array Other) (names : Array String) (rng)
  (h : HurtBound) (pool := { enabled := false }) (loot := {}) : RescueStep   -- resident, rng, pool, hit
```

`advanceAmong` 原有的调用方式不变，只新增末尾的可选参数 `loot`。`hit.killed` 为真时依次播放 `NPCHit1` 和 `NPCDeath1`，生成碎片，插入掉落；槽位此后不活跃。`pool.enabled = false` 表示宿主不生成尘粒，碎片仍然抽随机数。`rescueAmong` 返回的居民带有 `friendlyRegen` 和 `hostileImmunity`（即 `immune[255]`）；救援当刻受伤时，同时写入 `direction`、行走状态和 `timer = 300 + Next(300)`，与向导模块 `hostileContact` 的写法一致。救援当刻被打死属于城镇 NPC 死亡，返回 `unsupported`。

## 原版证据

| 来源 | 结果 |
| --- | --- |
| [自然轨迹](results.log)：专服宿主，原版保存的种子 42 战后档，正式 `step` 顺序，固定免疫玩家。站位 (3246, 566)、(3247, 726)、(3387, 604) | 4,770 次更新、19 次受伤（攻击者为愤怒骷髅 31、294、295、296、−13、−14）、14 次回复，全部逐位一致，含完整随机表。旧 `advance` 分别从第 709、397、418 刻起与原版不同 |
| 专服宿主受控致死：在槽 1 放 5 生命机械师，槽 2 放重叠的骷髅，关闭刷怪 | 1 次致死更新一致，含碎片抽取、钱币与魔力星掉落（宿主玩家魔力为 0），完整随机表；旧 `advance` 第 1 刻即不同 |
| [桌面受伤边界](hurt-results.log)（[原版记录](combat-hurt-w1y2ueit/native.json)） | 45 例：36 次非致死受伤，270 个血尘，完整随机表；1 例致死核对状态、50 个血尘和 5 块碎片。旧 `advance` 在 37 例中不同 |
| [桌面致死与救援](edges-results.log)（[原版记录](combat-edges-vq8c9xc2/native.json)，[采样器](HurtProbe.cs) `edges`，[回放](EdgesReplay.lean)） | 17 次致死：攻击者 31、294、32、33、34、71，覆盖两侧、屏幕外、移动中、回复后致死、恰好归零。逐位核对死后位置、不活跃、生命、免疫与回复计数、血尘、碎片类型和坐标及速度、心或星掉落，以及完整随机表。7 次救援：免疫 20 且无敌怪、免疫 0 贴敌、免疫 30 贴敌、免疫 1 贴敌、回复计数 180、满血贴敌、无敌怪；核对名字、比例生命、`friendlyRegen`、`immune[255]`、坐标、速度、朝向、住处和随机表。其中 3 例当刻受伤，另核对 `ai[0] = 1` 与 `ai[1]` |

负控：

| 负控 | 结果 |
| --- | --- |
| 在死亡位置停住、不继续移动 | 17 例中 17 例与原版位置不同 |
| 不生成尘粒的粒子池 | 17 例中 15 例与桌面随机流不同（屏幕外 2 例本来就没有尘粒） |
| 原 `rescue`（丢掉两个计数、不回复、不受伤） | 7 例中 7 例与原版不同 |

原有机械师回归（8 个分配与鼠标用例、65 帧、4 次救援、24 个名字）在扩展后的模块上重跑通过。[日志](mechanic-regression.log)

所有原版运行都在私有沙箱副本中进行。6 次运行前后原版程序与世界源文件的 SHA-256 不变，本目录没有符号链接，没有打开窗口。救援采样需要城镇 NPC 档案贴图，探针按 [tex_sizes.json](tex_sizes.json)（本机 XNB 尺寸）提供只有尺寸的贴图，与 Codex 的机械师探针做法相同。

## 对上一版报告的更正

上一版写“`rescue` 无需改动”，这是错的。原版救援保留 `immune[255]` 和 `friendlyRegen`，并在同一次更新中回复和受伤。原 `rescue` 把两个计数置零，也没有这两步，7 个救援例全部与原版不同。生产应改用 `rescueAmong`。

## 生产接线建议（主会话 / Codex）

1. `Actor.boundMechanic` 加上 `friendlyRegen : Int := 0`，与 `body` 一起组成 `HurtBound`。`immune[255]` 已在 `body.immune` 中。
2. 正常更新改调 `advanceAmong world localPlayer index others random h pool loot`。
   - `others`：取当前 `actors` 中其它槽，低槽已是本刻状态、高槽还是上刻状态，与原版的读取方式一致。
   - `pool`：沿用暗黑施法者的视口粒子池。
   - `loot`：用 `State.lootContext`。
3. 处理 `hit`：
   - 把 `hit.dust` 加入 `guideDust`，在机械师位置播放 `NPCHit1`。
   - `killed` 时另外：播放 `NPCDeath1`；把 `gores` 交给碎片绘制（可只用于显示）；把 `drops` 插入 `worldItems`；设置 `noSpawnCycle`。之后槽位不活跃，可按现有空槽规则复用。
4. 救援改调 `rescueAmong`。返回的居民已带上两个计数，当刻受伤则带上 `hit`（处理方式同上）。
5. `unsupported` 写入 `npcBoundary`：救援当刻被打死，或攻击者使用改写判定框的特殊类型。

## 范围外与后续

- **124 后续战斗**：向导模块的 `hostileContact` 对所有居民都按 +6 回复，机械师应为 +1。它也没有城镇 NPC 受击效果、致死、`NPCDeath1` 和墓碑。建议另开任务。
- 救援当刻被打死（城镇 NPC 死亡）。
- Dryad's Ward 反伤、蜜蜂伤害、会反咬的小动物、改写判定框的特殊类型。
- 多人服务器（`netMode == 2` 时不生成碎片）、液体、门、商店与住房。

## 复跑

```sh
d=.lake/original-dungeon-mechanic/npc-hurt
bash $d/replay.sh          # 3 条自然轨迹 + 专服致死
bash $d/hurt_replay.sh     # 45 例桌面受伤边界
bash $d/edges_replay.sh    # 17 次致死 + 7 次救援
python3 -B -I $d/session_capture.py --world $PWD/$d/post-skeletron.wld --player 3246 566 --frames 1200
python3 -B -I $d/session_capture.py --world $PWD/$d/post-skeletron.wld --player 3246 566 --frames 4 --scripted-death 3244 566
python3 -B -I $d/combat_capture.py hurt
python3 -B -I $d/combat_capture.py edges
```
