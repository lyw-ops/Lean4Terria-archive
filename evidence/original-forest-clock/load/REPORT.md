# 森林读档与白天天气

## 读档随机流

用原版 Terraria 1.4.5.8 执行种子 42 的实际世界档载入。探针只在当前 Main.rand 的 InternalSample 打印调用栈，随机表仍与先前捕获一致。受控载入种子为 20261117。[调用栈摘要](callers.log) · [原版读回](callers.json)

| 顺序 | 原版调用点 | 抽取和夹具结果 |
| --- | --- | --- |
| 1 | LoadWorldFlags，先于地形和液体结算 | 读得存档云背景值 -28649，因此 cloudBGAlpha = 0。以 -Next(8640,86400) 把 cloudBGActive 改为 -19587。 |
| 2 | LoadWorld，结束 Liquid.quickSettle 后 | Next(3600,18000) 生成 weatherCounter = 14519。 |
| 3–10 | NPC.setFireFlyChance | 按分支给萤火虫、臭虫、蝴蝶设分母。 |
| 11 | WorldLoaded → AmbienceServer.ResetSpawnTime | Next(600,7200) 得环境生物初始尝试延迟 5325。十周年世界将其整数除以 2。 |

调用 `finishOrdinaryLoad rngAfterLiquids` 时，传入液体结算结束时的流。函数计算天气计时和小动物分母，返回更新后的流。若从世界头重放，先执行 `rollCloudBackground`。 `rollAmbienceDelay` 单独使用钩子触发时的活动流。Lean 核对实际值及三个检查点的后续 55 个随机样本。[世界头 IL](desktop/IO.WorldFile.LoadWorldFlags.il) · [载入尾部 IL](desktop/IO.WorldFile.LoadWorld.il) · [环境计时 IL](desktop/ResetSpawnTime.il)

### 桌面与专服单人探针

本机 macOS 桌面和专服程序集的 LoadWorld、LoadWorldFlags、setFireFlyChance 和环境计时指令一致。运行时有两个相关差异。

- 专服模式在 Cloud.resetClouds 的第一条判断返回。桌面模式同步当前风速并重建可视云层，Cloud.addCloud 使用独立的 Cloud.rand。两者都会在读取世界头时写入当前风速和目标风速。[桌面云层 IL](desktop/Cloud.resetClouds.il) · [建云抽取](desktop/Cloud.addCloud.il) · [云层 RNG 初始化](desktop/Cloud..cctor.il)
- 专服回调恢复时钟后立即触发 WorldLoaded。桌面 playWorldCallBack 在主线程调用本地 Player.Spawn，玩家进入世界通知触发同一个钩子，Player.Spawn 返回后恢复时钟。玩家出生会先跑 RabbitOrderFrameHelper.Reset 等更新，环境计时须用钩子当时的活动流。5325 是专服夹具的实测值。[专服回调](server/WorldGen.serverLoadWorldCallBack.il) · [桌面出生回调](desktop/%3CplayWorldCallBack%3Eb__179_0.il) · [本地玩家钩子](desktop/Initialize7-hook.il) · [玩家出生 IL](desktop/Player.Spawn.il)

桌面差异来自已安装桌面程序集的 IL。运行时捕获使用原版专服程序集及单人设置。

## 534 帧白天气象

`advanceDryWeather` 转译 DoUpdate 在刷怪前调用的 updateCloudLayer 和 UpdateWeather 的无雨分支。原版这里使用外层 Main.rand。探针为它保存独立状态，以种子 42 启动以便重跑。核对了 3,224 次外层抽取、云背景计时、待定云数、当前风和目标风及两个计时器。待定云数首帧从 200 变成 100，第 534 帧为 83，天气计时从 14519 到 13985。开场风速一直是 -0.18296748399734497。ResetWindCounter 使用另建的 FastRandom，初始风计时直接取原版实测值。[风速计时](server/Main.ResetWindCounter.il) · [云背景阶段](server/Main.updateCloudLayer.il) · [外层气象阶段](server/UpdateWeather.il)

`advanceDryTime` 在 NPC 阶段后连续重放同一 534 帧。新玩家生命上限 100，时间从 13500 到 14034。沙尘暴严重度、旅商和无住房 NPC 的抽取分别是 Next(18000)、Next(108000) 和 Next(27000)。逐帧核对了 1,602 次消耗后的续流。史莱姆雨冷却从 -193068 到 -192534，全程无雨、无沙暴。SpawnNPC 的 534 帧全量随机表与先前独立捕获相同，兔子和绿史莱姆仍在第 148、534 帧出现。[气象捕获](weather-native.log) · [Lean 日志](../replay.log)

原版强制一天万圣节或圣诞节后，halloween 或 xMas 会被置真，森林选址模型涉及的原版生成分支会改变。两个实测标志都能触发 Lean 的 .season 边界。生产入口可在进入普通森林分支前读取这两个值。风与天气到期重抽已另行通过无雨回放。[延长结果与接入参数](extended/REPORT.md)

从仓库根目录运行 `.lake/original-forest-clock/replay.sh`。加 `--native` 会在探针目录内重新采集。
