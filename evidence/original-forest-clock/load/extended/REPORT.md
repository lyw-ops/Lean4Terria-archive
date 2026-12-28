# Terraria 1.4.5.8 Classic 森林干燥天气

## 桌面读档

桌面 `WorldGen.playWorldCallBack` 调用 `WorldFile.LoadWorld`。世界头读取先调用 `clearWorld`，其 `ResetWindCounter(true)` 以一次新建 GUID 的有符号哈希初始化局部 `FastRandom`。先抽 `Next(900,2701)` 写普通风计数，再在同一局部实例上抽 `Next(10,31)` 写极端风计数。每次重置重新创建实例，外层 `Main.rand` 不受这两次抽取影响。Lean 转译了 48 位种子更新及有符号溢出拒绝取样。[清理世界](../desktop/WorldGen.clearWorld.il) · [风计数重置](../desktop/Main.ResetWindCounter.il) · [GUID 来源](../desktop/FastRandom.CreateWithRandomSeed.il) · [FastRandom 取样](../desktop/FastRandom.Next.il)

`LoadWorldFlags` 读出云背景已存状态、Int16 云数和 Float32 目标风，立即将目标风复制到当前风。云背景透明度取存档值是否至少为 1，运行计时改为外层 `Main.rand` 的 `-Next(8640,86400)`。液体读档结算后，同一条加载流抽 `Next(3600,18000)` 设首个天气计数，再跑小动物分母。桌面重建的可视云读 `Cloud.rand`，该流由 `Cloud` 自行初始化。待定云数的初始 200 来自 Main 静态初始化，重开世界要使用当时的待定云数。[存档字段](../desktop/IO.WorldFile.LoadWorldFlags.il) · [液体后的抽取](../desktop/IO.WorldFile.LoadWorld.il) · [桌面云 RNG](../desktop/Cloud..cctor.il)

桌面回调在主线程调用 `Player.Spawn`，`RabbitOrderFrameHelper.Reset` 先抽外层 `Next(1,4)` 和 `Next(180,3600)`，本地进入世界的钩子随后调用 `AmbienceServer.ResetSpawnTime`，取 `Next(600,7200)`。逐帧探针用原版专服程序集走单人方法，专服入口的环境钩子在探针的玩家出生前。保留加载流的场景按宿主的实际顺序核对了 13 次初始抽取后的完整表。[桌面玩家出生回调](../desktop/%3CplayWorldCallBack%3Eb__179_0.il) · [玩家进入钩子](../desktop/Initialize7-hook.il) · [兔子动作初始化](../desktop/RabbitOrderFrameHelper.Update.il) · [原版加载抽取](../callers.log)

## 接入接口

- `readSavedWeather originalBytes header` 解出存档云数及风。以相应阶段的加载流调用 `rollCloudBackground` 和 `finishOrdinaryLoad`，再把两项结果、存档数据和一次独立的风 GUID 哈希交给 `dryWeatherFromLoad`。若调用方已有存档字段，也可直接构造 `SavedWeather`。
- 桌面 `DoUpdate` 路径先更新风天音乐状态和环境生物，然后调用 `updateCloudLayer` 和 `UpdateWeather`，正常速率各执行一次。此时调用 `advanceDryWeather weather outerRand`。输入用当时的外层 `Main.rand`，`hasLifeCrystal` 是有任一活跃玩家的原版 `statLifeMax ≥ 120`。当进入本帧时 `windCounter ≤ 1`，给 `windGuidHash` 新的一次独立哈希。用返回的新目标风跑稍后的 `SpawnNPC`，用返回的当前风跑 NPC 之后的 `UpdateTime`。重抽目标风的当帧，当前风仍朝旧目标插值。显示云层和环境生物拥有各自的更新步骤。[DoUpdate 顺序](../desktop/Main.DoUpdate.il) · [世界内顺序](../desktop/Main.DoUpdateInWorld_Inner.il)
- 夹具为种子 42 的 4200×1200 Classic 小世界，天气起步时间 13500，玩家生命上限 100，速率 1，无雨、无节日。原版槽 0 是老人 37，槽 1 是向导 22，两名存档居民按槽参与帧更新。初始风的目标和当前同为 -0.18296748399734497，云数 33，待定云数 200。在受控加载流 20261117 下，云背景运行计时 -19587、透明度 0，天气计时 14519。普通风和极端风计数取决于各次独立 GUID。[载入与旧居民证据](loaded-rng-native.log)

## 逐帧核对

| 用例 | 连续帧 | 本次记录 |
|---|---:|---|
| 独立控制外层流，世界存档和实抽 GUID | 2760 | 第 946、2179 帧自然重抽风 |
| 沿用原版完成读档与出生后的外层流对象 | 2760 | 第 2307 帧自然重抽风 |
| 将已载入天气计数设为 3 | 12 | 第 3 帧重抽天气间隔 7755，云数变为 100 |
| 让云背景、普通风、极端风、天气同时到期 | 12 | 第 3 帧云背景到 0，风计数 917/25，天气间隔 10124，云数 114 |

Lean 逐帧核对风及云背景的 Float32 位、两个风计数、天气计数、云数、时钟、外层与 `UpdateTime` 的完整 RNG 表和游标。装载时读入真实存档和原版 GUID 哈希，运行中只在重置点补充当次原版 GUID 哈希。控制外层流和沿用加载流的两套长轨迹在全部 2760 帧拥有不同的外层表，`SpawnNPC` 和 `UpdateTime` 各自的表逐帧相同。保存居民留在原槽。[长轨迹](replay-long.log) · [加载流长轨迹](replay-loaded-rng.log) · [天气到期](replay-expiry.log) · [同时到期](replay-simultaneous.log)

首次风重抽的实际顺序为外层 `Next(4)`、`Next(2)`、`Next(-100,101)`，接独立 FastRandom 的 `Next(900,2701)`，再回外层 `Next(3)` 和云数抽取。同时到期的第 3 帧先走外层云背景 `Next(43200)`，再走风扰动、独立 FastRandom 的两次重置抽取、外层极端风和方向抽取、云数抽取、云量突发与最后的 `Next(3600,10800)`。每个实际结果和上下界都用重抽前后的原版 RNG 表核对。[首次重抽的逐项顺序](event-order.log)

实际桌面顺序来自本机桌面程序集，连续数值回放来自同版原版单人探针。桌面渲染可在 `DrawSurfaceBG` 改写云背景透明度，外层环境生物可在自己的计时到期后抽取 `Main.rand`。完整桌面天气回放需要这两项调用条件和活动流。四条轨迹覆盖干燥森林天气，天气计数到期通过受控计数复现。[云背景透明度写入](../desktop/Main.DrawSurfaceBG.il) · [环境生物更新](../desktop/AmbienceServer.Update.il)

从仓库根目录运行 `.lake/original-forest-clock/replay.sh`。加 `--native` 重新抓取时，原版 GUID 会产生新的风计数和重抽帧。
