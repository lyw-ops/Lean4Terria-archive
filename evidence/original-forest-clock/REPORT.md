# 原版森林时钟与小动物参数

基准为本机 Terraria 1.4.5.8，Classic，小世界种子 42，实际 326 格式存档。原版采样在 Mono 宿主执行专服程序集的单人路径。保留向导与老人，使用原来的全世界开场输入。玩家设为免伤，并用 `Player.UpdateSceneMetrics` 代替桌面光照引擎触发的场景扫描。两个边界样本在连续开场之后设置原版内存时钟到边界前 2 刻，再调用同一批原版更新方法。[捕获脚本](capture_clock.py) · [原版日志](native.log)

## 载入与帧次序

`.wld` 写入的是 Double 类型的当天时间。实际载入后，`WorldFile._tempTime` 和 `Main.time` 都为 `13500.0`，`Main.dayTime = true`，月相为 0。`LoadWorldFlags` 读入临时字段，`serverLoadWorldCallBack` 调 `SetOngoingToTemps` 恢复实时字段。做完原版角色出生后时钟仍为 `13500.0`。[读取字段](IO.WorldFile.LoadWorldFlags.il) · [载入回调](WorldGen.serverLoadWorldCallBack.il) · [恢复时钟](IO.WorldFile.SetOngoingToTemps.il)

| 帧 | 玩家之后、刷怪前 | 刷怪之后、NPC 更新后 | `UpdateTime` 之后 |
| --- | ---: | ---: | ---: |
| 1 | 13500 | 13500 | 13501 |
| 148，兔子 | 13647 | 13647 | 13648 |
| 534，绿史莱姆 | 14033 | 14033 | 14034 |

主循环先更新玩家、执行 `UpdateWorld_SpawnNPCs`，再更新 NPC；其后的 `UpdateWorld_Time` 计算 `dayRate` 并推进时间。534 帧的时钟、日夜标志、月相、小动物参数和原版随机表均通过回放。新采样和先前开场的时间、刷怪输出槽与全量 `SpawnNPC` 表也匹配。[原版帧入口](Main.DoUpdateInWorld_Inner.il) · [Lean 回放](replay.log) · [独立采样核对](shared-capture.log)

## 小动物参数的随机流

原版在 `LoadWorld` 和 `UpdateTime_StartNight` 调用 `NPC.setFireFlyChance`。这一版的 `WorldGen.genRand` getter 直接返回当前 `Main.rand`。两种写法在一次调用里使用同一个 RNG。读档时使用当时的 `Main.rand`；若为空，`LoadWorld` 用当前 `DateTime.Now.Ticks` 的低 32 位初始化。进入游戏后，`SwapRandom("UpdateTime")` 和 `SwapRandom("SpawnNPC")` 分别维护独立的对象，两条流首次都是世界种子 42。逐帧读回确认时钟阶段未改动森林生成流。[载入入口](IO.WorldFile.LoadWorld.il) · [genRand getter](WorldGen.get_genRand.il) · [命名随机流](Main.SwapRandom.il)

- 先抽 `Next(9)`。等于 0 时，用三次范围抽取给萤火虫设较高出现频率。否则抽 `Next(3)`，等于 0 时三项都设为 `999999`，其余情形走普通的三次范围抽取。
- 再抽 `Next(3)`。等于 0 时将蝴蝶设为 `999999`、抽臭虫分母 `Next(1,14)`。另外两种值将臭虫设为 `999999`、抽蝴蝶分母 `Next(1,21)`。随后抽 `Next(5)`，等于 0 时把选中的分母也设为 `999999`。
- `goldCritterChance` 由 `NPC` 静态构造器设为 **400**。读档、黄昏和黎明的样本中都保持 400。
- 受控加载种子 `20261117` 与此前开场一致。原版在 `setFireFlyChance` 前消耗 2 次、函数内 8 次、函数后 1 次。载入结果是 `stinkBugChance = 999999`、`butterflyChance = 11`、`goldCritterChance = 400`。萤火虫三项为 `40, 5, 7`。这些值保持到第 534 帧读完。读档随机表及种子由探针实测，前后抽取数属于本夹具。
- 另外直接调用原版方法核对 32 个种子和同一批种子开启十周年标志时的结果，共 64 组，覆盖 5、7、8 次抽取路径。两档周年状态下的 RNG 消耗相同。

[小动物方法](NPC.setFireFlyChance.il) · [静态初始化](NPC..cctor.il) · [原版记录](clock.json)

## 昼夜边界与接入

- 普通 `dayRate = 1` 时，白天 `54000` 和夜间 `32400` 仍属于原相位。该帧刷怪和 NPC 更新完成后，`UpdateTime` 把时间推进到严格大于上限，切相位并归零。过界帧之后的第一帧刷怪读取新相位和时间 0。
- 黄昏在时钟阶段重抽参数，本夹具的蝴蝶分母更新为 20。该帧的 `UpdateTime` 流在重抽前消耗 4 次、抽中 5 次、之后又消耗 2 次。重抽前的原版路径已包含天气及 `Star.NightSetup` 等更新，不应把整帧入口的 RNG 直接传给这次重抽。黎明增加月相并沿用黄昏抽出的参数。
- 入口可用 `readSaved wldBytes archive.terrain.header` 读取实际时间、日夜、月相和十周年标志。刷怪完成并更新 NPC 后再调用 `advance clock`。小动物重抽用 `rollCritters random tenthAnniversary`，传原版开始该抽取时的流，返回下一状态。概率字段和 `goldCritterChance` 可直接填入现有森林的 Nat 字段。
- Lean 模块覆盖时钟字段、有效速率递增、昼夜转换和小动物抽取。回放在本夹具中复用已测得的天气及事件 RNG 消耗，逐帧核对后续 55 个随机样本。天气、事件、睡眠或快进速率的判定，以及深夜自然刷怪超出这次实现。边界由原版运行时直接采样，未从开场连续运行到自然黄昏或黎明。

[时钟实现](../../Lean4Terria/OriginalForestClock.lean) · [黄昏入口](Main.UpdateTime_StartNight.il) · [黎明入口](Main.UpdateTime_StartDay.il)

从仓库根目录可用 `.lake/original-forest-clock/replay.sh` 重跑 Lean。附加 `--native` 会使用自己的存档和程序集副本重新采集。用 `python3 -B .lake/original-forest-clock/check_shared.py` 与原来的森林及居民采样交叉核对。

[后续读档调用栈与 534 帧气象对照](load/REPORT.md) 已转译本页白天夹具的 UpdateTime 抽取，并区分专服回调和桌面出生钩子。
