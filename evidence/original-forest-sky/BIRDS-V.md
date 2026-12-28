# Terraria 1.4.5.8 BirdsV

## 生产接线

第 4913 帧玩家槽 1 的环境单人包用 kind 0、seed 1261703904，原版分派构造一个 `BirdsPackSkyEntity`，整组 V 字队形画在同一张图。原版 XNB 为 `Images/Backgrounds/Ambience/BirdsVShape.xnb`，尺寸 108×280，4 行，步距 70，每行实际绘制 108×68。沿用 `Sky.spawn` 和 `Sky.draw` 的接口和路径根。[生产首包](../forest-desktop-integration/ambience-production-native.log) · [构造分派](desktop/Terraria.GameContent.Skies.AmbientSky.Spawn.il) · [BirdsV 构造](desktop/BirdsPackSkyEntity..ctor.il)

原版 `AmbientSky` 的 500 槽由所有环境实体共享，BirdsV 每包占 1 槽。槽满时 `SlotVector.Add` 返回无效索引，已有实体继续更新和绘制。环境天空只在活跃时增加自己的计数，首包到来时仍为 0，下一次天空更新变为 1。动画以这个计数每五帧切行。[容量](desktop/Terraria.GameContent.Skies.AmbientSky..ctor.il) · [满槽](desktop/ReLogic.SlotVector.Add.il) · [天空计数](desktop/Terraria.GameContent.Skies.AmbientSky.Update.il)

原版在地表背景之间按深度分段调用天空绘制。`Sky.draw` 的区间为下界开、上界闭，依次降低上下界即可保持每只实体原本的绘制层。正常地表远山第一段先绘制深度 > 1/0.15 的天空，然后绘制远山，随后绘制 (5, 1/0.15] 的天空，再过近处云和其他地表背景。首包深度约 5.439，属于远山之后、近处云之前的区间。深度 ≤ 5 的实体随之后的地表背景分段绘制。采用扁平背景时合并绘制，这会省略原版远山与云的遮挡关系。[地表背景](desktop/Main.DrawSurfaceBG.il) · [远山与深度 5 分界](desktop/Main.DrawSurfaceBG_BackMountainsStep1.il) · [森林背景](desktop/Main.DrawSurfaceBG_Forest.il) · [深度跟踪](desktop/SkyManager.DrawToDepth.il)

## 种子 42 的首包

使用生产记录的玩家位置 (33630, 4870)、世界地表 323 格和当前风 −0.1409674882888794。客户端的独立 FastRandom 依次取两次 `NextFloat()` 和一次 `Next(60,121)`，结果为 0.11890339851379395、0.812927782535553 和 98，最终状态 100508598743453。图集固定。原版 `Main.rand` 的 56 个表项与游标在构造、更新和绘制后逐一核对一致。[构造 IL](desktop/BirdsPackSkyEntity..ctor.il) · [原版采集程序](Probe.cs)

生产视口 1120×704，以玩家中心为相机中心时，生成位置为 (35561.703125, 626.7744140625)，深度 5.438783645629883，向左飞行。包到达当帧绘制 `(913.33203125, −353.63623046875)`，源矩形 `(0, 0, 108, 68)`，原点 `(54, 34)`，缩放 0.5515938997268677，RGBA 全零，水平翻转，旋转与 layerDepth 都为 0。固定此视口位置时，队形全程位于画面上边界之外。日食轨迹把相机向上移动后，原版和 Lean 都给出画面范围内的绘制参数。探针读实际 XNB 的纹理尺寸，并捕获桌面版 FNA 的最后一级 Draw 实参。实际 GPU 像素仍需由生产窗口验收。[原始帧数据](native.json) · [XNB 尺寸](xnb.txt)

首次更新设出生天空计数为 1，首帧速度为 `(−3.112773895263672, 0)`。当前风速的绝对值每帧决定速度大小，水平朝向在构造时固定。天空计数为 5 时首次切至第 1 行。寿命是 5880 个天空帧，按 15% 淡入、85% 起淡出，出生后的第 5881 次更新移除。下雨、入夜或日食会在正常移动和不透明度计算之后把出生计数提前。受控日食在第 126 个游戏帧触发，不透明度下一帧从约 0.143 跳到约 0.999，再完成淡出。该场景在第 1008 个游戏帧移除，含两次暂停和一次 dayRate 4。[移动 IL](desktop/BirdsPackSkyEntity.UpdateVelocity.il) · [天气触发 IL](desktop/BirdsPackSkyEntity.Update.il)

## 对照范围与重跑

首包轨迹用原版天气延长记录驱动。重新运行原版天气时，把正式记录里的三个独立 GUID 风计数重置结果写回探针。脚本确认前 4920 帧逐字段一致，再用原版逻辑和运行时新产生的 GUID 值延长至 10820 帧。客户端轨迹只投递第 4913 帧的包，固定生产尺寸的相机位置，天空配色与大气系数由探针控制。第二条轨迹用同一包种子，改用正风开始，覆盖反转风向、日食、暂停、加速、相机与色调变化、海面遮光和深度边界。[天气延长脚本](capture_birds_weather.py) · [延长记录](birds-weather/birds-v-replay.json)

两条 BirdsV 轨迹都跑至移除，共对上 6889 个游戏帧和 6842 次实际 Draw。气球和蝴蝶原有七条轨迹一起通过。可从仓库根目录运行 `.lake/original-forest-sky/replay.sh --native`。[验收日志](results.log)
