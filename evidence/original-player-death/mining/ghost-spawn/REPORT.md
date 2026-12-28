# Terraria 1.4.5.8 Classic 墓碑鬼魂选址

普通白天种子 4 通过原版 `Player.PickTile` 敲碎墓碑，在选址前消耗 6 次玩家阶段随机抽取。原版 `NPC.SpawnOnPlayer` 随后抽 20 次，最终支撑格为 `(1986,286)`。传给 `SpawnBoss` 的角色底部坐标为 `(31784,4576)`。NPC 316 出现在槽 1，左上像素为 `(31772,4532)`，速度为 0，宽高为 `24×44`，生命 50、伤害 15、防御 4、击退抗性 0.5。槽保护计数为 2，初始 `timeLeft=18740`、`aiStyle=22`、`ai=[0,0,0,1]`、`alpha=100`，关闭重力和地格碰撞。

| 原版用例 | 选址抽数 | 最终地格 | NPC 槽 |
| --- | ---: | --- | ---: |
| 白天敲墓碑 | 20 | (1986,286) | 1 |
| 玩家移动 17.75 px 向右、11.5 px 向上 | 20 | (1987,286) | 1 |
| 同一移动加上 19 号平台 | 20 | (1987,280) | 1 |
| 左侧地图边界 | 28 | (92,296) | 1 |
| 玩家 scope | 20 | (1961,290) | 1 |
| 槽 1 有活动 NPC、空槽 2 仍受保护 | 20 | (1986,286) | 3 |

6 组共 128 个 `Next(min,max)` 返回值和上下界逐次一致。也核对了原版空间检查、屏幕检查、`SpawnBoss` 参数、出生槽位及初始数值，随后比对整个随机流的下 55 次。边界用例的第一个屏幕检查候选为 `(9,296)`，遭拒后，之后几轮会重用该候选，直到能替换。已按实际程序保留此状态。

可选区来自玩家左上地格周围的 168×104 矩形，贴地图边界裁剪。每轮至多取 30 对横纵坐标，共 200 轮。初始格活跃且为实心时跳过；房屋墙影响非最后一轮。初始位置在安全矩形外时向下找第一块实心格，之后检查上方 2×3 地格的空间与岩浆，再按 1920×1200 生成视口检查所有活跃玩家。最后一轮放宽安全矩形、房屋墙、空间与屏幕条件。原版范围和候选检测证据见 `Spawner.GetSpawnArea.il`、`Spawner.HasTileSpawnSpace.il`、`Spawner.CheckNotSpawningOnScreen.il`，主控条件见上一级的 `NPC.SpawnOnPlayer.il`。Lean 模型覆盖普通单机世界，特殊种子的空中选址与地牢视口变体留待单独对照。

## 接到墓碑拆除

构造 `OriginalGhostSpawn.World`，传入当前地形的 `OriginalCollision.Grid`、`OriginalWallWork.Tables.wallHouse` 判定、当前所有玩家以及 NPC 槽的活跃、保护计数和可替换标志。传给 `spawnOnPlayer` 的玩家为 `CheckSign` 选中的最近玩家，单人时就是本地角色。输入流使用 `SpawnGravestoneGhost` 回调收到的随机流。该流已经完成墓碑掉落与 `Next(8)` 判定。

返回 `result.random` 给玩家阶段。若有 `result.ghost`，用给出的槽和状态插入 NPC，再将活动鬼数加 1。当选址成功且所有槽都不可用时，返回空 NPC 并保留已消费的随机流。铜镐路径在玩家阶段完成创建，随后 NPC 阶段更新鬼魂。

## 追踪与 XNB 像素帧

附加样本 `base-ai.json` 从白天种子 4 的同一生成路径出发，记录初始状态及接下来的 200 次原版 `UpdateWorld_NPCs` 更新。Lean 的 `Ghost.advancePursuit` 对上了每帧 Float32 位置、速度、旋转、两轴朝向、四项 AI 数据与贴图索引。原版 NPC 阶段的随机流在这 200 帧内保持同一状态，鬼魂从 `(31772,4532)` 追到约 `(32153,4686.26)`。该函数处理干燥地形、目标活着且 3000 像素内的正常追踪与动画。通用 NPC 寿命、伤害接触、目标死亡或距离过远的淡出由生产 NPC 更新处理。

原版 `Images/NPC_316.xnb` 解包尺寸为 40×224，`npcFrameCount[316]=4`。原版客户端的 `FindFrame` 以纹理高除以帧数得到 56，探针的无窗口模式得到等价的帧索引。每 6 次更新前进一帧，横速为正或为负时更新 `spriteDirection`，横速乘 `0.1f` 为渲染角度。使用 `ghost.textureFrame` 取得源矩形 `(0, 56×frameIndex, 40, 56)`。

```sh
.lake/original-player-death/mining/ghost-spawn/replay.sh --native
.lake/original-player-death/mining/ghost-spawn/replay.sh
```
