# Terraria 1.4.5.8 向导首次射箭

## 生产接线

`OriginalForestGuideBow.State` 与同槽位的 `OriginalForestGuide.Resident` 一起保存。它活跃时原版状态是 `ai[0]=12`，`Resident.timer` 和 `turnTimer` 分别对应 `ai[1]`、`ai[2]`。这次实现覆盖 Classic 初期的普通向导。目标沿用 `OriginalForestCritter.Other`，传入原版威胁扫描选定侧的候选与对侧候选。原版扫描半径是 700 像素，普通状态的 200 像素 `PrettySafe` 提前返回在攻击状态会跳过。左右候选顺序和目标能否追踪由调用者保持。[桌面 AI](desktop/NPC.AI_007_TownEntities.il)

1. 在普通活动和移动意图都已经更新后，进入共用 town AI 尾段。先递减 `localAI[1]`，再调用 `attempt` 执行这次 `Next(60)`。如果现有接线已经消费该次且结果为 0，直接调用 `enter` 做视线、仰角和入状态。原版只有所选侧的视线失败时才试对侧。归一化瞄准 Y 在闭区间 [−0.5, 0.5] 时可进入。保存前活动到 `localAI[2]`，设 `ai[1]=30`、`ai[2]=瞄准 Y`、`localAI[3]=0`，以目标和向导的左上角 X 设置 `direction`。[入口 IL 693F–6A72](desktop/NPC.AI_007_TownEntities.il)
2. 进入当帧照常走 NPC 碰撞，再运行 `findFrame`。着地时 `FindFrame` 才把 `direction` 抄到 `spriteDirection`，并在 `NPC_22.xnb` 上选瞄准行。图片 40×1456，共 26 行，每行 40×56。向上、平射和向下分别使用第 21、23、24 或 25 行，行号从零开始，精确边界见 `GetShootingFrame`。[原版动画](desktop/NPC.FindFrame.il) · [角度分档](desktop/NPC.GetShootingFrame.il) · [本机图集](xnb.txt)
3. 后续从 `advance` 走 `ai[0]=12`。每帧水平速度乘 0.8，`ai[1]` 减 1，`localAI[3]` 加 1。第一次推进时清零动画计数再发射，箭按上一帧已更新的 `spriteDirection` 选相符侧目标，瞄准目标中心上方 4 像素。目标失效或方向不符时，基础射向为水平。基础速度 10，两个轴分别加上 `Float32(NextDouble()) * 1.4 - 0.7`。射点用碰撞前向导中心加 `(16 * spriteDirection, −2)`，调用 `NewProjectile` 时归属为本地 `myPlayer`，来源为向导实体。原版随后设置 `npcProj` 和 `noDropItem`。[发射 IL 3E9F–4548](desktop/NPC.AI_007_TownEntities.il) · [散布公式](desktop/Utils.RandomVector2.il) · [原版生成](desktop/Projectile.NewProjectile.il)
4. `ai[1]` 归零时，两次 `Next(20)` 分别设 `ai[1]=30+roll` 和 `localAI[1]=localAI[3]=15+roll`，并清零 `ai[2]`。从受困状态进入且当前仍有危险时回到 8，其余回到 0。`advance` 返回共用尾段之前的值，尾段同帧对 `localAI[1]` 再减 1，可用 `State.afterTownCooldown`。目标已消失时共用尾段还可能执行普通闲逛随机检查。运动后恢复已有的普通 `FindFrame` 分支。原版在 `UpdateNPCs` 随机流中生成箭，同一世界更新稍后切到独立的 `UpdateProjectiles` 随机流推进箭。[退出 IL 45B7–462B 及尾段 IL 58C1](desktop/NPC.AI_007_TownEntities.il) · [世界阶段顺序](desktop/Main.DoUpdateInWorld_Inner.il)

## 原版射击场记录

探针执行本机桌面 `Terraria.exe` 的 `NPC.UpdateNPC`。向导初始在世界像素 (2192, 2360)，站在第 150 格的平地上。右侧绿史莱姆初始中心相对向导为 (+64, +12)，左侧蓝史莱姆为 (−64, −20)。每个场景固定史莱姆位置，向导照常行动。第三个场景在已进入瞄准后移除目标，第四个在向导身后加墙，由原版运动进入受困状态。原版攻击状态与随机结果均由执行生成。独立探针副本只在 `InternalSample`、`Next(int)`、AI 检查点和 `NewProjectile` 入口记录。[探针](Probe.cs) · [观察点补丁](Patch.cs)

四条轨迹都是第 37 帧抽中 `Next(60)=0`，随机游标由 37 至 38。当帧没有箭。第 38 帧 `localAI[3]=1`，原始随机样本为 1150454279、1729120475，游标由 38 至 40。实际生成木箭 type 1，伤害 12、击退 2.75、AI 参数全零。原版对象 10×10，碰撞位置是生成中心减去 (5, 5)，友好、可碰砖、穿透 1、寿命 1200、`aiStyle=1`。本机 `Projectile_1.xnb` 为 14×32。[原始数据](native.json)

| 场景 | 入状态前活动 | 朝向 | 瞄准行 | 原版生成中心 | 原版初速度 |
| --- | ---: | ---: | ---: | --- | --- |
| 右侧绿史莱姆 | 1 | +1 | 24 | (2175.50048828125, 2378) | (10.018013954162598, 1.2265830039978027) |
| 左侧高位蓝史莱姆 | 1 | −1 | 21 | (2230, 2378) | (−9.716057777404785, −1.7230687141418457) |
| 发射前目标消失 | 1 | +1 | 24 | (2175.50048828125, 2378) | (10.050010681152344, 0.42725831270217896) |
| 受困并向右射击 | 8 | +1 | 24 | (2217, 2378) | (9.964292526245117, 1.7337915897369385) |

第 67 帧的两个退出掷骰为 14 和 7。因此等候为 44，尾段前两处冷却为 22，尾段后 `localAI[1]=21`、`localAI[3]=22`。绿、蓝及移除目标场景恢复 0，靠墙场景恢复 8。四例都恢复普通第 0 行。移除目标的场景共有九次原版 RNG 调用，头两次属于射箭退出，其余七次来自共用 AI 尾段。

共 268 个原版 NPC 帧，148 次真实弓攻击掷骰和 4 次真实生成。Lean 从 seed 42 逐项核对所有原始随机样本、56 项表和游标。以原版入状态前检查点喂入弓模块，连续核对入状态、平地移动、逐帧状态 12、动画、生成位置和速度，以及退出时序。捕获截止在 NPC 阶段和新生箭对象，箭飞行、命中及实际窗口渲染留给后续生产接线。

从仓库根目录执行 `bash .lake/original-forest-guide-bow/replay.sh --native`。[验收日志](results.log)
