# Terraria 1.4.5.8 Classic 环境气球和蝴蝶

首包鸟群、500 槽上限及地表背景分层见 [BirdsV](BIRDS-V.md)。

## 调用接口

生产入口可把原版 `OriginalForestAmbience.SkySpawn` 交给 `OriginalForestSky.Sky.spawn`。种类 3 和 8 分别使用请求自己的 FastRandom 种子。调用时传目标玩家中心、实际相机左上角和尺寸、`worldSurface`、当前可视风速以及原版虚拟屏幕最大尺寸 `1920×1200`。气球以玩家中心的水平地砖坐标为基准，蝴蝶按出生时的风号从虚拟屏幕的一侧进入。[客户端反序列化](../original-forest-ambience/desktop/Deserialize-callback.il) · [构造分派](desktop/Terraria.GameContent.Skies.AmbientSky.Spawn.il)

桌面先在 `DoUpdate` 的前半段调用 `SkyManager.Update`，稍后天气与环境阶段才产生新请求。原版单人包进主线程队列，在 `Main.Update` 从 `DoUpdate` 返回后构造。新实体可以在第一次移动前就进入 Draw，此时不透明度为 0。用 `Sky.update` 传入当时的 `windSpeedCurrent`、昼夜、雨和日食、dayRate、暂停状态及月领主天空冲突。可视风每次移动实时读取。气球向上爬升，在三个高度门槛逐次减半，蝴蝶沿构造时的方向水平移动，每五个天空帧切一行。暂停冻结天空计数。天空冲突在当次更新后隐藏并暂停，兼容的新请求可再激活它。原版以槽位顺序更新和绘制，空出的槽按移除顺序复用。[队列处理](desktop/Main.Update.il) · [天空更新](desktop/SkyManager.Update.il) · [气球移动](desktop/AirBalloonSkyEntity.UpdateVelocity.il) · [蝴蝶移动](desktop/ButterfliesSkyEntity.UpdateVelocity.il)

`Sky.draw` 接收实际相机、`ColorOfTheSkies`、大气系数、海面屏幕 Y 与透明度和本次深度上下界。内陆海面透明度可以传 0。每条 `Sprite` 保存原版 XNB 路径可用的图集、源矩形、屏幕位置、中心原点、RGBA、缩放、翻转、旋转和 layerDepth。深度范围为下界开、上界闭。按原版处理海面遮光、退回菜单清理和寿命到期退场。[绘制参数 IL](desktop/SkyEntity.CommonDraw.il) · [海面遮光 IL](desktop/SkyEntity.Helper_GetOpacityWithAccountingForOceanWaterLine.il)

## 本机原版图集

资产位于 `Terraria.app/Contents/Resources/Content/Images/Backgrounds/Ambience/`。按原版 XNB 的解压结果和 `SpriteFrame` 的两像素纵向除边规则读取。

| 文件 | 图集尺寸 | 行数 | 行步距 | 源矩形尺寸 |
| --- | ---: | ---: | ---: | ---: |
| AirBalloons_Large.xnb | 76×460 | 5 | 92 | 76×90 |
| AirBalloons_Small.xnb | 16×110 | 5 | 22 | 16×20 |
| ButterflySwarm1.xnb | 40×646 | 17 | 38 | 40×36 |
| ButterflySwarm2.xnb | 64×988 | 19 | 52 | 64×50 |

## 客户端对照

从种子 42 的两条原版环境请求记录取包种子、玩家坐标及该 DoUpdate 结束时的当前风。相机起点、颜色和大气系数是探针给定的绘制输入。气球种子 525559125 构造出 `AirBalloons_Small` 第 3 行，位置 (32502.919921875, 4272)，深度 5.980288982391357，寿命 2040。蝴蝶种子 24459380 构造出 `ButterflySwarm1` 第 0 行，位置 (35505.19921875, 3536.6982421875)，深度 5.278861045837402，寿命 5820。[气球原版请求](../original-forest-ambience/forest-native.log) · [蝴蝶原版请求](../original-forest-ambience/residents-native.log)

探针执行本机原版桌面 `Terraria.exe` 的 FastRandom、构造、天空管理器、更新及绘制方法。纹理对象沿用原版资源查找路径，并由实际 XNB 的尺寸初始化。只在私人 FNA 副本的最后一级 `SpriteBatch.Draw` 记录实参。验收覆盖原版 Draw 调用的参数，显卡输出与正常窗口绘制留给生产接线。两类构造的完整状态和独立 FastRandom 最终种子与 Lean 对上。探针对原版全局 `Main.rand` 的完整随机表与游标做了前后核对。[原版采集程序](Probe.cs) · [Draw 调用记录](PatchDraw.cs) · [XNB 尺寸](xnb.txt)

七条轨迹共 10,581 个游戏帧，对上 12,018 次原版 Draw 调用。额外场景覆盖另一张气球与蝴蝶图集、正负风、雨和夜间提前淡出、精确深度区间边缘、海面遮光、相机变化、暂停、加速、天空冲突恢复、菜单清理、重用槽和包到达当帧的透明绘制。每帧比较活动状态、位置与速度的 Float32 位、动画行、寿命、透明度和原版 Draw 的全部参数。[重跑脚本](replay.sh) · [验收日志](results.log)

从仓库根目录执行 `.lake/original-forest-sky/replay.sh`。加 `--native` 会重新执行本机桌面程序集探针，使用 tModLoader 自带的 .NET 8 运行时和本地工具链缓存。
