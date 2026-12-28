# Terraria 1.4.5.8 Classic 森林环境生物

## 读档和运行入口

`desktopStart` 从读档后进入角色出生时的外层 `Main.rand` 开始。角色的 `RabbitOrderFrameHelper.Reset` 切到动画状态 0，抽 `Next(1,4)` 和 `Next(180,3600)`。本地玩家进入世界的 `WorldLoaded` 钩子随后建 `AmbienceServer`，抽 `Next(600,7200)` 设初始计时。可在各自原版调用点单独用 `rollRabbitOrder` 和 `worldLoaded`。十周年的计时使用原版整数除 2。[角色初始化 IL](../original-forest-clock/load/desktop/RabbitOrderFrameHelper.Update.il) · [桌面进入世界钩子](../original-forest-clock/load/desktop/Initialize7-hook.il) · [环境计时 IL](desktop/AmbienceServer.ResetSpawnTime.il)

正常单人 `DoUpdate` 先执行 `UpdateWindyDayState`，再执行 `AmbienceServer.Update`、`updateCloudLayer` 和 `UpdateWeather`。把本帧天气变动前的时钟、目标风、云量透明度、原版群系旗标和活跃玩家槽传给 `step state world players outerRand`。将返回的 `random` 交给本帧天气，并保留返回的 `state`。玩家位置使用左上角的像素 Y。函数先看旧计时，正值只扣 dayRate；扣到零时下一次调用才尝试生成。[桌面顺序](../original-forest-clock/load/desktop/Main.DoUpdate.il) · [环境阶段 IL](desktop/AmbienceServer.Update.il)

到期先重新抽计时，再从能见到天空或地狱背景的活跃玩家中选一名。一名候选也消耗 `Next(1)`。按原字典顺序过滤合适的天气、高度和群系。如果有偏好候选先抽 `Next(5)`，小于 3 时只从匹配群系的种类中取，其他情况下匹配群系的种类仍在候选内。无可用种类时结束。选出种类后，序列化用外层 `Main.rand.Next()` 产生请求种子。返回值 `SkySpawn` 含玩家槽、原版种类字节与独立种子。桌面稍后用种子初始化本地 FastRandom 并构造实体，渲染接线可以直接消费请求。[原版序列化](desktop/NetAmbienceModule.SerializeSkyEntitySpawn.il) · [客户端构造](desktop/AmbientSky.Spawn.il)

## 原版对照

两个原版单人探针都读取同一份种子 42 的真实小世界档。以两种固定的读档 `Main.rand` 开始，保留原始 NPC 槽和命名的生成、NPC 及时间阶段。读档后实测调用原版 `Player.Spawn` 再调用 `WorldLoaded`，按桌面顺序保留同一个外层 RNG 对象。专服宿主通过独立调用钩子绕过桌面相机初始化。桌面回调顺序来自本机桌面程序集。绘制阶段由生产入口接线。[采集脚本](capture.py)

| 读档随机种子 | 连续帧 | Rabbit 两个抽取 | 原版初始计时 | 首次实际生成请求 |
|---|---:|---|---:|---|
| 20261139 | 1210 | 3、1412 | 1205 | 第 1206 帧，槽 1，Butterflies 8，种子 24459380 |
| 20261117 | 6992 | 3、811 | 6987 | 第 6988 帧，槽 1，AirBalloon 3，种子 525559125 |

短轨迹结束时，槽 0 的老人和槽 1 的向导均仍活动。长轨迹也从原始居民起步，之后原向导槽由非城镇 NPC 占用。两个触发帧都消耗四次外层抽取。短轨迹依次得到重新计时 6116、玩家选择 0、种类索引 2、种子 24459380。长轨迹对应为 6964、0、1、525559125。短轨迹的蝴蝶分母是 5，候选顺序是 BirdsV、AirBalloon、Butterflies。长轨迹的蝴蝶分母是 11，候选为 BirdsV、AirBalloon。实际生成请求在原版序列化时记录。[短轨迹原版记录](residents-native.log) · [长轨迹原版记录](forest-native.log)

共 8202 帧连续 Lean 重放，逐帧核对计时、包字段、环境阶段以及后续天气阶段的完整 56 项随机表和索引。附加 12 个隔离的原版场景，覆盖扣到零、速率跨零、天空和地狱深度边界、雨中无候选、玩家活动状态与沙漠偏好的两个出口。定时路径外的调试强制队列留在宿主。原版的 FastRandom 风计数种子仍由每次采集时生成，重采后天气随机推进可能改变首个请求中的种类与种子。[重跑](replay.sh) · [结果](results.log) · [隔离场景](edges-native.log)
