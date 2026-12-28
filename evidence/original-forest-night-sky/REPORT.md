# Terraria 1.4.5.8 Classic 干燥夜晚的天空和月亮

`OriginalForestNightSky.frame` 返回与白天模块兼容的 `Lighting`，以及当前帧的可选月亮绘制参数。输入使用绘制时钟、存档月相和月亮类型、世界宽度与地表高度、视口宽高、相机顶部的世界像素 Y，以及上一绘制帧的 `atmo`。白天沿用 `OriginalForestSkyLighting.forestDay`。接线时将本次的 `lighting.atmosphere` 留给下一次绘制。[Lean 模块](../../Lean4Terria/OriginalForestNightSky.lean)

## 原版行为

- 夜间前半段的 RGB 从同一个通道渐暗。后半段红色回升较慢。经过月相各自的最低亮度后，昼夜底色可以在边界连续接上。默认 `NextHorizonRenderer` 的夜间日出、日落可见度均为零。随后按屏幕中心高度计算当帧大气，并缩放天空 RGB。该天空色和月亮的染色是独立的输出。[SetBackColor](../original-forest-sky-lighting/desktop/Main.SetBackColor.il) · [地平线可见度](../original-forest-sky-lighting/desktop/NextHorizonRenderer.GetVisibilities.il)
- 普通月亮取 `Images/Moon_0` 到 `Images/Moon_8`，每张图集为 50×400。月相 0–7 的源矩形是 `(0, 50 * phase, 50, 50)`，取帧无内边距。超过 8 的月亮类型回到类型 8。普通干燥夜间实际 Draw 染色为 `(255,255,255,255)`，旋转单位为弧度，中心原点为 `(25,25)`，无翻转，深度为 0。图库类型与月相分开，seed 42 的保存类型是 0。当前 Lean 世界头解析跳过了该类型字节，接入其他世界时需要保留这个值。[纹理尺寸](xnb.txt) · [DrawSunAndMoon](il/Main.DrawSunAndMoon.il) · [世界头读取](../../Lean4Terria/OriginalWorld.lean#L500)
- `MoonDraw.position` 是背景批次矩阵变换之前的中心点，允许出界。整个相位范围是当地夜间 `0–32400`。相机在地表以下达到原版入口门槛时跳过月亮绘制。在默认单位背景缩放下，`frame` 用同一个相机 Y 计算大气和背景位置。原版在计算大气后会切换到背景视口并加入 `BackgroundViewMatrix.Translation`，非单位缩放的接线还需要复现该切换。[DoDraw](../original-forest-sky-lighting/desktop/Main.DoDraw.il)

种子 42 的 1120×704 视口使用 `screenPosition = (33080,4539)`。在月相 0、类型 0 的样本中，大气为 1。

| 夜间时刻 | 天空 RGB | 月亮中心 | 缩放 |
| ---: | --- | --- | ---: |
| 0 | 35, 35, 35 | −50, 232 | 0.8 |
| 8,100 | 20, 20, 20 | 255, 44 | 1.1 |
| 16,200 | 19, 19, 19 | 560, −18 | 1.2 |
| 24,300 | 19, 20, 20 | 865, 44 | 1.1 |
| 32,400 | 25, 35, 35 | 1,170, 232 | 0.8 |

## 实测与复跑

两段同一 seed 42 完整世界的黄昏和黎明录制提供**相位结束后的时钟**和玩家位置，共 500 帧。黄昏第 32 帧的白天 54,000 与第 33 帧的夜间 0 都为 RGB `(35,35,35)`，月亮从第 33 帧开始提交。黎明第 32 帧的夜间 32,400 与第 33 帧的白天 0 都为 RGB `(25,35,35)`，第 33 帧月亮结束提交。另测了 1537×865 的奇数视口、各种海拔、时间中点两侧、8 个月相和 9 张普通月亮图集。Lean 核对 4,820 个颜色和大气样本，以及 4,508 组月亮实际 `SpriteBatch.Draw` 参数，两次独立原版采集的 JSON 完全相同。[原版数据](capture-0sitrblo/native.json) · [复跑日志](results.log)

私有探针依次调用原版 `SetBackColor → ApplyColorOfTheSkiesToTiles → UpdateAtmosphereTransparencyToSkyColor`。之后按 `DoDraw` 的背景几何构造 `SceneArea`，调用实际的原版 `DrawSunAndMoon` 夜间分支。私有 FNA 的九参数 `SpriteBatch.Draw(Texture2D, Vector2, Rectangle?, …)` 入口记录纹理、源矩形、位置、原点、旋转、缩放、RGBA、翻转及深度。无窗口纹理对象使用本机 XNB 读出的真实尺寸。Steam 的 `Terraria.exe`、`TerrariaServer.exe` 和 `FNA.dll` 前后 SHA-256 一致。沙盒仅允许私有运行目录中的写入，宿主保存路径和临时目录均指向该目录。[探针](Probe.cs) · [SpriteBatch 截获](PatchDraw.cs) · [Steam 校验记录](capture-0sitrblo/input-integrity.json)

从仓库根目录复跑。采集程序最后一行打印新生成的 JSON 路径。

```sh
fixture="$PWD/.lake/original-forest-night-sky"
bash "$fixture/replay.sh"
python3 -B -I "$fixture/capture.py"
bash "$fixture/replay.sh" /path/to/new/native.json
```

## 夜景剩余范围

- 完整绘制需要接入星星、月亮与云层和地平线的遮挡顺序、森林远景贴图、背景矩阵、屏外裁剪与整屏混合。当前在原版绘制调用前截取参数，没有窗口或像素结果。
- 采样以无雨、无血月、无事件、无极光和群系染色的普通森林为准。血月、南瓜月、霜月、特殊种子月亮、雨云、灯笼夜、墓地、闪电和天气过渡各有独立分支。白昼两侧已有天空底色校验，太阳本身的绘制在此次范围之外。
