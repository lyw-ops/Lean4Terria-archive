# 种子 42 的向导与老人

在 Terraria 1.4.5.8 的普通小世界，读取实际的 326 格式 `.wld`。两名居民始终留在原槽位。输入为白天、玩家在出生点不动、两名居民起初满血。原版证据来自本机 Mono 宿主执行 1.4.5.8 专服程序集的单人更新路径。宿主推进 `GameUpdateCount`，调用 `Player.UpdateSceneMetrics` 代替桌面光照引擎触发的扫描。玩家设为免伤，宿主跳过物品、碎片、投射物、尘粒、地形随机生长和网络阶段。[原版捕获脚本](capture_guide.py) · [原版抽取记录](native-rolls.log)

## 载入与阶段

| 槽号 | 类型 | 名字 | 左上坐标（像素） | 住所（地格） |
| --- | --- | --- | --- | --- |
| 0 | 37，老人 | 空 | (56303, 3160) | (3519, 200)，有住所 |
| 1 | 22，向导 | Levi | (33631, 4856) | (2102, 307)，无住所 |

`NPC.UpdateNPC(i)` 的参数是 NPC 槽号。因此向导在本档走 `UpdateNPC(1)`，老人在同一帧先走 `UpdateNPC(0)`。角色出生左上坐标是 `(33630, 4870)`。出生前 `townNPCs` 为 0，出生后首次扫描得到 1。场景扫描用玩家中心周围 `3840 × 2400` 的半开矩形测试活跃城镇 NPC 的整数中心。Levi 在范围内，老人远在地牢入口。两人在整个采样中都占着活动槽，各自 `npcSlots = 1`，`CheckActive` 的城镇分支使两人对 `nearbyActiveNPCs` 的贡献均为 0。[载入 IL](WorldFile.LoadNPCs.il) · [场景扫描 IL](../original-forest-spawn/1.4.5.8/probe/il/SM.ScanNPCPositions.il) · [活动检查 IL](NPC.CheckActive.il)

每帧依次更新玩家、生成 NPC、按槽号升序更新 NPC、推进时钟和刷新场景扫描。生成使用先前扫描的城镇计数，并独立推进 `SpawnNPC` 随机流。`UpdateNPCs` 下的 NPC 共用另一条流。两条流都由原版首次按世界种子初始化为 42。分配完槽后，新生成的 NPC 在同一帧首次更新。第 148 帧兔子进入槽 2，第 534 帧绿史莱姆进入槽 3（`type = 1, netID = -3`）。两帧的 NPC 更新阶段结束时，玩家的 `nearbyActiveNPCs` 分别从 0 到 1、从 1 到 2。带 RNG 记录的采样与先前的无记录捕获在全部 534 帧的玩家位置、城镇计数、附近活动槽计数、生成槽状态、`SpawnNPC` 随机表和可比较的 NPC 阶段活动状态一致。[连续生成对照](../original-forest-spawn/1.4.5.8/REPORT.md#36-完整世界同一-spawnnpc-流连续推进种子-42保留向导) · [交叉核对](shared-capture.log)

## Lean 连续回放

`OriginalForestGuide.load` 从实际世界档读取记录。以原版载入后的地形、以及直接以 `.wld` 解析出的地形各跑一次。两次均从存档和种子开始连续推进到第 534 帧，1,068 次居民更新通过。核对了槽号、活动和城镇标志、住所、当前及旧位置与速度、方向、目标、两组 AI 值、碰撞、楼梯、生命、动画计时和取帧。浮点字段比较 IEEE 位。老人第 17 帧从离屏处返回住所上方，Levi 第 50 帧因地形起跳、第 74 帧向左转、第 251 帧回到闲置，第 534 帧站在 `(33521.5546875, 4928)`。两人全程保持活动，目标均为 255。每帧场景城镇计数都为 1。[Lean 原版地形回放](lean-replay.log) · [Lean 存档地形回放](lean-saved-terrain.log)

两种居民共 4,308 次随机抽取，老人 1,800 次，Levi 2,508 次，每次的参数和返回值均一致。每帧额外核对该随机流的后续 55 个整数。兔子和绿史莱姆在这段原版记录中分别抽了 3 次、2 次。居民回放用记录中的这 5 次抽取参数推进同一随机流，并核对结果。居民的状态和随机调用均由 Lean 模型计算。捕获中的自然生成事件来自原版主循环，选址的 Lean 对照见上方连续生成报告。[抽取明细](guide.json)

本地原版 `NPC_22.xnb` 为 40 × 1456（26 行），`NPC_37.xnb` 为 40 × 1176（21 行），每帧 40 × 56。帧数取自原版 `Main.npcFrameCount`，`Resident.textureFrame` 将已逐帧核对的帧号转换成原版纹理的源矩形。[XNB 尺寸](xnb.log) · [帧数读回](native-rolls.log)

## 接入

- `OriginalForestGuide.load archive` 返回 `Array (Option Resident)`，数组索引就是原版城镇 NPC 槽号。已保存的其它城镇 NPC 保留对应索引并由调用方负责。场景计数也应计入这些其它居民。
- 先运行刷怪，再按共用槽从小到大调用 `OriginalForestGuide.step world npcRandom resident`。把 `Step.resident` 写回同一槽，把 `Step.random` 传给下一槽。场景扫描使用 `townCount playerCenter residents`。`Resident.nearbyActiveSlots` 是 0。
- `World.dungeon` 使用原版地牢入口坐标。本夹具等于载入时老人的 `homeTile`。绘制用 `Kind.textureName`、`Resident.textureFrame` 和 `spriteDirection`。
- 验证范围到第 534 帧，覆盖两名居民在上述干地、白天、无人交谈的开场。住房变更、夜间与事件、入液、靠近或攻击居民的敌怪、其他 NPC 挡路、门与家具互动等超出此次轨迹。此接口遇到它能识别的边界会返回 `Except.error`，调用方需保证其余环境前提。验收未经过桌面常规入口。

从仓库根目录重跑：

```sh
.lake/original-forest-guide/replay.sh
.lake/original-forest-guide/replay.sh --saved-terrain
python3 -B .lake/original-forest-guide/check_shared.py
```

加 `--native` 会用本机原版及既有的森林宿主重采 534 帧，再跑 Lean。探针在自己的目录使用专服程序集和存档副本。
